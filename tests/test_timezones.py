"""Bundled time zone rules, exercised in child processes because TZ is global."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHILD = """
import datetime, sys
from pathlib import Path
from snowscraper_app import timezones as t
root = Path(sys.argv[1])
t.SYSTEM_ZONEINFO, t.LOCALTIME, t.TIMEZONE_FILE = root, root / "localtime", root / "timezone"
print(t.apply_current_rules())
# 2026-12-28 and 2027-07-01, both 20:00 UTC
for ts in (1798488000, 1814472000):
    print(datetime.datetime.fromtimestamp(ts).strftime("%H"))
import zoneinfo
print(datetime.datetime.fromtimestamp(1798488000, zoneinfo.ZoneInfo("America/Edmonton")).strftime("%H"))
"""


class TimezoneTests(unittest.TestCase):
    def _run(self, version, zone, use_link=True):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            if version:
                (root / "tzdata.zi").write_text(f"# version {version}\n")
            if use_link:
                (root / "localtime").symlink_to(f"/usr/share/zoneinfo/{zone}")
            else:
                (root / "timezone").write_text(zone + "\n")
            env = {k: v for k, v in os.environ.items() if k != "TZ"}
            return subprocess.run([sys.executable, "-c", CHILD, temp], cwd=ROOT, env=env,
                                  check=True, capture_output=True, text=True).stdout.split()

    def test_old_system_gets_current_rules(self):
        for zone, hour in (("America/Vancouver", "13"), ("America/Edmonton", "14"),
                           ("America/Winnipeg", "15"), ("Canada/Pacific", "13")):
            for use_link in (True, False):
                with self.subTest(zone=zone, use_link=use_link):
                    self.assertEqual(self._run("2025b", zone, use_link), [zone, hour, hour, "14"])

    def test_unknown_system_version_uses_bundle(self):
        self.assertEqual(self._run(None, "America/Vancouver")[0], "America/Vancouver")

    def test_newer_or_unaffected_system_is_left_alone(self):
        self.assertEqual(self._run("2026f", "America/Vancouver")[0], "None")
        self.assertEqual(self._run("2027a", "America/Vancouver")[0], "None")
        self.assertEqual(self._run("2025b", "America/Denver")[0], "None")
        self.assertEqual(self._run("2025b", "../VERSION")[0], "None")


if __name__ == "__main__":
    unittest.main()
