# sre-swarm-demo-apps

Four toy FastAPI microservices used as monitoring targets by the
[sre-swarm](https://github.com/) copilot project. Each service exposes
realistic Prometheus metrics plus chaos-injection endpoints so the swarm
has something interesting to observe and repair.

## Services

| Service               | Port | Calls                              |
|-----------------------|------|------------------------------------|
| orders-service        | 8001 | payments-service, notifications-service |
| inventory-service     | 8002 | —                                  |
| payments-service      | 8003 | inventory-service                  |
| notifications-service | 8004 | —                                  |

Dependency graph (checkout flow):

```
orders -> payments -> inventory
   \-> notifications
```

## Metrics (per service)

Every service exposes `/metrics` with:

- `{svc}_requests_total{method,endpoint,status}` — counter
- `{svc}_request_duration_seconds{endpoint}` — histogram
- `{svc}_error_rate` — gauge (driven by chaos)
- `{svc}_active_total` — gauge
- `{svc}_db_connections` — gauge
- `{svc}_downstream_calls_total{target,status}` — counter

`{svc}` is the short prefix: `orders`, `inventory`, `payments`,
`notifications`.

## Run locally

```bash
make up         # 4 services + Prometheus (9090) + Grafana (3000, anonymous viewer)
make traffic    # background loop generating realistic checkout traffic
```

Then point the swarm at `http://localhost:9090` (its default) and start it.
Verify scrape targets are healthy at <http://localhost:9090/targets>.

Smoke test one endpoint:

```bash
curl localhost:8001/healthz
curl -X POST localhost:8001/api/orders -H 'content-type: application/json' \
     -d '{"item_id":"abc","qty":2}'
curl localhost:8001/metrics
```

## Chaos

Inject failure or latency on any service:

```bash
curl -X POST 'localhost:8001/chaos/error-rate?rate=0.3'
curl -X POST 'localhost:8001/chaos/latency?ms=400'
curl -X POST 'localhost:8001/chaos/reset'
```

The swarm's `chaos_replay` tool replays scenarios against these endpoints.

## Kubernetes

```bash
kubectl create ns sre-demo
kubectl apply -f k8s/
```

Manifests target namespace `sre-demo` and use service names matching the
swarm's CLAUDE.md (e.g. `svc/orders-service:80`).

## How the swarm uses this

The swarm scrapes `/metrics` via Prometheus, queries those exact metric
names for alert evaluation, and POSTs to `/chaos/*` to reproduce incidents
in a sandbox. See the swarm repo's `CLAUDE.md` for the contract.

## End-to-end demo flow

1. `make up` — services, Prometheus (9090), Grafana (3000)
2. `make traffic` — synthetic checkout load
3. Start the swarm: `sre-swarm web --host 127.0.0.1 --port 8080`
4. `make chaos-orders` — inject 30% error rate + 400ms latency on orders-service
5. The swarm observer detects the SLO breach, opens an incident, and walks
   through Triage → RCA → Predict → (Chaos Replay HITL) → Heal plan (HITL).
6. `make chaos-reset` — back to healthy.

## Layout

```
.
├── orders-service/
├── inventory-service/
├── payments-service/
├── notifications-service/
├── prometheus/prometheus.yml
├── grafana/provisioning/
├── k8s/
├── docker-compose.yml
├── Makefile
└── README.md
```
