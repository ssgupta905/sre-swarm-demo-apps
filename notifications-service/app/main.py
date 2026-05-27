import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel

from . import metrics as m
from .chaos import apply_chaos, router as chaos_router

NOTIFICATIONS: dict[str, dict] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    m.db_connections.set(3)
    m.active_total.set(0)
    m.error_rate.set(0.0)
    yield


app = FastAPI(title="notifications-service", lifespan=lifespan)
app.include_router(chaos_router)


@app.middleware("http")
async def observe(request: Request, call_next):
    endpoint = request.url.path
    start = time.perf_counter()
    try:
        response = await call_next(request)
        status = response.status_code
    except HTTPException as exc:
        status = exc.status_code
        raise
    except Exception:
        status = 500
        raise
    finally:
        elapsed = time.perf_counter() - start
        m.request_duration_seconds.labels(endpoint=endpoint).observe(elapsed)
        m.requests_total.labels(
            method=request.method, endpoint=endpoint, status=str(status)
        ).inc()
    return response


class NotificationIn(BaseModel):
    order_id: str
    channel: str = "email"


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.get("/metrics")
async def metrics_endpoint():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/notifications")
async def list_notifications():
    await apply_chaos()
    return {"notifications": list(NOTIFICATIONS.values())}


@app.post("/api/notifications", status_code=201)
async def create_notification(n: NotificationIn):
    await apply_chaos()
    notif_id = uuid.uuid4().hex[:12]
    record = {
        "id": notif_id,
        "order_id": n.order_id,
        "channel": n.channel,
        "status": "sent",
    }
    NOTIFICATIONS[notif_id] = record
    m.active_total.set(len(NOTIFICATIONS))
    return record
