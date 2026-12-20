"""Application controller coordinating clock, sky report, and shared_pi_core AppRunner."""

from shared_pi_core.runner.loop import AppRunner

from look_up.astro.sky import build_sky_report
from look_up.ui.dashboard import render_sky_dashboard


def _minute_key(report):
    lt = report["local_tuple"]
    return (lt[0], lt[1], lt[2], lt[3], lt[4])


class AstroApp:
    """Periodic offline astronomical dashboard controller powered by AppRunner."""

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
        self._runner = AppRunner(
            display=display,
            fetch_fn=self.compute_report,
            render_fn=render_sky_dashboard,
            refresh_ms=self.refresh_interval_ms,
            dirty_key_fn=_minute_key,
            partial_updates=display.is_epaper,
        )

    @property
    def last_report(self):
        return self._runner.last_state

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
        self._runner.partial_updates = bool(partial) and self.display.is_epaper
        return self._runner.step(force=force)

    def run_forever(self):
        """Continuously update the display on the configured refresh schedule."""
        self._runner.partial_updates = self.display.is_epaper
        self._runner.run_forever()
