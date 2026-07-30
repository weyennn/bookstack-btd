"""Tests for safe conversion of an already-running root pilot to the isolated subpath pilot."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_migrator():
    path = ROOT / "scripts" / "migrate_subpath_pilot.py"
    spec = importlib.util.spec_from_file_location("bookstack_migrate_subpath", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ROOT_PILOT_ENV = """DEPLOYMENT_MODE=pilot
BOOKSTACK_BIND_ADDRESS=10.14.7.239
BOOKSTACK_BOOTSTRAP_LOOPBACK=false
BOOKSTACK_HTTP_PORT=8602
APP_URL=http://10.14.7.239:8602
APP_PROXIES=
SESSION_COOKIE_NAME=bookstack_btd_session
SESSION_SECURE_COOKIE=false
"""


class SubpathMigrationTests(unittest.TestCase):
    def test_converts_only_completed_root_pilot_to_canonical_subpath(self):
        migrator = load_migrator()

        migrated = migrator.migrate_env_content(
            ROOT_PILOT_ENV,
            lan_ip="10.14.7.239",
            proxy_port=8603,
            proxy_cidr="192.168.224.0/20",
        )

        self.assertIn("DEPLOYMENT_MODE=pilot-subpath", migrated)
        self.assertIn("BOOKSTACK_PROXY_IMAGE=nginx:1.27.5-alpine", migrated)
        self.assertIn("BOOKSTACK_PROXY_BIND_ADDRESS=10.14.7.239", migrated)
        self.assertIn("BOOKSTACK_PROXY_HTTP_PORT=8603", migrated)
        self.assertIn("APP_URL=http://10.14.7.239:8603/bookstack", migrated)
        self.assertIn("APP_PROXIES=192.168.224.0/20", migrated)
        self.assertIn("SESSION_SECURE_COOKIE=false", migrated)
        self.assertNotIn("BOOKSTACK_BIND_ADDRESS=10.14.7.239", migrated)
        self.assertNotIn("BOOKSTACK_HTTP_PORT=8602", migrated)

    def test_rejects_untrusted_or_non_cidr_proxy_network(self):
        migrator = load_migrator()

        with self.assertRaisesRegex(ValueError, "private IPv4 CIDR"):
            migrator.migrate_env_content(
                ROOT_PILOT_ENV,
                lan_ip="10.14.7.239",
                proxy_port=8603,
                proxy_cidr="0.0.0.0/0",
            )

    def test_refuses_to_convert_a_non_root_or_unfinished_pilot(self):
        migrator = load_migrator()

        with self.assertRaisesRegex(ValueError, "completed root pilot"):
            migrator.migrate_env_content(
                ROOT_PILOT_ENV.replace("BOOKSTACK_BOOTSTRAP_LOOPBACK=false", "BOOKSTACK_BOOTSTRAP_LOOPBACK=true"),
                lan_ip="10.14.7.239",
                proxy_port=8603,
                proxy_cidr="192.168.224.0/20",
            )

    def test_refuses_a_malformed_root_pilot_port_without_traceback(self):
        migrator = load_migrator()

        with self.assertRaisesRegex(ValueError, "completed root pilot"):
            migrator.migrate_env_content(
                ROOT_PILOT_ENV.replace("BOOKSTACK_HTTP_PORT=8602", "BOOKSTACK_HTTP_PORT=not-a-port"),
                lan_ip="10.14.7.239",
                proxy_port=8603,
                proxy_cidr="192.168.224.0/20",
            )

    def test_refuses_a_malformed_root_pilot_url_without_traceback(self):
        migrator = load_migrator()

        with self.assertRaisesRegex(ValueError, "completed root pilot"):
            migrator.migrate_env_content(
                ROOT_PILOT_ENV.replace("http://10.14.7.239:8602", "http://10.14.7.239:not-a-port"),
                lan_ip="10.14.7.239",
                proxy_port=8603,
                proxy_cidr="192.168.224.0/20",
            )


if __name__ == "__main__":
    unittest.main()
