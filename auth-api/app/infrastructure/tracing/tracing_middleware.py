import logging
import uuid
from typing import Callable

from fastapi import Request, Response
from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode
from starlette.middleware.base import BaseHTTPMiddleware


class TracingMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, service_name: str) -> None:
        super().__init__(app)
        self.service_name = service_name
        self.logger = logging.getLogger(service_name)

    async def dispatch(self, request: Request, call_next: Callable):
        trace_id = request.headers.get("X-Trace-Id") or str(uuid.uuid4())
        request.state.trace_id = trace_id
        span = trace.get_current_span()
        if span.is_recording():
            span.set_attribute("x_trace_id", trace_id)
        self.logger.info(
            "request_started trace_id=%s method=%s path=%s",
            trace_id,
            request.method,
            request.url.path,
        )
        response: Response = await call_next(request)
        response.headers["X-Trace-Id"] = trace_id
        if span.is_recording():
            span.set_status(Status(StatusCode.ERROR if response.status_code >= 400 else StatusCode.OK))
            ctx = span.get_span_context()
            otel_trace_id = format(ctx.trace_id, "032x")
            response.headers["X-Otel-Trace-Id"] = otel_trace_id
        self.logger.info(
            "request_finished trace_id=%s status_code=%s",
            trace_id,
            response.status_code,
        )
        return response

