#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
umask 077
mkdir -p backups

backup_file=$(mktemp --suffix=.dump "backups/library_$(date +%Y%m%d_%H%M%S)_XXXXXX")
trap 'rm -f -- "$backup_file"' EXIT

docker compose exec -T db pg_dump \
  -U library_user \
  -d library \
  --format=custom > "$backup_file"

docker compose exec -T db pg_restore --list < "$backup_file" > /dev/null

trap - EXIT
printf 'Backup created: %s\n' "$backup_file"
