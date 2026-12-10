import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.core.logging import log_event, request_id_var, setup_logging
from app.core.metrics import metrics

setup_logging()
app = FastAPI(title="Enterprise AI Copilot")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["x-request-id"],
)


@app.middleware("http")
async def observe(request: Request, call_next):
    rid = request.headers.get("x-request-id", uuid.uuid4().hex[:12])
    token = request_id_var.set(rid)
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        response.headers["x-request-id"] = rid
        return response
    finally:
        latency_ms = (time.perf_counter() - start) * 1000
        if request.url.path != "/metrics":
            metrics.record_request(latency_ms, is_error=status >= 500)
        log_event(
            "request",
            method=request.method,
            path=request.url.path,
            status=status,
            latency_ms=round(latency_ms, 1),
        )
        request_id_var.reset(token)


app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics")
def get_metrics() -> dict:
    return metrics.snapshot()
