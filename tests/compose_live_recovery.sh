#!/usr/bin/env bash
set -euo pipefail
# Credentials are passed to collector only; never dump Docker environment or raw feed.
docker compose --profile live up -d --build --wait
cid=$(docker compose ps -q collector)
test -n "$cid"
wait_healthy() {
  for i in $(seq 1 90); do
    if curl --fail --silent --max-time 3 http://127.0.0.1:8000/v1/collector-status | python -c 'import sys,json; r=json.load(sys.stdin); assert r["status"]=="HEALTHY" and r["successes"]>=1 and r["snapshot_status"]=="RECENT_SNAPSHOT" and not r["production_model_loaded"]' 2>/dev/null; then return 0; fi
    sleep 2
  done
  return 1
}
wait_healthy
sleep 11
before=$(docker inspect --format '{{.RestartCount}}' "$cid")
pid=$(docker inspect --format '{{.State.Pid}}' "$cid")
test "$pid" -gt 1
sudo kill -KILL "$pid"
for i in $(seq 1 90); do
  after=$(docker inspect --format '{{.RestartCount}}' "$cid")
  if [ "$after" -gt "$before" ]; then break; fi
  sleep 2
done
test "$after" -gt "$before"
wait_healthy
docker compose stop collector
curl --fail --silent http://127.0.0.1:8000/v1/collector-status | python -c 'import sys,json; r=json.load(sys.stdin); assert r["status"]=="STOPPED" and not r["production_model_loaded"]'
echo "Authenticated collector container crash recovery passed; graceful stop verified."
