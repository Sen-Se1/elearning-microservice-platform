"""Prometheus instrumentation for the course service.

Exposes application metrics (request count and duration) and serves the
Prometheus exposition format on a dedicated endpoint scraped by Prometheus.
"""
import os
import time

from fastapi import Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.middleware.base import BaseHTTPMiddleware

SERVICE_NAME = os.getenv("SERVICE_NAME", "course-service")

REQUESTS = Counter(
    "http_requests_total",
    "Total number of HTTP requests handled",
    ["service", "method", "route", "status"],
)

REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["service", "method", "route"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

# Requests to these paths are never recorded: scrape/probe endpoints must stay
# cheap and must not grow the label cardinality of the metrics themselves.
EXCLUDED_PATHS = ("/metrics", "/health", "/docs", "/openapi.json")


def prometheus_metrics() -> Response:
    """Endpoint returning all metrics in Prometheus exposition format."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


class PrometheusMetricsMiddleware(BaseHTTPMiddleware):
    """Records request count and latency for every handled request."""

    async def dispatch(self, request, call_next):
        if request.url.path.startswith(EXCLUDED_PATHS):
            return await call_next(request)

        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            # Only routes matched by the router get their templated path
            # (e.g. /api/v1/courses/{id}). Everything else, including served
            # static files, collapses to a single "unmatched" label value so
            # the metric cardinality stays bounded.
            matched_route = getattr(request.scope.get("route"), "path", None)
            route = matched_route if matched_route else "unmatched"

            REQUESTS.labels(
                SERVICE_NAME, request.method, route, str(status_code)
            ).inc()
            REQUEST_DURATION.labels(
                SERVICE_NAME, request.method, route
            ).observe(time.perf_counter() - start)
