"""Application controller coordinating clock, sky report, and display refresh."""

from shared_ui_lib.core.scheduler import DirtyTracker, IntervalTimer, sleep_ms

from look_up.astro.sky import build_sky_report
from look_up.ui.dashboard import render_sky_dashboard


class AstroApp:
    """Periodic offline astronomical dashboard controller."""

    def __init__(
        self,
        display,
        clock,
        lat_deg,
        lon_deg,
        tz_offset_hours=8,
        location_name="HONG KONG",
        tz_label="HKT",
        refresh_interval_ms=300000,
    ):
        self.display = display
        self.clock = clock
        self.lat_deg = float(lat_deg)
        self.lon_deg = float(lon_deg)
        self.tz_offset_hours = float(tz_offset_hours)
        self.location_name = str(location_name)
        self.tz_label = str(tz_label)
        self.refresh_interval_ms = int(refresh_interval_ms)
        self._timer = IntervalTimer(self.refresh_interval_ms, run_immediately=True)
        self._dirty = DirtyTracker()
        self.last_report = None

    def compute_report(self):
        """Fetch current offline time and build a fresh Hong Kong sky report."""
        utc_t, local_t = self.clock.now()
        return build_sky_report(
            utc_t,
            local_t,
            self.lat_deg,
            self.lon_deg,
            self.tz_offset_hours,
            location_name=self.location_name,
            tz_label=self.tz_label,
        )

    def update(self, force=False, partial=False):
        """Recompute and redraw if the minute changed (or force=True)."""
        report = self.compute_report()
        lt = report["local_tuple"]
        minute_key = (lt[0], lt[1], lt[2], lt[3], lt[4])
        changed = self._dirty.changed("local_minute", minute_key)
        if not force and not changed and self.last_report is not None:
            return self.last_report

        render_sky_dashboard(self.display, report)
        self.display.show(partial=partial)
        self._dirty.clear()
        self._timer.mark()
        self.last_report = report
        return report

    def run_forever(self):
        """Continuously update the display on the configured refresh schedule."""
        try:
            first = True
            while True:
                if self._timer.is_due():
                    # Full refresh on first draw, partial afterward (SSD16xxAdapter auto-promotes)
                    self.update(force=first, partial=(not first and self.display.is_epaper))
                    first = False
                wait_ms = self._timer.remaining_ms()
                if wait_ms <= 0:
                    wait_ms = 1000
                elif wait_ms > 5000:
                    wait_ms = 5000
                sleep_ms(wait_ms)
        except KeyboardInterrupt:
            pass
        finally:
            self.display.close()
