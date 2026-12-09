#!/usr/bin/env bash
# Space entry point: fresh simulated data on every start, the simulator as the 3 cameras, then the web server.
set -e

date   # must end in +07: otherwise every time on the site is 7 hours off
cd backend
python seed.py --force

# the cameras start once the server answers
(
  for _ in $(seq 1 90); do
    curl -sf http://127.0.0.1:7860/api/public-config >/dev/null && break
    sleep 1
  done
  exec python simulator.py --url http://127.0.0.1:7860 --fast
) &

exec uvicorn app.main:app --host 0.0.0.0 --port 7860
