#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
env_file="${BOOKSTACK_ENV_FILE:-$root/.env}"

if [[ ! -f "$env_file" ]]; then
  printf 'ERROR: %s does not exist. Run: python3 scripts/create_env.py\n' "$env_file" >&2
  exit 1
fi

python3 scripts/validate_env.py --env "$env_file"

bind_address="$(awk -F= '/^BOOKSTACK_BIND_ADDRESS=/{print $2}' "$env_file")"
port="$(awk -F= '/^BOOKSTACK_HTTP_PORT=/{print $2}' "$env_file")"
if [[ "$bind_address" != "127.0.0.1" && "$bind_address" != "0.0.0.0" ]] \
  && ! ip -o addr show | awk '{print $4}' | cut -d/ -f1 | grep -Fxq "$bind_address"; then
  printf 'ERROR: BOOKSTACK_BIND_ADDRESS %s is not assigned to this host. Update .env before deployment.\n' "$bind_address" >&2
  exit 1
fi
if ss -ltnH | grep -Eq "(:|])${port}[[:space:]]"; then
  printf 'ERROR: host port %s is already in use. Choose another port before deployment.\n' "$port" >&2
  exit 1
fi

# Do not render Compose output; it could expand secrets into terminal logs.
docker compose --env-file "$env_file" config --quiet
printf 'Compose contract: OK\n'
printf 'Port %s: available\n' "$port"
printf 'Preflight passed. No containers were started.\n'
