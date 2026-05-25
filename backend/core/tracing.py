"""
OpenTelemetry Distributed Tracing for GCN
Provides end-to-end observability across all services
"""
import logging
from typing import Optional, Dict, Any, Callable
import os

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.trace import Status, StatusCode
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor
from opentelemetry.instrumentation.pymongo import PymongoInstrumentor

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger(__name__)

# Global tracer
_tracer: Optional[trace.Tracer] = None

def init_tracing(service_name: str = "gcn-api", service_version: str = "2.1.0"):
    """
    Initialize OpenTelemetry tracing

    Args:
        service_name: Name of the service
        service_version: Version of the service
    """
    global _tracer

    # Check if tracing is enabled
    if os.environ.get("OTEL_TRACING_ENABLED", "false").lower() != "true":
        logger.info("OpenTelemetry tracing disabled")
        return

    try:
        # Set up resource attributes
        resource = Resource.create({
            "service.name": service_name,
            "service.version": service_version,
            "service.environment": os.environ.get("ENVIRONMENT", "development"),
        })

        # Set up tracer provider
        trace.set_tracer_provider(TracerProvider(resource=resource))

        # Configure OTLP exporter
        otlp_endpoint = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
        otlp_headers = os.environ.get("OTEL_EXPORTER_OTLP_HEADERS", "")

        headers = {}
        if otlp_headers:
            for header in otlp_headers.split(","):
                if ":" in header:
                    key, value = header.split(":", 1)
                    headers[key.strip()] = value.strip()

        span_exporter = OTLPSpanExporter(
            endpoint=otlp_endpoint,
            headers=headers,
            insecure=otlp_endpoint.startswith("http://")
        )

        # Set up span processor
        span_processor = BatchSpanProcessor(span_exporter)
        trace.get_tracer_provider().add_span_processor(span_processor)

        # Create tracer
        _tracer = trace.get_tracer(__name__)

        # Instrument libraries
        _instrument_libraries()

        logger.info(f"OpenTelemetry tracing initialized for {service_name}")

    except Exception as e:
        logger.error(f"Failed to initialize OpenTelemetry tracing: {e}")

def _instrument_libraries():
    """Instrument common libraries for automatic tracing"""
    try:
        # Instrument FastAPI
        FastAPIInstrumentor().instrument()

        # Instrument HTTP clients
        HTTPXClientInstrumentor().instrument()

        # Instrument Redis
        RedisInstrumentor().instrument()

        # Instrument MongoDB
        PymongoInstrumentor().instrument()

        logger.info("Library instrumentation completed")

    except Exception as e:
        logger.error(f"Failed to instrument libraries: {e}")

def get_tracer() -> trace.Tracer:
    """Get the global tracer instance"""
    global _tracer
    if _tracer is None:
        # Fallback tracer if not initialized
        _tracer = trace.get_tracer(__name__)
    return _tracer

def create_span(name: str, attributes: Optional[Dict[str, Any]] = None) -> trace.Span:
    """
    Create a new span

    Args:
        name: Span name
        attributes: Span attributes

    Returns:
        Trace span
    """
    tracer = get_tracer()
    span = tracer.start_span(name)

    if attributes:
        for key, value in attributes.items():
            span.set_attribute(key, value)

    return span

def trace_function(name: Optional[str] = None, attributes: Optional[Dict[str, Any]] = None):
    """
    Decorator to trace function execution

    Usage:
    @trace_function("database_query", {"table": "users"})
    async def get_user(user_id):
        pass
    """
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            span_name = name or f"{func.__module__}.{func.__qualname__}"
            with get_tracer().start_as_span(span_name) as span:
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)

                # Add function metadata
                span.set_attribute("function.name", func.__name__)
                span.set_attribute("function.module", func.__module__)

                try:
                    result = await func(*args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result
                except Exception as e:
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    span.record_exception(e)
                    raise

        def sync_wrapper(*args, **kwargs):
            span_name = name or f"{func.__module__}.{func.__qualname__}"
            with get_tracer().start_as_span(span_name) as span:
                if attributes:
                    for key, value in attributes.items():
                        span.set_attribute(key, value)

                span.set_attribute("function.name", func.__name__)
                span.set_attribute("function.module", func.__module__)

                try:
                    result = func(*args, **kwargs)
                    span.set_status(Status(StatusCode.OK))
                    return result
                except Exception as e:
                    span.set_status(Status(StatusCode.ERROR, str(e)))
                    span.record_exception(e)
                    raise

        if hasattr(func, '__call__'):
            import asyncio
            if asyncio.iscoroutinefunction(func):
                return async_wrapper
            else:
                return sync_wrapper
        else:
            return func

    return decorator

class TracingMiddleware:
    """
    Middleware to add tracing context to requests
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        tracer = get_tracer()
        with tracer.start_as_span(
            f"HTTP {scope['method']} {scope['path']}",
            kind=trace.SpanKind.SERVER
        ) as span:
            # Add HTTP attributes
            span.set_attribute("http.method", scope["method"])
            span.set_attribute("http.url", str(scope.get("path", "")))
            span.set_attribute("http.scheme", scope.get("scheme", "http"))

            # Add request headers (excluding sensitive ones)
            headers = dict(scope.get("headers", []))
            if b"user-agent" in headers:
                span.set_attribute("http.user_agent", headers[b"user-agent"].decode("utf-8", errors="ignore"))

            # Store span in scope for access in route handlers
            scope["trace_span"] = span

            # Wrap send to capture response
            original_send = send

            async def traced_send(message):
                if message["type"] == "http.response.start":
                    span.set_attribute("http.status_code", message["status"])
                    span.set_status(Status(StatusCode.OK))
                elif message["type"] == "http.response.body":
                    # Could add response size tracking here
                    pass
                return await original_send(message)

            try:
                return await self.app(scope, receive, traced_send)
            except Exception as e:
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.record_exception(e)
                raise

def trace_database_operation(operation: str, collection: str):
    """
    Decorator for database operations

    Usage:
    @trace_database_operation("find", "users")
    async def get_users():
        pass
    """
    def decorator(func):
        return trace_function(
            f"db.{operation}",
            {
                "db.collection": collection,
                "db.operation": operation,
                "db.system": "mongodb"
            }
        )(func)
    return decorator

def trace_external_api_call(service: str, method: str = "GET", url: str = ""):
    """
    Decorator for external API calls

    Usage:
    @trace_external_api_call("stripe", "POST", "https://api.stripe.com/v1/charges")
    async def create_charge():
        pass
    """
    def decorator(func):
        return trace_function(
            f"external.{service}",
            {
                "external.service": service,
                "http.method": method,
                "http.url": url,
                "span.kind": "client"
            }
        )(func)
    return decorator

def trace_business_operation(operation: str, entity_type: str = "", entity_id: str = ""):
    """
    Decorator for business logic operations

    Usage:
    @trace_business_operation("user_registration", "user")
    async def register_user():
        pass
    """
    def decorator(func):
        return trace_function(
            f"business.{operation}",
            {
                "business.operation": operation,
                "business.entity_type": entity_type,
                "business.entity_id": entity_id
            }
        )(func)
    return decorator

# Tracing utilities for common patterns
def add_span_attributes(span: trace.Span, attributes: Dict[str, Any]):
    """Add multiple attributes to a span"""
    for key, value in attributes.items():
        span.set_attribute(key, value)

def add_span_event(span: trace.Span, name: str, attributes: Optional[Dict[str, Any]] = None):
    """Add an event to a span"""
    span.add_event(name, attributes or {})

def set_span_error(span: trace.Span, error: Exception):
    """Mark a span as having an error"""
    span.set_status(Status(StatusCode.ERROR, str(error)))
    span.record_exception(error)

# Integration with existing systems
def integrate_tracing_with_database():
    """Add tracing to database operations"""
    from core.database import db

    # Monkey patch common operations (example)
    original_find_one = db.__class__.find_one

    async def traced_find_one(*args, **kwargs):
        with get_tracer().start_as_span("mongodb.find_one") as span:
            span.set_attribute("db.operation", "find_one")
            span.set_attribute("db.collection", args[0] if args else "unknown")
            return await original_find_one(*args, **kwargs)

    db.__class__.find_one = traced_find_one

def integrate_tracing_with_cache():
    """Add tracing to cache operations"""
    from core.cache import cache_manager

    original_get = cache_manager.get

    async def traced_get(key):
        with get_tracer().start_as_span("cache.get") as span:
            span.set_attribute("cache.key", key)
            result = await original_get(key)
            span.set_attribute("cache.hit", result is not None)
            return result

    cache_manager.get = traced_get

# Performance monitoring
def create_performance_span(operation: str, start_time: float) -> trace.Span:
    """Create a span for performance monitoring"""
    span = get_tracer().start_span(f"performance.{operation}")
    span.set_attribute("performance.start_time", start_time)
    return span

def end_performance_span(span: trace.Span, operation: str):
    """End a performance monitoring span"""
    duration = span.end_time - span.start_time if span.end_time else 0
    span.set_attribute("performance.duration_ms", duration * 1000)
    span.set_attribute("performance.operation", operation)
    span.end()


class TracingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add tracing context to requests
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path in ["/health", "/metrics"]:
            return await call_next(request)

        tracer = get_tracer()
        with tracer.start_as_span(
            f"HTTP {request.method} {request.url.path}",
            kind=trace.SpanKind.SERVER
        ) as span:
            # Add HTTP attributes
            span.set_attribute("http.method", request.method)
            span.set_attribute("http.url", str(request.url))
            span.set_attribute("http.scheme", request.url.scheme)

            # Add request headers (excluding sensitive ones)
            headers = dict(request.headers)
            if "user-agent" in headers:
                span.set_attribute("http.user_agent", headers["user-agent"])

            # Store span in request state for access in route handlers
            request.state.trace_span = span

            # Process request
            try:
                response = await call_next(request)
                
                # Add response attributes
                span.set_attribute("http.status_code", response.status_code)
                if response.status_code >= 400:
                    span.set_status(Status(StatusCode.ERROR))
                else:
                    span.set_status(Status(StatusCode.OK))
                    
                return response
            except Exception as e:
                span.set_status(Status(StatusCode.ERROR, str(e)))
                span.record_exception(e)
                raise

def get_traceparent() -> Optional[str]:
    """Return current OpenTelemetry traceparent header value, or None."""
    try:
        span = trace.get_current_span()
        ctx = span.get_span_context()
        if not ctx or not ctx.is_valid:
            return None
        return f"00-{format(ctx.trace_id, '032x')}-{format(ctx.span_id, '016x')}-{format(ctx.trace_flags, '02x')}"
    except Exception:
        return None
