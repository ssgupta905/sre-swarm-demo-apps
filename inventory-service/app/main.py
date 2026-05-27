import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel

from . import metrics as m
from .chaos import apply_chaos, router as chaos_router

ITEMS: dict[str, dict] = {
    "abc": {"id": "abc", "name": "Widget", "stock": 100},
    "def": {"id": "def", "name": "Gadget", "stock": 50},
    "ghi": {"id": "ghi", "name": "Sprocket", "stock": 25},
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    m.db_connections.set(4)
    m.active_total.set(len(ITEMS))
    m.error_rate.set(0.0)
    yield


app = FastAPI(title="inventory-service", lifespan=lifespan)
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


class ReserveIn(BaseModel):
    qty: int = 1


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}


@app.get("/metrics")
async def metrics_endpoint():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/items")
async def list_items():
    await apply_chaos()
    return {"items": list(ITEMS.values())}


@app.get("/api/items/{item_id}")
async def get_item(item_id: str):
    await apply_chaos()
    if item_id not in ITEMS:
        raise HTTPException(404, "not found")
    return ITEMS[item_id]


@app.post("/api/items/{item_id}/reserve")
async def reserve_item(item_id: str, body: ReserveIn):
    await apply_chaos()
    item = ITEMS.get(item_id)
    if not item:
        raise HTTPException(404, "not found")
    if item["stock"] < body.qty:
        raise HTTPException(409, "insufficient stock")
    item["stock"] -= body.qty
    return {"id": item_id, "reserved": body.qty, "stock": item["stock"]}
