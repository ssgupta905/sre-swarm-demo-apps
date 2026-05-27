import asyncio
import random
from dataclasses import dataclass

from fastapi import APIRouter, HTTPException

from .metrics import error_rate


@dataclass
class ChaosState:
    error_rate: float = 0.0
    latency_ms: int = 0


state = ChaosState()
router = APIRouter(prefix="/chaos", tags=["chaos"])


@router.post("/error-rate")
async def set_error_rate(rate: float):
    if not 0.0 <= rate <= 1.0:
        raise HTTPException(400, "rate must be in [0.0, 1.0]")
    state.error_rate = rate
    error_rate.set(rate)
    return {"error_rate": state.error_rate}


@router.post("/latency")
async def set_latency(ms: int):
    if ms < 0:
        raise HTTPException(400, "ms must be >= 0")
    state.latency_ms = ms
    return {"latency_ms": state.latency_ms}


@router.post("/reset")
async def reset():
    state.error_rate = 0.0
    state.latency_ms = 0
    error_rate.set(0.0)
    return {"error_rate": 0.0, "latency_ms": 0}


@router.get("/status")
async def status():
    return {"error_rate": state.error_rate, "latency_ms": state.latency_ms}


async def apply_chaos():
    """Sleep for configured latency, then maybe raise 500 to simulate failure."""
    if state.latency_ms:
        await asyncio.sleep(state.latency_ms / 1000.0)
    if state.error_rate and random.random() < state.error_rate:
        raise HTTPException(500, "chaos: injected failure")
