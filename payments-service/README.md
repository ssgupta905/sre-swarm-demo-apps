# payments-service

Toy payments API on port `8003`. Exposes `GET /api/payments`,
`GET /api/payments/{id}`, `POST /api/payments`, plus `/healthz`,
`/metrics`, and `/chaos/*`. On payment creation it calls
`inventory-service` to verify stock, incrementing
`payments_downstream_calls_total{target="inventory",status}`.

Run locally:

```bash
pip install -r requirements.txt
uvicorn app.main:app --port 8003 --reload
```
