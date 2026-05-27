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

INVENTORY_URL = os.getenv("INVENTORY_URL", "http://inventory-service:8002")

PAYMENTS: dict[str, dict] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    m.db_connections.set(6)
    m.active_total.set(0)
    m.error_rate.set(0.0)
    app.state.http = httpx.AsyncClient(timeout=2.0)
    yield
    await app.state.http.aclose()


app = FastAPI(title="payments-service", lifespan=lifespan)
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


class PaymentIn(BaseModel):
    order_id: str
    amount: float


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.get("/metrics")
async def metrics_endpoint():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/payments")
async def list_payments():
    await apply_chaos()
    return {"payments": list(PAYMENTS.values())}


@app.get("/api/payments/{payment_id}")
async def get_payment(payment_id: str):
    await apply_chaos()
    if payment_id not in PAYMENTS:
        raise HTTPException(404, "not found")
    return PAYMENTS[payment_id]


@app.post("/api/payments", status_code=201)
async def create_payment(p: PaymentIn):
    await apply_chaos()
    inv_status = await _call("inventory", f"{INVENTORY_URL}/api/items/abc")
    payment_id = uuid.uuid4().hex[:12]
    record = {
        "id": payment_id,
        "order_id": p.order_id,
        "amount": p.amount,
        "status": "captured" if inv_status == "ok" else "rejected",
        "inventory_check": inv_status,
    }
    PAYMENTS[payment_id] = record
    m.active_total.set(len(PAYMENTS))
    return record


async def _call(target: str, url: str) -> str:
    try:
        r = await app.state.http.get(url)
        status = "ok" if r.status_code < 500 else "error"
    except Exception:
        status = "error"
    m.downstream_calls_total.labels(target=target, status=status).inc()
    return status
