#!/usr/bin/env bash
set -euo pipefail
# No live profile, no credentials or calls to MTA.
docker compose up -d --build --wait redis web
wait_web() {
  for i in $(seq 1 60); do
    if curl --fail --silent --max-time 3 http://127.0.0.1:8000/health >/dev/null; then return; fi
    sleep 2
  done
  return 1
}
wait_web
cid=$(docker compose ps -q web)
test "$(docker inspect --format '{{.Config.User}}' "$cid")" = "10001:10001"
test "$(docker inspect --format '{{.HostConfig.ReadonlyRootfs}}' "$cid")" = true
test "$(docker inspect --format '{{.HostConfig.RestartPolicy.Name}}' "$cid")" = on-failure
docker compose exec -T redis redis-cli ping | grep -Fx PONG
test -z "$(docker compose port redis 6379 2>/dev/null || true)"
curl --fail --silent http://127.0.0.1:8000/v1/collector-status | python -c 'import sys,json; r=json.load(sys.stdin); assert r["status"] in ("NOT_CONFIGURED","UNAVAILABLE"); assert not r["production_model_loaded"]'
# Docker requires a container to have run for ten seconds before restart policy applies.
sleep 11
before=$(docker inspect --format '{{.RestartCount}}' "$cid")
host_pid=$(docker inspect --format '{{.State.Pid}}' "$cid")
test "$host_pid" -gt 1
# Host-side signal simulates a crash, not an explicit Docker stop.
sudo kill -KILL "$host_pid"
for i in $(seq 1 60); do
  after=$(docker inspect --format '{{.RestartCount}}' "$cid")
  if [ "$after" -gt "$before" ]; then break; fi
  sleep 2
done
test "$after" -gt "$before"
wait_web
echo "Compose recovery passed: local-only web, private Redis, non-root/read-only web, web process restarted and health restored."
