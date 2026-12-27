import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api.v1.tutor import router as tutor_router
from .core.config import settings
from .metrics import PrometheusMetricsMiddleware, prometheus_metrics

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI Tutor Service for E-learning Platform"
)

# CORS Middleware
allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://elearning.local").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus instrumentation (request count/latency + /metrics endpoint)
app.add_middleware(PrometheusMetricsMiddleware)
app.add_api_route("/metrics", prometheus_metrics, include_in_schema=False)

# Include Routers
app.include_router(tutor_router, prefix="/api/v1/tutor", tags=["tutor"])

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": settings.APP_NAME}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
