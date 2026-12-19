"""Unit tests for the offline astronomical calculation engine."""

import struct
import unittest

from look_up.astro.moon import moon_phase_info
from look_up.astro.planets import compute_all_planets, compute_heliocentric
from look_up.astro.sky import build_sky_report
from look_up.astro.sun import sun_events_for_local_date, sun_horizontal
from look_up.astro.time_math import (
    days_since_j2000_split,
    gmst_deg,
    jdn_to_ymd,
    lst_deg,
    shift_datetime,
    ymd_to_jdn,
)

HK_LAT = 22.3193
HK_LON = 114.1694
HK_TZ = 8


def _f32(x):
    return struct.unpack("f", struct.pack("f", float(x)))[0]


def _hm_to_minutes(hm):
    return hm[0] * 60 + hm[1]


class TestTimeMath(unittest.TestCase):
    def test_jdn_roundtrip_and_j2000_epoch(self):
        dates = [
            (2000, 1, 1),
            (2024, 2, 29),
            (2026, 6, 21),
            (2026, 12, 19),
            (1999, 12, 31),
        ]
        for ymd in dates:
            jdn = ymd_to_jdn(*ymd)
            self.assertEqual(jdn_to_ymd(jdn), ymd)

        d_int, day_frac = days_since_j2000_split(2000, 1, 1, 12, 0, 0)
        self.assertEqual(d_int, 0)
        self.assertAlmostEqual(day_frac, 0.0, places=9)

    def test_shift_datetime_crosses_month_and_year(self):
        self.assertEqual(shift_datetime(2026, 12, 31, 20, 30, 0, 8 * 3600), (2027, 1, 1, 4, 30, 0))
        self.assertEqual(shift_datetime(2026, 1, 1, 2, 0, 0, -8 * 3600), (2025, 12, 31, 18, 0, 0))

    def test_gmst_at_j2000_and_float32_safety(self):
        # J2000.0 GMST = 280.46061837 deg
        g0 = gmst_deg(0, 0.0)
        self.assertAlmostEqual(g0, 280.46061837, places=5)

        # Simulate float32 intermediate rounding on a 2026 date (~9850 days after J2000)
        d_int, day_frac = days_since_j2000_split(2026, 12, 19, 14, 45, 0)
        exact = gmst_deg(d_int, day_frac)

        di = int(d_int)
        df = _f32(day_frac)
        t = _f32(_f32(float(di) + df) / _f32(36525.0))
        theta_f32 = _f32(
            _f32(_f32(280.46061837) + _f32(_f32(0.98564736629) * _f32(di)))
            + _f32(_f32(360.98564736629) * df)
            + _f32(_f32(0.000387933) * _f32(t * t))
        ) % 360.0
        diff = abs(((theta_f32 - exact) + 180.0) % 360.0 - 180.0)
        self.assertLess(diff, 0.02, "GMST float32 drift too large: %.4f deg" % diff)

        hk_lst = lst_deg(d_int, day_frac, HK_LON)
        self.assertAlmostEqual(hk_lst, (exact + HK_LON) % 360.0, places=6)


class TestSunAndMoon(unittest.TestCase):
    def test_hk_winter_and_summer_solstice_sunrise_sunset(self):
        # 2026-12-19 Hong Kong: sunrise ~06:58 HKT, sunset ~17:43 HKT
        w = sun_events_for_local_date(2026, 12, 19, HK_LAT, HK_LON, HK_TZ)
        self.assertIsNotNone(w["sunrise"])
        self.assertIsNotNone(w["sunset"])
        self.assertLessEqual(abs(_hm_to_minutes(w["sunrise"]) - _hm_to_minutes((6, 58))), 4)
        self.assertLessEqual(abs(_hm_to_minutes(w["sunset"]) - _hm_to_minutes((17, 43))), 4)

        # 2026-06-21 Hong Kong: sunrise ~05:39 HKT, sunset ~19:10 HKT
        s = sun_events_for_local_date(2026, 6, 21, HK_LAT, HK_LON, HK_TZ)
        self.assertIsNotNone(s["sunrise"])
        self.assertIsNotNone(s["sunset"])
        self.assertLessEqual(abs(_hm_to_minutes(s["sunrise"]) - _hm_to_minutes((5, 39))), 4)
        self.assertLessEqual(abs(_hm_to_minutes(s["sunset"]) - _hm_to_minutes((19, 10))), 4)

    def test_moon_phases_december_2026(self):
        # New Moon: 2026-12-09 ~00:52 UTC
        di, df = days_since_j2000_split(2026, 12, 9, 1, 0, 0)
        new_m = moon_phase_info(di, df, HK_LAT, HK_LON)
        self.assertLess(new_m["illumination_pct"], 3)
        self.assertEqual(new_m["phase_name"], "New Moon")

        # First Quarter: 2026-12-17 ~05:43 UTC
        di, df = days_since_j2000_split(2026, 12, 17, 5, 45, 0)
        fq = moon_phase_info(di, df, HK_LAT, HK_LON)
        self.assertTrue(fq["waxing"])
        self.assertGreaterEqual(fq["illumination_pct"], 45)
        self.assertLessEqual(fq["illumination_pct"], 55)

        # Target time: 2026-12-19 22:45 HKT = 14:45 UTC (Waxing Gibbous, ~74% lit)
        di, df = days_since_j2000_split(2026, 12, 19, 14, 45, 0)
        tonight = moon_phase_info(di, df, HK_LAT, HK_LON)
        self.assertTrue(tonight["waxing"])
        self.assertEqual(tonight["phase_name"], "Waxing Gibbous")
        self.assertGreaterEqual(tonight["illumination_pct"], 70)
        self.assertLessEqual(tonight["illumination_pct"], 82)

        # Full Moon: 2026-12-24 ~01:28 UTC
        di, df = days_since_j2000_split(2026, 12, 24, 1, 30, 0)
        full_m = moon_phase_info(di, df, HK_LAT, HK_LON)
        self.assertGreaterEqual(full_m["illumination_pct"], 97)
        self.assertEqual(full_m["phase_name"], "Full Moon")


class TestPlanetsAndSky(unittest.TestCase):
    def test_heliocentric_orbital_distances(self):
        di, df = days_since_j2000_split(2026, 12, 19, 14, 45, 0)
        ranges = {
            "mercury": (0.30, 0.47),
            "venus": (0.71, 0.73),
            "earth": (0.98, 1.02),
            "mars": (1.38, 1.67),
            "jupiter": (4.95, 5.46),
            "saturn": (9.00, 10.10),
            "uranus": (18.2, 20.2),
            "neptune": (29.7, 30.4),
        }
        for key, (lo, hi) in ranges.items():
            pos = compute_heliocentric(key, di, df)
            self.assertGreaterEqual(pos["helio_dist_au"], lo, key)
            self.assertLessEqual(pos["helio_dist_au"], hi, key)

    def test_j2000_earth_heliocentric_longitude(self):
        # On 2000-01-01 12:00 UT, Earth is near heliocentric longitude ~100.4 deg
        earth = compute_heliocentric("earth", 0, 0.0)
        self.assertAlmostEqual(earth["helio_lon_deg"], 100.4, delta=1.5)

    def test_sky_report_night_and_day(self):
        # Night: 2026-12-19 22:45 HKT (14:45 UTC)
        night = build_sky_report(
            (2026, 12, 19, 14, 45, 0),
            (2026, 12, 19, 22, 45, 0),
            HK_LAT, HK_LON, HK_TZ,
        )
        self.assertTrue(night["sun"]["is_night"])
        self.assertEqual(len(night["planets"]), 8)
        self.assertEqual(len(night["sky_planets"]), 7)
        # Ensure sky report includes at least one visible planet tonight in Dec 2026
        self.assertTrue(any(p["visible_tonight"] for p in night["sky_planets"]))

        # Day: 2026-12-19 14:00 HKT (06:00 UTC)
        day = build_sky_report(
            (2026, 12, 19, 6, 0, 0),
            (2026, 12, 19, 14, 0, 0),
            HK_LAT, HK_LON, HK_TZ,
        )
        self.assertFalse(day["sun"]["is_night"])
        self.assertEqual(day["sun"]["twilight"], "DAY")
        self.assertFalse(any(p["visible_now"] for p in day["sky_planets"]))
        self.assertTrue(any(p["visible_tonight"] for p in day["sky_planets"]))

    def test_sun_horizontal_hk_noon(self):
        # 2026-12-19 12:20 HKT ~ 04:20 UTC (near solar noon, sun due south ~44 deg alt)
        di, df = days_since_j2000_split(2026, 12, 19, 4, 20, 0)
        s = sun_horizontal(di, df, HK_LAT, HK_LON)
        self.assertGreater(s["alt_deg"], 40.0)
        self.assertLess(s["alt_deg"], 48.0)
        self.assertIn(s["compass"], ("S", "SSW", "SSE", "SW", "SE"))

    def test_compute_all_planets_fields(self):
        di, df = days_since_j2000_split(2026, 12, 19, 14, 45, 0)
        plist = compute_all_planets(di, df, HK_LAT, HK_LON)
        self.assertEqual(len(plist), 8)
        saturn = [p for p in plist if p["key"] == "saturn"][0]
        self.assertTrue(saturn["has_rings"])
        self.assertTrue(saturn["naked_eye"])
        self.assertIsNotNone(saturn["magnitude"])


if __name__ == "__main__":
    unittest.main()
