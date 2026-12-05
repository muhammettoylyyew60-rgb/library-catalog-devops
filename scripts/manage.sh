#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

case "${1:-}" in
  deploy)
    docker compose up -d --build --wait
    curl --fail --silent --show-error \
      --retry 5 --retry-connrefused --max-time 5 \
      http://127.0.0.1:8000/health
    ;;
  stop)
    docker compose stop
    ;;
  status)
    docker compose ps --all
    ;;
  logs)
    docker compose logs --tail=30 app db
    ;;
  stats)
    docker compose stats --no-stream
    ;;
  *)
    echo "Usage: $0 {deploy|stop|status|logs|stats}" >&2
    exit 2
    ;;
esac
