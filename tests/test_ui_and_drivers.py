"""Tests for responsive UI rendering across display profiles and driver wiring."""

import unittest

from shared_pi_core.boards.bus import MockSpiBus
from shared_pi_core.displays.factory import create_display
from shared_pi_core.displays.profiles import list_display_profiles, register_display_profile
from shared_pi_core.runtime.clock import FixedClock

from look_up.app import AstroApp
from look_up.astro.sky import build_sky_report
from look_up.ui.dashboard import render_sky_dashboard

HK_LAT = 22.3193
HK_LON = 114.1694
HK_TZ = 8


class TestUIAndDrivers(unittest.TestCase):
    def _make_reports(self):
        night = build_sky_report(
            (2026, 12, 19, 14, 45, 0),
            (2026, 12, 19, 22, 45, 0),
            HK_LAT, HK_LON, HK_TZ,
        )
        day = build_sky_report(
            (2026, 12, 19, 6, 0, 0),
            (2026, 12, 19, 14, 0, 0),
            HK_LAT, HK_LON, HK_TZ,
        )
        return (night, day)

    def test_render_all_builtin_profiles_night_and_day(self):
        night, day = self._make_reports()
        for key, prof in list_display_profiles():
            for label, report in (("night", night), ("day", day)):
                display = create_display("mock_epd", profile=key)
                render_sky_dashboard(display, report)
                buf = display.buffer
                # Ensure frame is neither all-white (0xFF) nor all-black (0x00)
                self.assertIn(0x00, buf, "No black ink pixels rendered on %s (%s)" % (key, label))
                has_white = any(b != 0x00 for b in buf)
                self.assertTrue(has_white, "Frame completely black on %s (%s)" % (key, label))
                self.assertEqual(display.width, prof["width"])
                self.assertEqual(display.height, prof["height"])

    def test_astro_app_with_mock_epd_full_and_partial_refresh(self):
        bus = MockSpiBus()
        display = create_display("mock_epd", profile="4in2", bus=bus, full_refresh_every=2)
        clock = FixedClock((2026, 12, 19, 22, 45, 0), tz_offset_hours=HK_TZ)
        app = AstroApp(display, clock, HK_LAT, HK_LON, HK_TZ)

        # First update must be a full refresh (writes both 0x24 and 0x26)
        app.update(force=True, partial=True)
        self.assertIn(0x24, bus.commands)
        self.assertIn(0x26, bus.commands)
        self.assertEqual(display.partial_count, 0)

        # Advance time 5 min -> partial refresh
        bus.commands.clear()
        clock.advance_seconds(300)
        app.update(force=False, partial=True)
        self.assertIn(0x24, bus.commands)
        self.assertNotIn(0x26, bus.commands)
        self.assertEqual(display.partial_count, 1)

        # Same minute with force=False should skip redraw
        bus.commands.clear()
        app.update(force=False, partial=True)
        self.assertEqual(bus.commands, [])

    def test_custom_display_profile_registration(self):
        register_display_profile(
            "test_custom_320x240",
            {
                "name": "Custom Test 320x240",
                "width": 320,
                "height": 240,
                "native_w": 320,
                "native_h": 240,
                "hw_rotation": 0,
                "controller": "ssd1680",
                "addr16_x": False,
                "y_dec": False,
                "driver_out": (0xEF, 0x00, 0x00),
                "soft_start": None,
                "border": 0x01,
                "update_seq": 0xF7,
                "partial_seq": 0xFF,
            },
        )
        display = create_display("mock_epd", profile="test_custom_320x240")
        night, _ = self._make_reports()
        render_sky_dashboard(display, night)
        self.assertEqual(display.width, 320)
        self.assertEqual(display.height, 240)
        self.assertIn(0x00, display.buffer)


if __name__ == "__main__":
    unittest.main()
