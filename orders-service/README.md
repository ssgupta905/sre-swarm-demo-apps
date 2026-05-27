# orders-service

Toy orders API on port `8001`. Exposes `GET /api/orders`,
`GET /api/orders/{id}`, `POST /api/orders`, plus `/healthz`, `/metrics`,
and `/chaos/*`. On order creation it calls `payments-service` and
`notifications-service`, incrementing
`orders_downstream_calls_total{target,status}`.

Run locally:

```bash
pip install -r requirements.txt
uvicorn app.main:app --port 8001 --reload
```
