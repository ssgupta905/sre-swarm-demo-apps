# notifications-service

Toy notifications API on port `8004`. Exposes `GET /api/notifications`,
`POST /api/notifications`, plus `/healthz`, `/metrics`, and `/chaos/*`.
Called by `orders-service` after order creation.

Run locally:

```bash
pip install -r requirements.txt
uvicorn app.main:app --port 8004 --reload
```
