"""
GCN Health Checks and Metrics
Service health monitoring and observability endpoints
"""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any
from fastapi import APIRouter, Response

from core.database import db
from core.cache import cache_manager
from core.distributed_websocket import distributed_ws_manager
from core.performance_monitor import performance_monitor
from core.compliance_monitor import compliance_monitor

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Health & Metrics"])


async def check_mongodb() -> Dict[str, Any]:
    """Check MongoDB health"""
    try:
        # Simple ping
        await db.command("ping")
        
        # Get server status
        status = await db.command("serverStatus")
        
        return {
            "status": "healthy",
            "connections": status.get("connections", {}).get("current", 0),
            "version": status.get("version", "unknown"),
            "uptime": status.get("uptime", 0)
        }
    except Exception as e:
        logger.error(f"MongoDB health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def check_redis() -> Dict[str, Any]:
    """Check Redis health"""
    if not cache_manager.is_available:
        return {
            "status": "unavailable",
            "message": "Redis not configured"
        }
    
    try:
        stats = await cache_manager.get_stats()
        return {
            "status": "healthy",
            **stats
        }
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


async def check_typesense() -> Dict[str, Any]:
    """Check Typesense health"""
    try:
        import httpx
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "http://localhost:8108/health",
                timeout=2.0
            )
            if response.status_code == 200:
                data = response.json()
                return {
                    "status": "healthy",
                    "ok": data.get("ok", False)
                }
            else:
                return {
                    "status": "unhealthy",
                    "error": f"HTTP {response.status_code}"
                }
    except Exception as e:
        logger.error(f"Typesense health check failed: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }


@router.get("/health")
async def health_check():
    """
    One-line health probe — designed for browser spot-checks before opening the app.
    Returns all critical subsystem statuses in 4 simple booleans + optional details.
    Always returns 200; consumers inspect the booleans.
    """
    # Run cheap checks in parallel
    mongo_ok = False
    indexes_ok = False
    redis_ok = False
    queues_running = False
    details: Dict[str, Any] = {}

    async def _mongo():
        nonlocal mongo_ok, indexes_ok
        try:
            await db.command("ping")
            mongo_ok = True
            # Sample one collection's indexes — cheap O(1) verification that create_indexes ran
            idx = await db.users.index_information()
            indexes_ok = "id_1" in idx and "email_1" in idx
            details["mongo_collections"] = await db.list_collection_names()
            details["users_indexes_count"] = len(idx)
        except Exception as e:
            details["mongo_error"] = str(e)

    async def _redis():
        nonlocal redis_ok
        try:
            # cache_manager.is_available is a property on CacheManager; safe across no-op fallback
            redis_ok = bool(getattr(cache_manager, "is_available", False))
        except Exception as e:
            details["redis_error"] = str(e)

    async def _queues():
        nonlocal queues_running
        try:
            # 4 long-running background tasks started in lifespan: reminder, impact_report,
            # data_export, data_deletion. Inspect server-level task registry.
            import asyncio as _asyncio
            running = [t for t in _asyncio.all_tasks() if not t.done()]
            details["background_tasks"] = len(running)
            # We expect at least 4 background tasks for a healthy boot
            queues_running = len(running) >= 4
        except Exception as e:
            details["queues_error"] = str(e)

    await asyncio.gather(_mongo(), _redis(), _queues())

    return {
        "status": "healthy" if mongo_ok else "degraded",
        "mongo_ok": mongo_ok,
        "indexes_ok": indexes_ok,
        "redis_ok": redis_ok,
        "queues_running": queues_running,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "gcn-api",
        "version": "2.1.0",
        "details": details,
    }


@router.get("/health/live")
async def liveness_check():
    """
    Kubernetes liveness probe.
    Returns 200 if the service is alive (not deadlocked).
    """
    return {"status": "alive"}


@router.get("/health/ready")
async def readiness_check(response: Response):
    """
    Kubernetes readiness probe.
    Returns 200 only if all dependencies are healthy.
    """
    # Check all dependencies in parallel
    mongo_check, redis_check, typesense_check = await asyncio.gather(
        check_mongodb(),
        check_redis(),
        check_typesense(),
        return_exceptions=True
    )
    
    # Handle exceptions
    if isinstance(mongo_check, Exception):
        mongo_check = {"status": "unhealthy", "error": str(mongo_check)}
    if isinstance(redis_check, Exception):
        redis_check = {"status": "unhealthy", "error": str(redis_check)}
    if isinstance(typesense_check, Exception):
        typesense_check = {"status": "unhealthy", "error": str(typesense_check)}
    
    # MongoDB is required, Redis and Typesense are optional
    is_ready = mongo_check.get("status") == "healthy"
    
    result = {
        "status": "ready" if is_ready else "not_ready",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dependencies": {
            "mongodb": mongo_check,
            "redis": redis_check,
            "typesense": typesense_check
        }
    }
    
    if not is_ready:
        response.status_code = 503
    
    return result


@router.get("/health/detailed")
async def detailed_health_check():
    """
    Detailed health check with all component statuses.
    """
    # Check all dependencies in parallel
    mongo_check, redis_check, typesense_check = await asyncio.gather(
        check_mongodb(),
        check_redis(),
        check_typesense(),
        return_exceptions=True
    )
    
    # Handle exceptions
    if isinstance(mongo_check, Exception):
        mongo_check = {"status": "unhealthy", "error": str(mongo_check)}
    if isinstance(redis_check, Exception):
        redis_check = {"status": "unhealthy", "error": str(redis_check)}
    if isinstance(typesense_check, Exception):
        typesense_check = {"status": "unhealthy", "error": str(typesense_check)}
    
    # WebSocket stats
    ws_stats = distributed_ws_manager.get_stats()
    
    return {
        "status": "healthy" if mongo_check.get("status") == "healthy" else "degraded",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": {
            "name": "gcn-api",
            "version": "2.1.0",
            "environment": "production"
        },
        "dependencies": {
            "mongodb": mongo_check,
            "redis": redis_check,
            "typesense": typesense_check
        },
        "websocket": ws_stats
    }


@router.get("/metrics")
async def get_metrics():
    """
    Prometheus-compatible metrics endpoint.
    """
    metrics = []

    # Service info
    metrics.append('# HELP gcn_info GCN service information')
    metrics.append('# TYPE gcn_info gauge')
    metrics.append('gcn_info{version="2.1.0",service="gcn-api"} 1')

    # WebSocket connections
    ws_stats = distributed_ws_manager.get_stats()
    metrics.append('# HELP gcn_websocket_connections Current WebSocket connections')
    metrics.append('# TYPE gcn_websocket_connections gauge')
    metrics.append(f'gcn_websocket_connections{{type="total"}} {ws_stats["total_connections"]}')
    metrics.append(f'gcn_websocket_connections{{type="users"}} {ws_stats["total_users"]}')

    # Redis stats
    if cache_manager.is_available:
        redis_stats = await cache_manager.get_stats()
        metrics.append('# HELP gcn_redis_connections Current Redis connections')
        metrics.append('# TYPE gcn_redis_connections gauge')
        metrics.append(f'gcn_redis_connections {redis_stats.get("connected_clients", 0)}')

        metrics.append('# HELP gcn_cache_keys Total cache keys')
        metrics.append('# TYPE gcn_cache_keys gauge')
        metrics.append(f'gcn_cache_keys {redis_stats.get("total_keys", 0)}')

    # MongoDB stats
    try:
        mongo_status = await db.command("serverStatus")
        metrics.append('# HELP gcn_mongo_connections Current MongoDB connections')
        metrics.append('# TYPE gcn_mongo_connections gauge')
        metrics.append(f'gcn_mongo_connections {mongo_status.get("connections", {}).get("current", 0)}')
    except Exception as e:
        logger.error(f"Failed to get MongoDB stats for metrics: {e}")

    # Performance monitoring metrics
    perf_metrics = await performance_monitor.get_prometheus_metrics()
    if perf_metrics:
        metrics.append(perf_metrics)

    return Response(
        content="\n".join(metrics),
        media_type="text/plain; version=0.0.4"
    )


@router.get("/performance")
async def get_performance_report(hours: int = 1):
    """
    Comprehensive performance report.
    Query parameter: hours (default: 1) - Number of hours to report on
    """
    return await performance_monitor.get_performance_report(hours)


@router.get("/compliance")
async def get_compliance_report():
    """
    Comprehensive compliance report for GDPR, CCPA, and security requirements.
    """
    return compliance_monitor.get_compliance_report()
