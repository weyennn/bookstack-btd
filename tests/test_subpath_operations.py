"""Operational safety contracts for the BookStack subpath overlay."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SubpathOperationTests(unittest.TestCase):
    def test_backup_selects_subpath_compose_file_after_conversion(self):
        backup = (ROOT / "scripts" / "backup.sh").read_text(encoding="utf-8")

        self.assertIn("pilot-subpath) compose+=(-f compose.subpath.yaml)", backup)
        self.assertIn('"${compose[@]}" exec -T mariadb', backup)
        self.assertIn("bookstack-btd-config:/source:ro", backup)
        self.assertIn("install -m 600 .env \"$destination/deployment.env\"", backup)
        self.assertIn("test -s bookstack.sql", backup)
        self.assertIn("tar -tzf bookstack-config.tar.gz >/dev/null", backup)
        self.assertIn("sha256sum -c SHA256SUMS", backup)


if __name__ == "__main__":
    unittest.main()
