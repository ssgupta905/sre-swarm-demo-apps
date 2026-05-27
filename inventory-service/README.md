# inventory-service

Toy inventory API on port `8002`. Exposes `GET /api/items`,
`GET /api/items/{id}`, `POST /api/items/{id}/reserve`, plus `/healthz`,
`/metrics`, and `/chaos/*`. Called by `payments-service` during order
fulfillment.

Run locally:

```bash
pip install -r requirements.txt
uvicorn app.main:app --port 8002 --reload
```
