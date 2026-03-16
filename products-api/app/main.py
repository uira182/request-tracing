import logging
import os

from fastapi import FastAPI

from app.infrastructure.observability.otel import configure_opentelemetry
from app.infrastructure.tracing.tracing_middleware import TracingMiddleware
from app.interfaces.controllers.product_controller import router as product_router


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def create_app() -> FastAPI:
    service_name = os.getenv("SERVICE_NAME", "products-api")
    app = FastAPI(title="Products API", version="1.0.0")
    app.add_middleware(TracingMiddleware, service_name=service_name)
    configure_opentelemetry(app)
    app.include_router(product_router, prefix="")
    return app


app = create_app()

