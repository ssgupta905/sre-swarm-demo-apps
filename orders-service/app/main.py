import os
import time
import uuid
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel

from . import metrics as m
from .chaos import apply_chaos, router as chaos_router

PAYMENTS_URL = os.getenv("PAYMENTS_URL", "http://payments-service:8003")
NOTIFICATIONS_URL = os.getenv("NOTIFICATIONS_URL", "http://notifications-service:8004")

ORDERS: dict[str, dict] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    m.db_connections.set(5)
    m.active_total.set(0)
    m.error_rate.set(0.0)
    app.state.http = httpx.AsyncClient(timeout=2.0)
    yield
    await app.state.http.aclose()


app = FastAPI(title="orders-service", lifespan=lifespan)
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


class OrderIn(BaseModel):
    item_id: str
    qty: int = 1


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.get("/metrics")
async def metrics_endpoint():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/orders")
async def list_orders():
    await apply_chaos()
    return {"orders": list(ORDERS.values())}


@app.get("/api/orders/{order_id}")
async def get_order(order_id: str):
    await apply_chaos()
    if order_id not in ORDERS:
        raise HTTPException(404, "not found")
    return ORDERS[order_id]


@app.post("/api/orders", status_code=201)
async def create_order(order: OrderIn):
    await apply_chaos()
    order_id = uuid.uuid4().hex[:12]
    record = {"id": order_id, "item_id": order.item_id, "qty": order.qty, "status": "pending"}

    pay_status = await _call("payments", f"{PAYMENTS_URL}/api/payments", json={"order_id": order_id, "amount": order.qty * 10})
    record["payment"] = pay_status

    await _call("notifications", f"{NOTIFICATIONS_URL}/api/notifications", json={"order_id": order_id})

    ORDERS[order_id] = record
    m.active_total.set(len(ORDERS))
    return record


async def _call(target: str, url: str, json: dict) -> str:
    try:
        r = await app.state.http.post(url, json=json)
        status = "ok" if r.status_code < 500 else "error"
    except Exception:
        status = "error"
    m.downstream_calls_total.labels(target=target, status=status).inc()
    return status
