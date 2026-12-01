#!/bin/sh
# Prepare the database and model, then start the web server.
set -e
python -m scripts.seed
python -m scripts.train_triage
# --no-access-log: the app already writes one JSON line per request.
exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port "${PORT:-8000}" \
  --no-access-log --proxy-headers
