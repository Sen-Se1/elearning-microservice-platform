/**
 * Prometheus instrumentation for the user service.
 *
 * - Collects Node.js process metrics (default registry).
 * - Records http_requests_total{service,method,route,status} and
 *   http_request_duration_seconds{service,method,route} for every request,
 *   with the same metric names as the FastAPI services, so dashboards and
 *   alerts work uniformly across the platform.
 */
const client = require("prom-client");

const SERVICE_NAME = "user-service";

const register = new client.Registry();
client.collectDefaultMetrics({ register });

const EXCLUDED_PATHS = ["/metrics", "/health", "/healthz"];

const httpRequestTotal = new client.Counter({
  name: "http_requests_total",
  help: "Total number of HTTP requests handled",
  labelNames: ["service", "method", "route", "status"],
  registers: [register],
});

const httpRequestDuration = new client.Histogram({
  name: "http_request_duration_seconds",
  help: "HTTP request duration in seconds",
  labelNames: ["service", "method", "route"],
  buckets: [0.01, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10],
  registers: [register],
});

/**
 * Express middleware. Requests that never match a mounted route (static
 * files, 404s) collapse to the single "unmatched" route label so metric
 * cardinality stays bounded.
 */
function promMetrics(req, res, next) {
  if (EXCLUDED_PATHS.some((p) => req.path === p || req.path.startsWith(`${p}/`))) {
    return next();
  }

  const start = process.hrtime.bigint();
  res.on("finish", () => {
    const route = req.route
      ? `${req.baseUrl || ""}${req.route.path}`
      : "unmatched";
    const labels = { service: SERVICE_NAME, method: req.method, route };

    httpRequestTotal.inc({ ...labels, status: String(res.statusCode) });
    httpRequestDuration.observe(
      labels,
      Number(process.hrtime.bigint() - start) / 1e9
    );
  });

  return next();
}

module.exports = { promMetrics, register, SERVICE_NAME };
