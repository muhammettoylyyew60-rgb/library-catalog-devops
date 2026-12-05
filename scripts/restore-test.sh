#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

backup_file="${1:-}"
if [[ ! -f "$backup_file" ]]; then
  echo "Usage: $0 backups/<file>.dump" >&2
  exit 1
fi

test_db="library_restore_$(date +%Y%m%d_%H%M%S)_$$"

docker compose exec -T db createdb -U library_user "$test_db"
docker compose exec -T db pg_restore \
  -U library_user \
  -d "$test_db" \
  --single-transaction < "$backup_file"

query='SELECT b.id, b.title, a.name AS author, c.name AS category, b.publication_year
       FROM books AS b
       JOIN authors AS a ON a.id = b.author_id
       JOIN categories AS c ON c.id = b.category_id
       ORDER BY b.id;'

catalog_csv() {
  docker compose exec -T db psql -X -v ON_ERROR_STOP=1 \
    -U library_user -d "$1" --csv -c "$query"
}

original_catalog=$(catalog_csv library)
restored_catalog=$(catalog_csv "$test_db")

printf 'Restored database: %s\n' "$test_db"
printf '%s\n' "$restored_catalog"

if [[ "$original_catalog" == "$restored_catalog" ]]; then
  echo "PASS: restored catalog matches the original"
else
  echo "FAIL: restored catalog differs from the original" >&2
  exit 1
fi
