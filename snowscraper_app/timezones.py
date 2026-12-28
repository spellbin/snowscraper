"""Current Canadian time zone rules for appliances with outdated system data.

BC, Alberta, Manitoba and the NWT stopped changing their clocks in 2026. Raspberry
Pi OS Bullseye either has no package with the new rules or has not installed it,
so local time -- and therefore the alarm -- runs an hour slow each winter.

``tzdata/`` holds compiled IANA files (public domain) for the affected zones.
They are used by this process only, and only while the system's data is older;
no system file is changed.
"""

import os
import re
import time
from pathlib import Path
from typing import Optional

BUNDLE = Path(__file__).resolve().parent / "tzdata"
SYSTEM_ZONEINFO = Path("/usr/share/zoneinfo")
LOCALTIME = Path("/etc/localtime")
TIMEZONE_FILE = Path("/etc/timezone")


def _system_version() -> str:
    """Return e.g. "2025b", or "" (older than anything) when unknown."""
    try:
        with open(SYSTEM_ZONEINFO / "tzdata.zi", encoding="ascii", errors="replace") as f:
            match = re.match(r"# version (\d{4}[a-z]+)", f.readline())
        return match.group(1) if match else ""
    except OSError:
        return ""


def _system_zone() -> Optional[str]:
    try:
        target = os.readlink(LOCALTIME)
        if "zoneinfo/" in target:
            return target.split("zoneinfo/", 1)[1]
    except OSError:
        pass
    try:
        return TIMEZONE_FILE.read_text().strip() or None
    except OSError:
        return None


def apply_current_rules() -> Optional[str]:
    """Use the bundled rules where newer; return the local zone if overridden."""
    try:
        if _system_version() >= (BUNDLE / "VERSION").read_text().strip():
            return None
        try:
            import zoneinfo
            zoneinfo.reset_tzpath([str(BUNDLE), *zoneinfo.TZPATH])
        except ImportError:
            pass
        zone = _system_zone()
        if "TZ" in os.environ or not zone or ".." in zone or not (BUNDLE / zone).is_file():
            return None
        os.environ["TZ"] = f":{BUNDLE / zone}"
        time.tzset()
        return zone
    except Exception as e:
        print(f"[Timezone] Keeping system rules: {e}")
        return None
