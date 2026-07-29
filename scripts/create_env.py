#!/usr/bin/env python3
"""Create a server-only BookStack .env with fresh secrets without printing them."""

from __future__ import annotations

import argparse
import base64
import re
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / ".env.example"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / ".env",
        help="Destination .env path (default: project-root .env)",
    )
    return parser.parse_args()


def replace_once(content: str, key: str, value: str) -> str:
    pattern = rf"^{re.escape(key)}=CHANGE_ME_GENERATE_ON_NUC$"
    updated, count = re.subn(pattern, f"{key}={value}", content, flags=re.MULTILINE)
    if count != 1:
        raise RuntimeError(f"Expected exactly one placeholder for {key}, found {count}.")
    return updated


def main() -> int:
    args = parse_args()
    target = args.output.expanduser().resolve()

    if target.exists():
        print(f"Refusing to overwrite existing {target}. Review it manually instead.", file=sys.stderr)
        return 1
    if not TEMPLATE.exists():
        print(f"Missing template: {TEMPLATE}", file=sys.stderr)
        return 1

    content = TEMPLATE.read_text(encoding="utf-8")
    app_key = "base64:" + base64.b64encode(secrets.token_bytes(32)).decode("ascii")
    content = replace_once(content, "APP_KEY", app_key)
    content = replace_once(content, "MARIADB_PASSWORD", secrets.token_hex(32))

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    target.chmod(0o600)
    print(f"Created {target} with fresh server-only secrets (mode 0600). Secrets were not printed.")
    print("Next: verify PUID/PGID and run ./scripts/preflight.sh")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
