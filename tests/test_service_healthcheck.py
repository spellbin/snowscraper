"""Run the healthcheck script embedded in setup_service.sh against stub commands."""

import os
import re
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from snowscraper_app import system

SETUP = Path(__file__).resolve().parents[1] / "setup_service.sh"


class HealthcheckTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.target = self.dir / "ram_heartbeat"
        self.link = self.dir / "heartbeat.txt"
        self.link.symlink_to(self.target)
        self.calls = self.dir / "calls"
        self.bin = self.dir / "bin"
        self.bin.mkdir()
        self._stub("systemctl", f'echo "$*" >> "{self.calls}"\n'
                   'if [ "$1" = show ]; then echo 1; fi\n')
        self._stub("sleep", ":\n")

    def _stub(self, name, body):
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + body)
        path.chmod(0o755)

    def _set_ages(self, target, link):
        now = time.time()
        self.target.write_text("x")
        os.utime(self.target, (now - target, now - target))
        os.utime(self.link, (now - link, now - link), follow_symlinks=False)

    def _restarted(self):
        script = re.search(r"cat > \"\$\{tmp\}\" <<'EOF'\n(.*?)\nEOF\n",
                           SETUP.read_text(), re.S).group(1)
        for token, value in {"HEARTBEAT_FILE": self.link, "HEARTBEAT_TIMEOUT": 120,
                             "UPTIME_GRACE": 0, "HEARTBEAT_RECHECK": 15}.items():
            script = script.replace(f"__{token}__", str(value))
        self.assertNotIn("__", script)
        env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}"}
        subprocess.run(["bash", "-c", script], env=env, check=True,
                       capture_output=True, timeout=10)
        return "restart snowscraper.service" in self.calls.read_text()

    def test_fresh_target_behind_old_symlink_is_healthy(self):
        self._set_ages(target=5, link=86400)
        self.assertFalse(self._restarted())

    def test_stale_target_behind_new_symlink_restarts(self):
        self._set_ages(target=600, link=0)
        self.assertTrue(self._restarted())

    def test_clock_step_is_ignored_when_app_writes_again(self):
        self._stub("sleep", f'touch "{self.target}"\n')
        for age in (86400, -86400):
            with self.subTest(age=age):
                self._set_ages(target=age, link=0)
                self.assertFalse(self._restarted())

    def test_heartbeat_stuck_in_the_future_restarts(self):
        self._set_ages(target=-86400, link=0)
        self.assertTrue(self._restarted())

    def test_missing_heartbeat_does_not_restart(self):
        self.assertFalse(self._restarted())

    def test_healthcheck_only_installs_script_and_nothing_else(self):
        installed = self.dir / "installed"
        installed.write_text("old")
        text = SETUP.read_text()
        text = re.sub(r'^HC_SCRIPT=.*$', f'HC_SCRIPT="{installed}"', text, flags=re.M)
        text = text.replace('"${EUID:-$(id -u)}" -ne 0', "1 -eq 0")
        env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}"}

        def run():
            subprocess.run(["bash", "-c", text, "setup", "--healthcheck-only"],
                           env=env, check=True, capture_output=True, timeout=10)

        run()
        script = installed.read_text()
        self.assertIn('HB="/home/pi/snowscraper/heartbeat.txt"', script)
        self.assertNotIn("__", script)
        self.assertTrue(os.access(installed, os.X_OK))
        subprocess.run(["bash", "-n", str(installed)], check=True)
        self.assertFalse(self.calls.exists(), "must not touch systemd")
        inode = installed.stat().st_ino
        run()
        self.assertEqual(installed.stat().st_ino, inode, "unchanged script rewritten")

    def test_startup_refresh_never_raises(self):
        with mock.patch.object(system, "HEALTHCHECK_SCRIPT", str(SETUP)), \
                mock.patch.object(system.os, "geteuid", return_value=0), \
                mock.patch.object(system.subprocess, "run", side_effect=OSError("boom")):
            self.assertFalse(system.refresh_installed_healthcheck())

    def test_unit_uses_a_valid_oom_policy(self):
        policy = re.search(r"^OOMPolicy=(.*)$", SETUP.read_text(), re.M).group(1)
        self.assertIn(policy, ("continue", "stop", "kill"))


if __name__ == "__main__":
    unittest.main()
