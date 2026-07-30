#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
env_file="${BOOKSTACK_ENV_FILE:-$root/.env}"

if [[ ! -f "$env_file" ]]; then
  printf 'ERROR: %s does not exist.\n' "$env_file" >&2
  exit 1
fi

python3 scripts/validate_env.py --env "$env_file"
mode="$(awk -F= '/^DEPLOYMENT_MODE=/{print $2}' "$env_file")"
if [[ "$mode" != "pilot-subpath" ]]; then
  printf 'ERROR: preflight_subpath.sh requires DEPLOYMENT_MODE=pilot-subpath.\n' >&2
  exit 1
fi

bind_address="$(awk -F= '/^BOOKSTACK_PROXY_BIND_ADDRESS=/{print $2}' "$env_file")"
port="$(awk -F= '/^BOOKSTACK_PROXY_HTTP_PORT=/{print $2}' "$env_file")"
if ! ip -o addr show | awk '{print $4}' | cut -d/ -f1 | grep -Fxq "$bind_address"; then
  printf 'ERROR: BOOKSTACK_PROXY_BIND_ADDRESS %s is not assigned to this host.\n' "$bind_address" >&2
  exit 1
fi
if ss -ltnH | grep -Eq "(:|])${port}[[:space:]]"; then
  printf 'ERROR: host port %s is already in use. Choose another port before migration.\n' "$port" >&2
  exit 1
fi

live_edge_cidr="$(docker network inspect bookstack-btd-edge --format '{{range .IPAM.Config}}{{.Subnet}}{{end}}' 2>/dev/null || true)"
trusted_proxy_cidr="$(awk -F= '/^APP_PROXIES=/{print $2}' "$env_file")"
if [[ -z "$live_edge_cidr" ]]; then
  printf 'ERROR: bookstack-btd-edge does not exist; this overlay only migrates an existing root pilot.\n' >&2
  exit 1
fi
if [[ "$trusted_proxy_cidr" != "$live_edge_cidr" ]]; then
  printf 'ERROR: APP_PROXIES %s does not match live bookstack-btd-edge subnet %s.\n' \
    "$trusted_proxy_cidr" "$live_edge_cidr" >&2
  exit 1
fi

# Do not render Compose output; it could expand secrets into terminal logs.
docker compose --env-file "$env_file" -f compose.subpath.yaml config --quiet
printf 'Subpath Compose contract: OK\n'
printf 'Port %s: available\n' "$port"
printf 'Subpath preflight passed. No containers were started.\n'
