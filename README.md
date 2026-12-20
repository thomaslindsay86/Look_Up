# Look_Up — Offline Hong Kong Astronomical Display

A self-contained Python / MicroPython astronomical dashboard for **Hong Kong** (`22.3193° N, 114.1694° E`, `HKT / UTC+8`) designed for a **Raspberry Pi Pico 2** with a **Waveshare 4.2" B&W e-Paper** display (`400×300`, easily switched to other profiles or drivers), with a live **Windows desktop preview**.

All calculations run locally with zero internet access, zero API calls, and zero external math libraries. Clocks, display drivers, framebuffers, layout helpers, bitmap fonts, widgets, palettes, and the refresh loop are reused from [`shared_pi_core`](https://github.com/thomaslindsay86/shared_pi_core) (using **only** its offline modules — `net/` is never imported or deployed).

## Features
- **Moon Phase (Northern Hemisphere / Hong Kong orientation):** Accurate terminator disc, phase name, illumination %, lunar age, altitude/compass direction, and days to Full/New Moon.
- **Visible Planets in Hong Kong:**
  - At night: lists planets currently above the horizon (altitude, compass direction, visual magnitude) plus planets rising later tonight.
  - By day: lists tonight's dark-window visibility (`HH:MM-HH:MM`, peak compass direction).
  - Outer ice giants (`Uranus`, `Neptune`) are tagged with `*` (binoculars/telescope).
- **Heliocentric Solar System Chart:** Top-down North Ecliptic Pole (CCW) chart showing all 8 planets at exact heliocentric longitudes, with distinct Earth and Saturn markers and collision-avoiding labels.
- **Sunrise / Sunset & Twilight:** Local HK sunrise, sunset, civil twilight, and astronomical twilight.
- **32-bit Float Safe:** All time/sidereal/lunar calculations avoid full Julian Dates so MicroPython on RP2350 retains crisp precision.
- **Responsive Multi-Display UI:** Adapts automatically across all `shared_pi_core` profiles (`4in2`, `4in26`, `3in7`, `3in7-land`, `2in9`, `2in9-land`) or custom dimensions.

## Windows Preview
Make sure `shared_pi_core` is installed editable:
```powershell
py -m pip install -e C:\Users\txl50\OneDrive\code\shared_pi_core
```

Run the live interactive preview (defaults to Waveshare `4in2` 400×300 at 2× zoom):
```powershell
py preview.py
```

### Preview Options
```powershell
py preview.py --profile 4in2 --datetime "2026-12-19 22:45" --text
py preview.py --profile 3in7 --datetime "2026-12-19 22:45"
py preview.py --profile 4in26 --datetime "2026-12-19 14:00" --save out.png --headless
py preview.py --profile 2in9-land
```

### Interactive Hotkeys (Tk Window)
- `Left` / `Right`: Step `-1 day` / `+1 day`
- `Down` / `Up`: Step `-1 hour` / `+1 hour`
- `N`: Jump back to current HKT time
- `R`: Refresh
- `S`: Save current frame as PGM
- `Q`: Quit

## Raspberry Pi Pico 2 Deployment
### Default Wiring (Waveshare Pico-ePaper HAT)
Editable in [`config.py`](config.py):

| Signal | Pico 2 GPIO |
|---|---|
| SCK | GP10 (`SPI1`) |
| MOSI | GP11 (`SPI1`) |
| CS | GP9 |
| DC | GP8 |
| RST | GP12 |
| BUSY | GP13 |

### Deploy via `mpremote`
```powershell
.\deploy_pico.ps1 -SyncRtc
```
Or specify a serial port:
```powershell
.\deploy_pico.ps1 -Port COM5 -SyncRtc
```
*(Copies only the offline subset of `shared_pi_core` into `:/lib/shared_pi_core/` — skips `net/`, desktop previews, and Linux drivers.)*

### Offline Timekeeping Options
1. **Built-in Pico 2 RTC** (default): Run `mpremote rtc --set` when deploying (or pass `-SyncRtc`). While powered, the Pico keeps local time offline. If uninitialized (`year < 2024`), `FALLBACK_LOCAL_DATETIME` in `config.py` is used.
2. **Optional DS3231 I2C RTC Module**: Set `RTC_SOURCE = "ds3231"` in `config.py` and wire `SCL`/`SDA` (`GP1`/`GP0` by default). Set `RTC_IS_LOCAL = False` if your DS3231 stores UTC.

## Adding New Displays
- **Another SSD16xx e-Paper size:** Change `DISPLAY_PROFILE` in `config.py`, or register a custom profile via `shared_pi_core.displays.profiles.register_display_profile(name, profile_dict)`.
- **A new display controller/driver (tri-color e-Paper, LCD, OLED):** Register a factory via `shared_pi_core.displays.factory.register_display_factory(name, fn)` returning any `shared_pi_core.displays.base.DisplayAdapter`.

## Tests
```powershell
py -m unittest discover -s tests -t . -v
```
