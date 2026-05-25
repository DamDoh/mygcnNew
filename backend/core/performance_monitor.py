"""
Enhanced Performance Monitoring Service
Comprehensive metrics collection for GCN platform
"""
import time
import logging
import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta
from collections import defaultdict

from core.cache import cache_manager
from core.database import db

logger = logging.getLogger(__name__)


class PerformanceMonitor:
    """
    Comprehensive performance monitoring service.
    Tracks API performance, database queries, cache hits, and system metrics.
    """

    def __init__(self):
        self.metrics = defaultdict(dict)
        self._collection_task: Optional[asyncio.Task] = None
        self._enabled = True

    async def start_collection(self):
        """Start background metrics collection"""
        if not self._enabled:
            return

        self._collection_task = asyncio.create_task(self._collect_system_metrics())
        logger.info("Performance monitoring started")

    async def stop_collection(self):
        """Stop background metrics collection"""
        if self._collection_task:
            self._collection_task.cancel()
            try:
                await self._collection_task
            except asyncio.CancelledError:
                pass
        logger.info("Performance monitoring stopped")

    async def _collect_system_metrics(self):
        """Background task to collect system metrics every 30 seconds"""
        while True:
            try:
                await self._update_system_metrics()
                await asyncio.sleep(30)  # Collect every 30 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error collecting system metrics: {e}")
                await asyncio.sleep(30)

    async def _update_system_metrics(self):
        """Update system-wide performance metrics"""
        timestamp = datetime.now(timezone.utc).isoformat()

        # Database connection pool metrics
        try:
            server_status = await db.command("serverStatus")
            connections = server_status.get("connections", {})
            self.metrics["db"]["connections_current"] = connections.get("current", 0)
            self.metrics["db"]["connections_available"] = connections.get("available", 0)
            self.metrics["db"]["connections_total_created"] = connections.get("totalCreated", 0)
        except Exception as e:
            logger.warning(f"Failed to collect DB metrics: {e}")

        # Cache metrics
        if cache_manager.is_available:
            try:
                cache_stats = await cache_manager.get_stats()
                self.metrics["cache"]["hit_rate"] = cache_stats.get("hit_rate", 0)
                self.metrics["cache"]["total_keys"] = cache_stats.get("total_keys", 0)
                self.metrics["cache"]["memory_used"] = cache_stats.get("memory_used", 0)
            except Exception as e:
                logger.warning(f"Failed to collect cache metrics: {e}")

        # Memory usage (if available)
        try:
            import psutil
            process = psutil.Process()
            memory_info = process.memory_info()
            self.metrics["system"]["memory_rss"] = memory_info.rss
            self.metrics["system"]["memory_vms"] = memory_info.vms
            self.metrics["system"]["cpu_percent"] = process.cpu_percent(interval=1)
        except ImportError:
            # psutil not available
            pass
        except Exception as e:
            logger.warning(f"Failed to collect system metrics: {e}")

    async def track_request(self, method: str, path: str, status_code: int,
                           duration_ms: float, user_id: Optional[str] = None):
        """Track API request performance"""
        if not self._enabled:
            return

        # Categorize endpoints
        category = self._categorize_endpoint(path)

        # Store metrics in Redis with TTL
        try:
            minute_key = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")

            # Overall request count
            await cache_manager.increment(f"perf:requests:{minute_key}")
            await cache_manager.expire(f"perf:requests:{minute_key}", 3600)  # 1 hour

            # Status code distribution
            status_bucket = f"{status_code // 100}xx"
            await cache_manager.increment(f"perf:status:{status_bucket}:{minute_key}")
            await cache_manager.expire(f"perf:status:{status_bucket}:{minute_key}", 3600)

            # Endpoint performance
            endpoint_key = f"perf:endpoint:{category}:{method}:{minute_key}"
            await cache_manager.increment(endpoint_key)
            await cache_manager.expire(endpoint_key, 3600)

            # Response time tracking (store last 100 samples per endpoint)
            rt_key = f"perf:response_time:{category}:{method}"
            await cache_manager.lpush(rt_key, duration_ms)
            await cache_manager.ltrim(rt_key, 0, 99)  # Keep only last 100 samples
            await cache_manager.expire(rt_key, 3600)

            # User-specific tracking (if user_id provided)
            if user_id:
                user_key = f"perf:user:{user_id}:{minute_key}"
                await cache_manager.increment(user_key)
                await cache_manager.expire(user_key, 3600)

        except Exception as e:
            logger.error(f"Failed to track request metrics: {e}")

    def _categorize_endpoint(self, path: str) -> str:
        """Categorize API endpoints for metrics grouping"""
        if path.startswith("/api/auth"):
            return "auth"
        elif path.startswith("/api/admin"):
            return "admin"
        elif path.startswith("/api/connections"):
            return "connections"
        elif path.startswith("/api/solutions"):
            return "solutions"
        elif path.startswith("/api/events"):
            return "events"
        elif path.startswith("/api/feed"):
            return "feed"
        elif path.startswith("/api/search"):
            return "search"
        elif path.startswith("/api/notifications"):
            return "notifications"
        elif path.startswith("/api/messages"):
            return "messages"
        else:
            return "other"

    async def track_database_query(self, collection: str, operation: str, duration_ms: float):
        """Track database query performance"""
        if not self._enabled:
            return

        try:
            minute_key = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")
            key = f"perf:db:{collection}:{operation}:{minute_key}"
            await cache_manager.increment(key)
            await cache_manager.expire(key, 3600)

            # Response time tracking
            rt_key = f"perf:db_rt:{collection}:{operation}"
            await cache_manager.lpush(rt_key, duration_ms)
            await cache_manager.ltrim(rt_key, 0, 99)
            await cache_manager.expire(rt_key, 3600)

        except Exception as e:
            logger.error(f"Failed to track DB query metrics: {e}")

    async def get_performance_report(self, hours: int = 1) -> Dict[str, Any]:
        """Generate comprehensive performance report"""
        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "period_hours": hours,
            "api_performance": {},
            "database_performance": {},
            "system_metrics": self.metrics.copy(),
            "recommendations": []
        }

        try:
            # Get API performance data
            report["api_performance"] = await self._get_api_performance(hours)

            # Get database performance data
            report["database_performance"] = await self._get_db_performance(hours)

            # Generate recommendations
            report["recommendations"] = self._generate_recommendations(report)

        except Exception as e:
            logger.error(f"Failed to generate performance report: {e}")

        return report

    async def _get_api_performance(self, hours: int) -> Dict[str, Any]:
        """Get API performance metrics for the specified period"""
        performance = {}

        try:
            # Get all performance keys from the last N hours
            pattern = "perf:requests:*"
            keys = await cache_manager.keys(pattern)

            if not keys:
                return performance

            # Aggregate data
            total_requests = 0
            status_counts = defaultdict(int)
            endpoint_counts = defaultdict(int)

            for key in keys:
                try:
                    count = int(await cache_manager.get(key) or 0)
                    total_requests += count

                    # Parse key to extract status or endpoint info
                    key_parts = key.split(":")
                    if len(key_parts) >= 3:
                        metric_type = key_parts[1]

                        if metric_type == "status":
                            status_bucket = key_parts[2]
                            status_counts[status_bucket] += count
                        elif metric_type == "endpoint":
                            category = key_parts[2]
                            endpoint_counts[category] += count

                except Exception:
                    continue

            performance["total_requests"] = total_requests
            performance["status_distribution"] = dict(status_counts)
            performance["endpoint_distribution"] = dict(endpoint_counts)

            # Calculate error rate
            error_requests = status_counts.get("4xx", 0) + status_counts.get("5xx", 0)
            performance["error_rate"] = (error_requests / total_requests * 100) if total_requests > 0 else 0

            # Get response time percentiles
            performance["response_times"] = await self._get_response_time_percentiles()

        except Exception as e:
            logger.error(f"Failed to get API performance: {e}")

        return performance

    async def _get_db_performance(self, hours: int) -> Dict[str, Any]:
        """Get database performance metrics"""
        db_perf = {}

        try:
            # Get DB operation counts
            pattern = "perf:db:*:*"
            keys = await cache_manager.keys(pattern)

            operations = defaultdict(int)
            collections = defaultdict(int)

            for key in keys:
                try:
                    count = int(await cache_manager.get(key) or 0)
                    key_parts = key.split(":")

                    if len(key_parts) >= 4:
                        collection = key_parts[2]
                        operation = key_parts[3]

                        operations[operation] += count
                        collections[collection] += count

                except Exception:
                    continue

            db_perf["operations"] = dict(operations)
            db_perf["collections"] = dict(collections)

            # Get response time percentiles for DB operations
            db_perf["response_times"] = await self._get_db_response_time_percentiles()

        except Exception as e:
            logger.error(f"Failed to get DB performance: {e}")

        return db_perf

    async def _get_response_time_percentiles(self) -> Dict[str, Any]:
        """Calculate response time percentiles for API endpoints"""
        percentiles = {}

        try:
            pattern = "perf:response_time:*:*"
            keys = await cache_manager.keys(pattern)

            for key in keys:
                try:
                    values = await cache_manager.lrange(key, 0, -1)
                    if values:
                        response_times = [float(v) for v in values if v]
                        if response_times:
                            response_times.sort()
                            n = len(response_times)

                            percentiles[key.replace("perf:response_time:", "")] = {
                                "p50": response_times[int(n * 0.5)],
                                "p95": response_times[int(n * 0.95)],
                                "p99": response_times[int(n * 0.99)],
                                "avg": sum(response_times) / n,
                                "count": n
                            }
                except Exception:
                    continue

        except Exception as e:
            logger.error(f"Failed to calculate response time percentiles: {e}")

        return percentiles

    async def _get_db_response_time_percentiles(self) -> Dict[str, Any]:
        """Calculate response time percentiles for DB operations"""
        percentiles = {}

        try:
            pattern = "perf:db_rt:*:*"
            keys = await cache_manager.keys(pattern)

            for key in keys:
                try:
                    values = await cache_manager.lrange(key, 0, -1)
                    if values:
                        response_times = [float(v) for v in values if v]
                        if response_times:
                            response_times.sort()
                            n = len(response_times)

                            percentiles[key.replace("perf:db_rt:", "")] = {
                                "p50": response_times[int(n * 0.5)],
                                "p95": response_times[int(n * 0.95)],
                                "p99": response_times[int(n * 0.99)],
                                "avg": sum(response_times) / n,
                                "count": n
                            }
                except Exception:
                    continue

        except Exception as e:
            logger.error(f"Failed to calculate DB response time percentiles: {e}")

        return percentiles

    def _generate_recommendations(self, report: Dict[str, Any]) -> List[str]:
        """Generate performance optimization recommendations"""
        recommendations = []

        # API performance recommendations
        api_perf = report.get("api_performance", {})
        error_rate = api_perf.get("error_rate", 0)

        if error_rate > 5:
            recommendations.append(f"High error rate ({error_rate:.1f}%). Investigate failing endpoints.")

        response_times = api_perf.get("response_times", {})
        slow_endpoints = []
        for endpoint, times in response_times.items():
            if times.get("p95", 0) > 2000:  # 2 seconds
                slow_endpoints.append(f"{endpoint} (p95: {times['p95']:.0f}ms)")

        if slow_endpoints:
            recommendations.append(f"Slow endpoints detected: {', '.join(slow_endpoints)}. Consider optimization.")

        # Database performance recommendations
        db_perf = report.get("database_performance", {})
        operations = db_perf.get("operations", {})

        if operations.get("find", 0) > operations.get("aggregate", 0) * 10:
            recommendations.append("High ratio of find operations. Consider adding indexes.")

        # System recommendations
        system = report.get("system_metrics", {})
        if system.get("db", {}).get("connections_current", 0) > 80:
            recommendations.append("High database connection usage. Consider connection pooling optimization.")

        return recommendations

    async def get_prometheus_metrics(self) -> str:
        """Generate Prometheus-compatible metrics output"""
        lines = []

        try:
            # Service info
            lines.extend([
                '# HELP gcn_performance_info GCN performance monitoring information',
                '# TYPE gcn_performance_info gauge',
                'gcn_performance_info{version="2.1.0",service="gcn-api"} 1'
            ])

            # API metrics
            api_perf = await self._get_api_performance(1)  # Last hour
            lines.extend([
                '# HELP gcn_api_requests_total Total API requests',
                '# TYPE gcn_api_requests_total counter',
                f'gcn_api_requests_total {api_perf.get("total_requests", 0)}'
            ])

            error_rate = api_perf.get("error_rate", 0)
            lines.extend([
                '# HELP gcn_api_error_rate_percent API error rate percentage',
                '# TYPE gcn_api_error_rate_percent gauge',
                f'gcn_api_error_rate_percent {error_rate}'
            ])

            # Response time metrics
            response_times = api_perf.get("response_times", {})
            for endpoint, times in response_times.items():
                safe_name = endpoint.replace(":", "_").replace("/", "_")
                lines.extend([
                    f'# HELP gcn_api_response_time_ms_{safe_name} API response time for {endpoint}',
                    f'# TYPE gcn_api_response_time_ms_{safe_name} gauge',
                    f'gcn_api_response_time_ms_{safe_name}{{quantile="0.5"}} {times.get("p50", 0)}',
                    f'gcn_api_response_time_ms_{safe_name}{{quantile="0.95"}} {times.get("p95", 0)}',
                    f'gcn_api_response_time_ms_{safe_name}{{quantile="0.99"}} {times.get("p99", 0)}'
                ])

            # Database metrics
            db_perf = await self._get_db_performance(1)
            operations = db_perf.get("operations", {})
            for op, count in operations.items():
                lines.extend([
                    f'# HELP gcn_db_operations_total Database {op} operations',
                    f'# TYPE gcn_db_operations_total counter',
                    f'gcn_db_operations_total{{operation="{op}"}} {count}'
                ])

        except Exception as e:
            logger.error(f"Failed to generate Prometheus metrics: {e}")

        return "\n".join(lines)


# Global performance monitor instance
performance_monitor = PerformanceMonitor()