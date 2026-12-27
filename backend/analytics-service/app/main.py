from fastapi import FastAPI, Depends
from sqlalchemy.schema import CreateSchema
import logging
from .routes import events, metrics
from .metrics import PrometheusMetricsMiddleware, prometheus_metrics
from .database import engine, Base
from .auth import get_current_user
from .models.analytics import SCHEMA_NAME
from fastapi.middleware.cors import CORSMiddleware
from .cors import GranularCORSMiddleware
from .core.logging_config import setup_logging

# Initialize logging
setup_logging()
logger = logging.getLogger(__name__)

# --- DATABASE INITIALIZATION ---
with engine.connect() as connection:
    connection.execute(CreateSchema(SCHEMA_NAME, if_not_exists=True))
    connection.commit()

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Analytics Service",
    description="Microservice for tracking course views and enrollments",
    version="1.0.0"
)

# --- CORS MIDDLEWARES ---
app.add_middleware(GranularCORSMiddleware)

# --- Prometheus instrumentation ---
# Business metrics stay under /metrics; the Prometheus exposition endpoint is
# served at /metrics/prometheus to avoid clashing with the analytics API.
app.add_middleware(PrometheusMetricsMiddleware)
app.add_api_route(
    "/metrics/prometheus", prometheus_metrics, include_in_schema=False
)

app.include_router(events.router)
app.include_router(metrics.router)

@app.get("/health")
def health_check():
    """Service health probe for Docker/K8s"""
    return {"status": "healthy", "service": "analytics-service"}

@app.get("/")
def read_root(current_user: dict = Depends(get_current_user)):
    return {
        "message": "Welcome to the Analytics Service",
        "decoded_token": current_user
    }
