.PHONY: up down build logs k8s-apply k8s-delete traffic \
        chaos-orders chaos-inventory chaos-payments chaos-notifications \
        chaos-reset

up:
	docker compose up --build -d

down:
	docker compose down -v

build:
	docker compose build

logs:
	docker compose logs -f

k8s-apply:
	kubectl apply -f k8s/

k8s-delete:
	kubectl delete -f k8s/ --ignore-not-found

chaos-orders:
	curl -fsS -X POST 'http://localhost:8001/chaos/error-rate?rate=0.3'
	curl -fsS -X POST 'http://localhost:8001/chaos/latency?ms=400'

chaos-inventory:
	curl -fsS -X POST 'http://localhost:8002/chaos/error-rate?rate=0.3'
	curl -fsS -X POST 'http://localhost:8002/chaos/latency?ms=400'

chaos-payments:
	curl -fsS -X POST 'http://localhost:8003/chaos/error-rate?rate=0.3'
	curl -fsS -X POST 'http://localhost:8003/chaos/latency?ms=400'

chaos-notifications:
	curl -fsS -X POST 'http://localhost:8004/chaos/error-rate?rate=0.3'
	curl -fsS -X POST 'http://localhost:8004/chaos/latency?ms=400'

chaos-reset:
	@for p in 8001 8002 8003 8004; do \
		curl -fsS -X POST "http://localhost:$$p/chaos/reset" || true; \
	done

traffic:
	@./scripts/traffic.sh
