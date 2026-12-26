#!/bin/bash
set -eu
cd "$(dirname "$0")"
for f in "$HOME"/Downloads/*dellivery_pack*/ndr_events.jsonl; do
  if [[ -f "$f" ]]; then export EVENTS="$f"; break; fi
done
export PORT=8765
export DB=pilot.db
python3 app.py &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for n in {1..60}; do
  kill -0 "$pid" || exit 1
  if curl -fsS "http://127.0.0.1:$PORT/health" 2>/dev/null >/dev/null; then
    open "http://127.0.0.1:$PORT/"
    break
  fi
  sleep 1
done
wait "$pid"
