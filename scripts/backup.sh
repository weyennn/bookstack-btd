#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
backup_root="${1:-$root/backups}"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
destination="$backup_root/bookstack-btd-$stamp"

if [[ ! -f .env ]]; then
  printf 'ERROR: .env does not exist.\n' >&2
  exit 1
fi
if ! docker compose ps --status running --services | grep -Fxq mariadb; then
  printf 'ERROR: MariaDB is not running.\n' >&2
  exit 1
fi
if ! docker compose ps --status running --services | grep -Fxq bookstack; then
  printf 'ERROR: BookStack is not running.\n' >&2
  exit 1
fi

mkdir -p "$destination"
printf 'Exporting scoped MariaDB database...\n'
docker compose exec -T mariadb sh -c \
  'exec mariadb-dump --single-transaction --routines --events -u"$MARIADB_USER" -p"$MARIADB_PASSWORD" "$MARIADB_DATABASE"' \
  > "$destination/bookstack.sql"

printf 'Archiving persistent BookStack configuration and uploads...\n'
docker run --rm --network none \
  -v bookstack-btd-config:/source:ro \
  -v "$destination":/backup \
  alpine:3.20 \
  tar -C /source -czf /backup/bookstack-config.tar.gz .

(
  cd "$destination"
  sha256sum bookstack.sql bookstack-config.tar.gz > SHA256SUMS
)
printf 'Backup created: %s\n' "$destination"
printf 'Copy this directory to storage outside the NUC and test restoration before relying on it.\n'
