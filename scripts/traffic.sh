#!/usr/bin/env bash
# Synthetic checkout traffic for the demo cluster. Ctrl-C to stop.
set -u

trap 'echo; echo "traffic stopped"; exit 0' INT TERM

i=0
while :; do
  i=$((i+1))
  item="sku-$((RANDOM % 50))"
  qty=$((1 + RANDOM % 4))
  curl -fsS -o /dev/null -X POST "http://localhost:8001/api/orders" \
       -H 'content-type: application/json' \
       -d "{\"item_id\":\"$item\",\"qty\":$qty}" || true
  if (( i % 7 == 0 )); then
    curl -fsS -o /dev/null "http://localhost:8002/api/items/$item" || true
  fi
  if (( i % 11 == 0 )); then
    curl -fsS -o /dev/null "http://localhost:8004/api/notify?to=demo" || true
  fi
  sleep 0.4
done
