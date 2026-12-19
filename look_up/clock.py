"""Offline time sources for CPython (Windows/Pi) and MicroPython (Pico 2).

Supports built-in system/RTC time, fixed/steppable preview clocks, and an
optional external DS3231 I2C RTC module with zero network/NTP usage.
"""

import sys
import time

from shared_ui_lib.core.formatting import unix_epoch_offset

from look_up.astro.time_math import shift_datetime


def _is_micropython():
    return sys.implementation.name == "micropython"


def _bcd_to_int(val):
    return ((val >> 4) * 10) + (val & 0x0F)


class SystemClock:
    """Reads CPython UTC system clock or MicroPython local/UTC internal RTC."""

    def __init__(self, tz_offset_hours=8, rtc_is_local=True, fallback_local=None):
        self.tz_offset_hours = float(tz_offset_hours)
        self._tz_sec = int(round(self.tz_offset_hours * 3600))
        self.rtc_is_local = bool(rtc_is_local)
        self.fallback_local = tuple(fallback_local) if fallback_local is not None else None
        self.using_fallback = False

    def now(self):
        """Return (utc_tuple, local_tuple), each as (year, month, day, hour, minute, second)."""
        if not _is_micropython() and unix_epoch_offset() == 0:
            self.using_fallback = False
            g = time.gmtime()
            utc = (g[0], g[1], g[2], g[3], g[4], g[5])
            local = shift_datetime(utc[0], utc[1], utc[2], utc[3], utc[4], utc[5], self._tz_sec)
            return (utc, local)

        t = time.localtime()
        raw = (t[0], t[1], t[2], t[3], t[4], t[5])
        if raw[0] < 2024 and self.fallback_local is not None:
            self.using_fallback = True
            local = self.fallback_local
            utc = shift_datetime(local[0], local[1], local[2], local[3], local[4], local[5], -self._tz_sec)
            return (utc, local)

        self.using_fallback = False
        if self.rtc_is_local:
            local = raw
            utc = shift_datetime(local[0], local[1], local[2], local[3], local[4], local[5], -self._tz_sec)
        else:
            utc = raw
            local = shift_datetime(utc[0], utc[1], utc[2], utc[3], utc[4], utc[5], self._tz_sec)
        return (utc, local)


class FixedClock:
    """Deterministic clock for tests and interactive Windows preview stepping."""

    def __init__(self, local_tuple, tz_offset_hours=8):
        self.tz_offset_hours = float(tz_offset_hours)
        self._tz_sec = int(round(self.tz_offset_hours * 3600))
        self._local = tuple(local_tuple)

    def set_local(self, local_tuple):
        """Set the clock to a specific local (Y, M, D, h, m, s) tuple."""
        self._local = tuple(local_tuple)

    def advance_seconds(self, delta_seconds):
        """Shift the clock forward or backward by delta_seconds."""
        l = self._local
        self._local = shift_datetime(l[0], l[1], l[2], l[3], l[4], l[5], delta_seconds)

    def now(self):
        """Return (utc_tuple, local_tuple)."""
        l = self._local
        utc = shift_datetime(l[0], l[1], l[2], l[3], l[4], l[5], -self._tz_sec)
        return (utc, l)


class DS3231Clock:
    """Lightweight offline reader for an external DS3231 I2C RTC module."""

    def __init__(self, i2c, tz_offset_hours=8, rtc_is_local=False, addr=0x68):
        self._i2c = i2c
        self._addr = int(addr)
        self.tz_offset_hours = float(tz_offset_hours)
        self._tz_sec = int(round(self.tz_offset_hours * 3600))
        self.rtc_is_local = bool(rtc_is_local)
        self.using_fallback = False

    def now(self):
        """Read registers 0x00..0x06 from DS3231 and return (utc_tuple, local_tuple)."""
        data = self._i2c.readfrom_mem(self._addr, 0x00, 7)
        second = _bcd_to_int(data[0] & 0x7F)
        minute = _bcd_to_int(data[1] & 0x7F)
        if data[2] & 0x40:
            # 12-hour mode
            hour = _bcd_to_int(data[2] & 0x1F)
            if data[2] & 0x20:
                if hour != 12:
                    hour += 12
            elif hour == 12:
                hour = 0
        else:
            hour = _bcd_to_int(data[2] & 0x3F)
        day = _bcd_to_int(data[4] & 0x3F)
        month = _bcd_to_int(data[5] & 0x1F)
        year = 2000 + _bcd_to_int(data[6])

        raw = (year, month, day, hour, minute, second)
        if self.rtc_is_local:
            local = raw
            utc = shift_datetime(local[0], local[1], local[2], local[3], local[4], local[5], -self._tz_sec)
        else:
            utc = raw
            local = shift_datetime(utc[0], utc[1], utc[2], utc[3], utc[4], utc[5], self._tz_sec)
        return (utc, local)


def make_clock_from_config(cfg):
    """Instantiate the configured offline clock, falling back safely to SystemClock."""
    source = str(getattr(cfg, "RTC_SOURCE", "internal")).strip().lower()
    tz_offset = getattr(cfg, "TZ_OFFSET_HOURS", 8)
    rtc_is_local = getattr(cfg, "RTC_IS_LOCAL", True)
    fallback = getattr(cfg, "FALLBACK_LOCAL_DATETIME", None)

    if source == "ds3231":
        try:
            from machine import I2C, Pin

            i2c = I2C(
                getattr(cfg, "DS3231_I2C_ID", 0),
                scl=Pin(getattr(cfg, "DS3231_SCL", 1)),
                sda=Pin(getattr(cfg, "DS3231_SDA", 0)),
            )
            return DS3231Clock(
                i2c,
                tz_offset_hours=tz_offset,
                rtc_is_local=rtc_is_local,
                addr=getattr(cfg, "DS3231_ADDR", 0x68),
            )
        except Exception:
            pass

    return SystemClock(
        tz_offset_hours=tz_offset,
        rtc_is_local=rtc_is_local,
        fallback_local=fallback,
    )
