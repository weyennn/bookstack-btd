#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

if [[ ! -f .env ]]; then
  printf 'ERROR: .env does not exist. Run scripts/create_env.py and scripts/preflight.sh first.\n' >&2
  exit 1
fi
python3 scripts/validate_env.py --env .env
if [[ "$(awk -F= '/^DEPLOYMENT_MODE=/{print $2}' .env)" != "pilot" ]] \
  || [[ "$(awk -F= '/^BOOKSTACK_BOOTSTRAP_LOOPBACK=/{print $2}' .env)" != "true" ]]; then
  printf 'ERROR: bootstrap_admin.sh only runs during the loopback-only pilot bootstrap.\n' >&2
  exit 1
fi
if [[ -e "$root/.bootstrap-admin-complete" ]]; then
  printf 'ERROR: bootstrap marker already exists; refusing to re-run initial-admin replacement.\n' >&2
  exit 1
fi
if ! docker compose ps --status running --services | grep -Fxq bookstack; then
  printf 'ERROR: BookStack is not running. Start it first with: docker compose up -d\n' >&2
  exit 1
fi

read -r -p 'Initial administrator email: ' admin_email
read -r -p 'Initial administrator display name: ' admin_name
if [[ ! "$admin_email" =~ ^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$ ]]; then
  printf 'ERROR: provide a valid email-format login name.\n' >&2
  exit 1
fi
if [[ ${#admin_name} -lt 2 ]]; then
  printf 'ERROR: display name must contain at least two characters.\n' >&2
  exit 1
fi

printf '\nA random initial password will be printed once below. Save it in a password manager.\n'
printf 'The command replaces the default admin@admin.com account before the application is opened to LAN.\n\n'
docker compose exec bookstack php /app/www/artisan bookstack:create-admin \
  --initial --generate-password --email="$admin_email" --name="$admin_name"
install -m 600 /dev/null "$root/.bootstrap-admin-complete"
printf '\nInitial administrator updated. Use the printed password to log in, then change it in My Account > Access & Security.\n'
printf 'Bootstrap completion marker created; LAN binding may now be enabled.\n'
