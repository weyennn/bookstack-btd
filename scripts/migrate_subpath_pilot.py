#!/usr/bin/env python3
"""Convert a completed BookStack root LAN pilot into the isolated /bookstack proxy mode."""

from __future__ import annotations

import argparse
import ipaddress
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
        raise ValueError(f"Expected exactly one {key} entry, found {count}")
    return updated


def remove_once(content: str, key: str) -> str:
    updated, count = re.subn(rf"^{re.escape(key)}=.*\n?", "", content, flags=re.MULTILINE)
    if count != 1:
        raise ValueError(f"Expected exactly one {key} entry, found {count}")
    return updated


def migrate_env_content(content: str, lan_ip: str, proxy_port: int, proxy_cidr: str) -> str:
    """Return a converted non-secret environment string without writing any file."""
    try:
        parsed_lan_ip = ipaddress.ip_address(lan_ip)
    except ValueError as exc:
        raise ValueError("lan_ip must be a private IPv4 address") from exc
    if parsed_lan_ip.version != 4 or not parsed_lan_ip.is_private:
        raise ValueError("lan_ip must be a private IPv4 address")
    if not 1024 <= proxy_port <= 65535:
        raise ValueError("proxy_port must be an unprivileged TCP port")
    try:
        proxy_network = ipaddress.ip_network(proxy_cidr, strict=True)
    except ValueError as exc:
        raise ValueError("proxy_cidr must be a private IPv4 CIDR") from exc
    if proxy_network.version != 4 or not proxy_network.is_private or proxy_network.prefixlen == 0:
        raise ValueError("proxy_cidr must be a private IPv4 CIDR")

    if get_value(content, "DEPLOYMENT_MODE") != "pilot" or get_value(
        content, "BOOKSTACK_BOOTSTRAP_LOOPBACK"
    ) != "false":
        raise ValueError("only a completed root pilot can be converted")

    old_url = get_value(content, "APP_URL")
    old_parsed = urlparse(old_url or "")
    old_bind = get_value(content, "BOOKSTACK_BIND_ADDRESS")
    old_port = get_value(content, "BOOKSTACK_HTTP_PORT")
    if not old_port or not old_port.isdigit():
        raise ValueError("only a completed root pilot can be converted")
    try:
        old_url_port = old_parsed.port
    except ValueError as exc:
        raise ValueError("only a completed root pilot can be converted") from exc
    if (
        old_parsed.scheme != "http"
        or old_parsed.hostname != lan_ip
        or old_parsed.path not in {"", "/"}
        or old_bind != lan_ip
        or old_url_port != int(old_port)
    ):
        raise ValueError("only a completed root pilot can be converted")

    for key in ("BOOKSTACK_BIND_ADDRESS", "BOOKSTACK_HTTP_PORT"):
        content = remove_once(content, key)
    content = replace_once(content, "DEPLOYMENT_MODE", "pilot-subpath")
    content = replace_once(content, "APP_URL", f"http://{lan_ip}:{proxy_port}/bookstack")
    content = replace_once(content, "APP_PROXIES", str(proxy_network))
    content = replace_once(content, "BOOKSTACK_BOOTSTRAP_LOOPBACK", "false")

    marker = "BOOKSTACK_BOOTSTRAP_LOOPBACK=false\n"
    insertion = (
        marker
        + "# Isolated Nginx edge for the BookStack LAN subpath.\n"
        + "BOOKSTACK_PROXY_IMAGE=nginx:1.27.5-alpine\n"
        + f"BOOKSTACK_PROXY_BIND_ADDRESS={lan_ip}\n"
        + f"BOOKSTACK_PROXY_HTTP_PORT={proxy_port}\n"
    )
    if content.count(marker) != 1:
        raise ValueError("Expected exactly one bootstrap completion entry")
    return content.replace(marker, insertion, 1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", type=Path, default=ROOT / ".env")
    parser.add_argument("--lan-ip", required=True)
    parser.add_argument("--proxy-port", type=int, default=8603)
    parser.add_argument("--proxy-cidr", required=True)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write the verified conversion in-place. Without this flag, make no change.",
    )
    args = parser.parse_args()
    env_path = args.env.expanduser().resolve()
    if not env_path.is_file():
        print(f"ERROR: missing environment file: {env_path}", file=sys.stderr)
        return 1

    try:
        migrated = migrate_env_content(
            env_path.read_text(encoding="utf-8"),
            args.lan_ip,
            args.proxy_port,
            args.proxy_cidr,
        )
    except ValueError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

    new_url = f"http://{args.lan_ip}:{args.proxy_port}/bookstack"
    if not args.apply:
        print("Validated root-pilot to subpath conversion. No file changed.")
        print(f"Target URL: {new_url}")
        print("Re-run with --apply only after a verified BookStack backup.")
        return 0

    env_path.write_text(migrated, encoding="utf-8")
    env_path.chmod(0o600)
    print("Subpath environment written (mode 0600). No secret values were printed.")
    print(f"Target URL: {new_url}")
    print("Next: run ./scripts/preflight_subpath.sh, then use compose.subpath.yaml.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
