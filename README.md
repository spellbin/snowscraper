Snow Scraper

Snow Scraper is a Raspberry Pi based project that fetches normalized snowfall
reports from the Powder Oracle Snow API, displays the data on a touchscreen LCD,
and triggers visual and audio alerts when a powder day arrives.

It is built for the Raspberry Pi Zero 2 W (Python 3.9) and integrates a
WS2812 RGB LED ring, passive buzzer, and ILI9341 touchscreen display.

-----------------------------------------------------------------------

Features

- Real-time snow data
  Calls the Snow API for current, 30-day history, and canonical resort metadata.

- Local BeautifulSoup scraper modules
  Users can create, test, enable, and disable lightweight HTML scrapers directly
  on the Pi. Modules can override an existing resort or add a local-only resort;
  they run in a timed child process and never require Playwright or Chromium.

- Avalanche forecast views
  Pulls avalanche.ca point forecasts using resort lat/lon, with a
  text-first view and a colored risk mask overlay.

- Touchscreen GUI
  320x240 ILI9341 LCD with resistive touch controls for reports, settings,
  WiFi config, and updates.

- Brightness profiles
  One-tap dimming that applies to the LCD (overlay) and LED brightness,
  persisted in conf/brightness.conf.

- Powder day alerts
  Passive buzzer melody and LED ring effects when snowfall thresholds hit.

- Snow LEDs
  7-pixel WS2812 ring shows snowfall with gradients, breathing on change,
  sparkles for heavy snow, and startup rainbow.

- Alarm modes
  Time-based alarm plus incremental "always-on" alarms (example: every +5 cm).

- On-device touch calibration
  Built-in 4-point calibration if no calibration file is present.

- WiFi setup screen
  Edits /etc/wpa_supplicant/wpa_supplicant.conf and triggers reconfigure.

- Robust logging
  Logs to logs/snowgui.log with rotation and console fallback.

- SD wear reduction
  Tries to enforce volatile journald storage (RAM only) on systemd systems.

-----------------------------------------------------------------------

Hardware Requirements

- Raspberry Pi Zero 2 W (tested)
- ILI9341 SPI LCD (320x240) with XPT2046 touch controller
- WS2812 RGB LED ring (7 pixels)
- Passive buzzer (wired to GPIO18)
- WiFi connection for fetching resort data

-----------------------------------------------------------------------

Software Requirements

- Raspberry Pi OS (32-bit Lite recommended)
- Python 3.9
- Required libraries:

  sudo apt update
  sudo apt install python3-pip git python3-psutil
  sudo apt install libjpeg62-turbo-dev zlib1g-dev libopenjp2-7 libtiff5 libfreetype6-dev
  sudo pip3 install python-daemon requests beautifulsoup4 luma.lcd RPi.GPIO packaging pillow spidev rpi_ws281x

-----------------------------------------------------------------------

Installation

Clone the repository:

  git clone https://github.com/spellbin/snowscraper.git
  cd snowscraper

(Optional) run the standalone touch calibrator:

  sudo python3 calibrate_touchscreen.py

-----------------------------------------------------------------------

Usage

Start the main GUI:

  python3 snowgui.py

Run with watchdog daemon (recommended):

  sudo chmod +x setup_service.sh
  sudo ./setup_service.sh

Create and manage a local scraper module:

  python3 scraperctl.py create
  python3 scraperctl.py list
  python3 scraperctl.py test MODULE_ID --sample
  python3 scraperctl.py test MODULE_ID
  python3 scraperctl.py enable MODULE_ID
  python3 scraperctl.py disable MODULE_ID

Generated modules start disabled. The complete beginner tutorial, field
contract, selector examples, troubleshooting guide, update behavior, and
sharing checklist are in `docs/LOCAL_SCRAPERS.md`.

-----------------------------------------------------------------------

Configuration Files

- conf/resort_slug.conf
  Stores the selected resort slug. It is authoritative in current releases.

- conf/skihill.conf
  Retains the numeric selection used through v2.7.0. Current releases migrate
  it only once its catalog position can be resolved, then keep it synchronized
  solely so a software rollback does not silently select another resort.

- conf/alarm.conf
  Stores alarm settings and thresholds.

- conf/brightness.conf
  Stores the brightness profile index (applies to LCD + LEDs).

- conf/touch_calibration.local.json
  Written by the calibration workflow. Gitignored, so a release update never
  reverts a calibrated appliance. Read in preference to the seed below.

- conf/touch_calibration.json
  Committed starting values used only until this device has calibrated. Tracked,
  and therefore restored by every update -- never write device-specific settings
  here.

- conf/local_scrapers/
  User-created BeautifulSoup modules, fixtures, and enable markers. Gitignored
  so application updates preserve them; users should make their own backups.

- conf/resorts_meta.yaml
  Offline fallback metadata used only when the Snow API cannot be reached.

Environment variables:

- SNOW_API_BASE_URL
  Snow API root. Defaults to https://plow.snowscraper.ca/api/snow.

- SNOW_API_TIMEOUT_SECONDS
  Positive request timeout in seconds. Defaults to 10.

- AVY_PRODUCTS_TTL_SECONDS
  How long a US avalanche centre's forecast-product list stays cached. Defaults
  to 900 (15 minutes). NWAC and CAIC mint a new product id each forecast cycle,
  so this list is what tells the appliance which forecast is current -- it is
  not static reference data and must not be cached for the life of the process.

Remote health monitoring is anonymous, optional, and one-way. On first launch,
the Pi generates a random installation ID in gitignored `conf/health.json` and
reports application version, selected resort, process uptime, last successful
Snow API fetch, and current fetch error. It does not report a hostname, account,
claim, token, or backend configuration identity. Git updates preserve the local
ID and preference.

Reporting defaults on for existing installations that receive the update. A
customer can stop or resume it at any time on the touchscreen under
Configuration -> Privacy -> Anonymous Health. This does not affect any other
appliance function.

Optional overrides:

- SNOWSCRAPER_HEARTBEAT_URL
  Ingest endpoint. Defaults to
  https://plow.snowscraper.ca/api/v1/snowscraper/heartbeat.

- SNOWSCRAPER_HEARTBEAT_INTERVAL_SECONDS
  Reporting cadence. Defaults to 600 seconds (10 minutes); the backend marks a
  reporter stale after 1800 seconds by default. This is a liveness signal, not a
  metrics feed, so a slower cadence costs no fidelity. Each wait carries +/-10%
  jitter, and a failing backend is retried with exponential backoff up to an
  hour, so an outage neither floods the logs nor produces a thundering herd on
  recovery. If you do NOT set this, the backend's `next_heartbeat_seconds` is
  adopted (clamped to 60s..6h), which is how an already-deployed installation
  gets retuned without a release; setting it explicitly pins your value.

- SNOWSCRAPER_HEARTBEAT_TIMEOUT_SECONDS
  Request timeout. Defaults to 10 seconds.

- SNOWSCRAPER_HEALTH_REPORTING
  Initial default used only when `conf/health.json` does not exist. Set to 0,
  false, no, off, or disabled to create a new installation opted out.

- logs/snow_log.local.json
  Rolling daily snowfall logs per resort. Gitignored, so an update never discards
  a recorded season. A history written by an older build at the legacy
  `logs/snow_log.json` path is read once and carried forward on the next log
  write, then that legacy file is ignored.

- logs/snowgui.log
  Rotating application log. Gitignored.

- heartbeat.txt
  Updated by snowgui.py; symlinked to /run/heartbeat.txt for watchdogs.

-----------------------------------------------------------------------

LED Demo Mode

Run the LEDs without fetching live snow data:

  python3 snowgui.py --led-demo
  python3 snowgui.py --led-demo "0,2,5,10,15,20,0"

You can also set SNOWGUI_LED_DEMO=1 in the environment.

-----------------------------------------------------------------------

Project Structure

  .
  |-- snowgui.py               # Stable entry point, display, screens, main loop
  |-- scraperctl.py            # Guided local scraper create/test/toggle tool
  |-- docs/LOCAL_SCRAPERS.md   # Complete beginner module-authoring guide
  |-- templates/local_scraper/ # Working BeautifulSoup starter module
  |-- snowscraper_app/         # Cohesive application subsystems
  |   |-- alarms.py            # Alarm state and GPIO buzzer playback
  |   |-- avalanche.py         # AvCan/NWAC/CAIC forecast normalization
  |   |-- brightness.py        # Shared LCD and LED brightness profiles
  |   |-- health.py            # One-way remote health heartbeat reporter
  |   |-- leds.py              # WS2812 colors, breathing, sparkle, demo mode
  |   |-- local_scrapers.py    # Module discovery, validation, isolated execution
  |   |-- local_scraper_runner.py # Child-process HTTP + BeautifulSoup runner
  |   |-- resorts.py           # Snow API client, resort filters, local log
  |   |-- storage.py           # Atomic text and JSON persistence
  |   `-- system.py            # Journald, heartbeat, GitHub, systemd updates
  |-- setup_service.sh         # Create a systemd service for autoboot
  |-- calibrate_touchscreen.py # Standalone calibration tool
  |-- tests/                   # Hardware-free characterization tests
  |-- conf/                    # Config + calibration data
  |-- logs/                    # Log output
  |-- images/                  # UI image assets (mainmenu.png, splashlogo.png, etc.)

Where to make changes:

- Change screen layout, touch targets, transitions, or the main fetch loop in
  snowgui.py.
- Change an upstream avalanche provider or normalized forecast fields in
  snowscraper_app/avalanche.py.
- Change Snow API access, resort grouping, selection persistence, or local
  observation logging in snowscraper_app/resorts.py.
- Change the user module contract, validation, or runner integration in
  snowscraper_app/local_scrapers.py and local_scraper_runner.py. User-authored
  modules belong under conf/local_scrapers/ and are never committed.
- Change the remote backend health payload, cadence, or fail-soft reporting
  behavior in snowscraper_app/health.py.
- Change ring colors or animation timing in snowscraper_app/leds.py.
- Change timed/incremental alarm rules or the melody in
  snowscraper_app/alarms.py.
- Change privileged appliance behavior such as heartbeat or self-update in
  snowscraper_app/system.py.

Run the hardware-free checks after editing:

  python3 -m unittest discover -s tests -v
  python3 -m py_compile snowgui.py snowscraper_app/*.py

-----------------------------------------------------------------------

Updating

The Update screen checks GitHub releases. On systemd systems, updates run
in a transient systemd unit to safely stop/start the GUI service.

Updates are never automatic: the appliance offers one only when a published
GitHub release is newer than its VERSION file, and someone taps UPDATE.

An update installs with `git checkout -f tags/<version>`, which restores every
TRACKED file to its committed content. Gitignored files are left alone, so the
selected resort, alarms, brightness, anonymous-health ID and opt-out, local
scraper modules, recorded snow history, and touch calibration all survive.
Anything the appliance records or discovers about ITSELF must therefore be
gitignored -- see conf/touch_calibration.local.json and logs/snow_log.local.json
above for the pattern, and the `resolve_seeded_path` helper in
snowscraper_app/storage.py. `tests/test_app_modules.py` fails if any such file
becomes tracked again.

At startup the app also refreshes /usr/local/bin/snowgui-healthcheck from
setup_service.sh, so healthcheck fixes reach devices through a normal update.
Changes to the systemd units still need setup_service.sh to be rerun.

To manually update:

  git fetch --all --tags
  git checkout tags/<version>

Releasing (maintainers): bump VERSION to the new tag in the release commit,
then publish an actual GitHub *release*. A bare tag is not enough -- the
appliance reads /releases/latest, which ignores tags, drafts, and prereleases.
There is no downgrade path: the appliance only updates when the release is
strictly newer, so a rollback ships as a higher version containing the old code.
