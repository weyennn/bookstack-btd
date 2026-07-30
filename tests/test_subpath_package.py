"""Static contract tests for the isolated BookStack LAN subpath pilot."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_validator():
    path = ROOT / "scripts" / "validate_env.py"
    spec = importlib.util.spec_from_file_location("bookstack_validate_env", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SubpathPackageTests(unittest.TestCase):
    def test_subpath_compose_publishes_only_proxy_and_keeps_bookstack_internal(self):
        compose = yaml.safe_load((ROOT / "compose.subpath.yaml").read_text(encoding="utf-8"))
        services = compose["services"]

        self.assertIn("proxy", services)
        self.assertNotIn("ports", services["bookstack"])
        self.assertEqual(services["bookstack"]["expose"], ["80"])
        self.assertEqual(
            services["proxy"]["ports"],
            [
                "${BOOKSTACK_PROXY_BIND_ADDRESS:?Set BOOKSTACK_PROXY_BIND_ADDRESS}:"
                "${BOOKSTACK_PROXY_HTTP_PORT:?Set BOOKSTACK_PROXY_HTTP_PORT}:8080"
            ],
        )
        self.assertEqual(services["proxy"]["networks"], ["edge"])
        self.assertEqual(
            services["proxy"]["image"],
            "${BOOKSTACK_PROXY_IMAGE:?Set BOOKSTACK_PROXY_IMAGE}",
        )
        self.assertTrue(compose["networks"]["edge"]["external"])
        self.assertTrue(compose["networks"]["backend"]["external"])
        self.assertTrue(compose["volumes"]["bookstack_config"]["external"])
        self.assertTrue(compose["volumes"]["mariadb_data"]["external"])

    def test_subpath_preflight_checks_live_edge_cidr_before_starting(self):
        preflight = (ROOT / "scripts" / "preflight_subpath.sh").read_text(encoding="utf-8")

        self.assertIn("docker network inspect bookstack-btd-edge", preflight)
        self.assertIn("APP_PROXIES", preflight)
        self.assertIn("does not match live bookstack-btd-edge subnet", preflight)

    def test_proxy_strips_only_public_prefix_and_forwards_public_identity(self):
        config = (ROOT / "nginx" / "bookstack.conf.template").read_text(encoding="utf-8")

        for expected in (
            "location = /bookstack",
            "return 301 /bookstack/;",
            "location ^~ /bookstack/",
            "proxy_pass http://bookstack:80/;",
            "proxy_set_header Host $http_host;",
            "proxy_set_header X-Forwarded-Host $http_host;",
            "proxy_set_header X-Forwarded-Port ${BOOKSTACK_PROXY_HTTP_PORT};",
            "proxy_set_header X-Forwarded-Proto $scheme;",
            "absolute_redirect off;",
        ):
            self.assertIn(expected, config)

    def test_pilot_subpath_contract_requires_specific_proxy_cidr_and_http_cookie_policy(self):
        validator = load_validator()
        values = {
            "BOOKSTACK_IMAGE": "lscr.io/linuxserver/bookstack:26.05.3",
            "MARIADB_IMAGE": "mariadb:11.4.9",
            "DEPLOYMENT_MODE": "pilot-subpath",
            "BOOKSTACK_BOOTSTRAP_LOOPBACK": "false",
            "BOOKSTACK_PROXY_IMAGE": "nginx:1.27.5-alpine",
            "BOOKSTACK_PROXY_BIND_ADDRESS": "10.14.7.239",
            "BOOKSTACK_PROXY_HTTP_PORT": "8603",
            "APP_URL": "http://10.14.7.239:8603/bookstack",
            "APP_PROXIES": "192.168.224.0/20",
            "SESSION_COOKIE_NAME": "bookstack_btd_session",
            "SESSION_SECURE_COOKIE": "false",
            "PUID": "1002",
            "PGID": "1002",
            "TZ": "Asia/Jakarta",
            "APP_LANG": "id",
            "APP_DISPLAY_TIMEZONE": "Asia/Jakarta",
            "APP_KEY": "base64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
            "MARIADB_DATABASE": "bookstack",
            "MARIADB_USER": "bookstack",
            "MARIADB_PASSWORD": "a" * 64,
            "MAIL_DRIVER": "log",
            "MAIL_FROM": "knowledge-base@btd.internal",
            "MAIL_FROM_NAME": "BTD Knowledge Base",
        }

        validator.validate(values)

    def test_pilot_subpath_rejects_non_numeric_proxy_port(self):
        validator = load_validator()
        values = {
            "BOOKSTACK_IMAGE": "lscr.io/linuxserver/bookstack:26.05.3",
            "MARIADB_IMAGE": "mariadb:11.4.9",
            "DEPLOYMENT_MODE": "pilot-subpath",
            "BOOKSTACK_BOOTSTRAP_LOOPBACK": "false",
            "BOOKSTACK_PROXY_IMAGE": "nginx:1.27.5-alpine",
            "BOOKSTACK_PROXY_BIND_ADDRESS": "10.14.7.239",
            "BOOKSTACK_PROXY_HTTP_PORT": "not-a-port",
            "APP_URL": "http://10.14.7.239:8603/bookstack",
            "APP_PROXIES": "192.168.224.0/20",
            "SESSION_COOKIE_NAME": "bookstack_btd_session",
            "SESSION_SECURE_COOKIE": "false",
            "PUID": "1002",
            "PGID": "1002",
            "TZ": "Asia/Jakarta",
            "APP_LANG": "id",
            "APP_DISPLAY_TIMEZONE": "Asia/Jakarta",
            "APP_KEY": "base64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
            "MARIADB_DATABASE": "bookstack",
            "MARIADB_USER": "bookstack",
            "MARIADB_PASSWORD": "a" * 64,
            "MAIL_DRIVER": "log",
            "MAIL_FROM": "knowledge-base@btd.internal",
            "MAIL_FROM_NAME": "BTD Knowledge Base",
        }

        with self.assertRaisesRegex(ValueError, "unprivileged TCP port"):
            validator.validate(values)

    def test_pilot_subpath_rejects_wildcard_proxy_trust(self):
        validator = load_validator()
        values = {
            "BOOKSTACK_IMAGE": "lscr.io/linuxserver/bookstack:26.05.3",
            "MARIADB_IMAGE": "mariadb:11.4.9",
            "DEPLOYMENT_MODE": "pilot-subpath",
            "BOOKSTACK_BOOTSTRAP_LOOPBACK": "false",
            "BOOKSTACK_PROXY_IMAGE": "nginx:1.27.5-alpine",
            "BOOKSTACK_PROXY_BIND_ADDRESS": "10.14.7.239",
            "BOOKSTACK_PROXY_HTTP_PORT": "8603",
            "APP_URL": "http://10.14.7.239:8603/bookstack",
            "APP_PROXIES": "*",
            "SESSION_COOKIE_NAME": "bookstack_btd_session",
            "SESSION_SECURE_COOKIE": "false",
            "PUID": "1002",
            "PGID": "1002",
            "TZ": "Asia/Jakarta",
            "APP_LANG": "id",
            "APP_DISPLAY_TIMEZONE": "Asia/Jakarta",
            "APP_KEY": "base64:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=",
            "MARIADB_DATABASE": "bookstack",
            "MARIADB_USER": "bookstack",
            "MARIADB_PASSWORD": "a" * 64,
            "MAIL_DRIVER": "log",
            "MAIL_FROM": "knowledge-base@btd.internal",
            "MAIL_FROM_NAME": "BTD Knowledge Base",
        }

        with self.assertRaisesRegex(ValueError, "wildcards are forbidden"):
            validator.validate(values)


if __name__ == "__main__":
    unittest.main()
