#!/usr/bin/env bash
# Render entry point: fresh simulated data on every start, the simulator as the 3 cameras, then the web server.
# Render's free plan wipes the disk whenever the service sleeps or restarts, so every start seeds again.
set -e

PORT="${PORT:-10000}"
date   # must end in +07: otherwise every time on the site is 7 hours off
cd backend
python seed.py --force

# the cameras start once the server answers; they post from inside the container, so the server treats them as local
(
  for _ in $(seq 1 90); do
    curl -sf "http://127.0.0.1:${PORT}/api/public-config" >/dev/null && break
    sleep 1
  done
  exec python simulator.py --url "http://127.0.0.1:${PORT}" --fast
) &

# Never trust X-Forwarded-For from everyone (--forwarded-allow-ips="*"): a visitor could send 127.0.0.1 and be
# treated as the laptop. Visitors reach us through Render's proxy, never from loopback, so they stay "public".
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT}"
