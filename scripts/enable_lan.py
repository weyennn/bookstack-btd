#!/usr/bin/env python3
"""Switch a completed BookStack bootstrap from loopback to its configured LAN IP."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]


def get_value(content: str, key: str) -> str | None:
    match = re.search(rf"^{re.escape(key)}=(.*)$", content, flags=re.MULTILINE)
    return match.group(1).strip() if match else None


def replace_once(content: str, key: str, value: str) -> str:
    updated, count = re.subn(
        rf"^{re.escape(key)}=.*$", f"{key}={value}", content, flags=re.MULTILINE
    )
    if count != 1:
        raise RuntimeError(f"Expected exactly one {key} entry, found {count}.")
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", type=Path, default=ROOT / ".env")
    args = parser.parse_args()
    env_path = args.env.expanduser().resolve()
    if not env_path.is_file():
        print(f"ERROR: missing environment file: {env_path}", file=sys.stderr)
        return 1

    content = env_path.read_text(encoding="utf-8")
    marker = env_path.parent / ".bootstrap-admin-complete"
    if not marker.is_file():
        print(
            "ERROR: bootstrap completion marker is missing. Run ./scripts/bootstrap_admin.sh first.",
            file=sys.stderr,
        )
        return 1
    if get_value(content, "DEPLOYMENT_MODE") != "pilot":
        print("ERROR: enable_lan.py only applies to the NUC pilot mode.", file=sys.stderr)
        return 1
    if get_value(content, "BOOKSTACK_BOOTSTRAP_LOOPBACK") != "true":
        print("ERROR: environment is not in bootstrap-loopback mode.", file=sys.stderr)
        return 1
    if get_value(content, "BOOKSTACK_BIND_ADDRESS") != "127.0.0.1":
        print("ERROR: bootstrap-loopback mode must bind to 127.0.0.1.", file=sys.stderr)
        return 1

    app_url = get_value(content, "APP_URL")
    parsed = urlparse(app_url or "")
    if parsed.scheme != "http" or not parsed.hostname or parsed.path not in {"", "/"}:
        print("ERROR: APP_URL must be a LAN HTTP root URL before enabling LAN access.", file=sys.stderr)
        return 1

    content = replace_once(content, "BOOKSTACK_BIND_ADDRESS", parsed.hostname)
    content = replace_once(content, "BOOKSTACK_BOOTSTRAP_LOOPBACK", "false")
    env_path.write_text(content, encoding="utf-8")
    env_path.chmod(0o600)
    print(f"Enabled LAN binding on {parsed.hostname}. Recreate only BookStack now:")
    print("  docker compose up -d --force-recreate bookstack")
    print("Then validate the LAN URL, login, persistence, upload, and permissions as documented in docs/DEPLOYMENT.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
