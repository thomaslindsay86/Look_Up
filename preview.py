"""Windows / desktop preview CLI for Look_Up using shared_ui_lib."""

import argparse
from pathlib import Path

from shared_ui_lib.core.formatting import format_hhmm
from shared_ui_lib.drivers.profiles import get_display_profile, list_display_profiles

import config
from look_up.astro.sky import build_sky_report
from look_up.clock import FixedClock, SystemClock
from look_up.display_factory import create_display
from look_up.ui.dashboard import render_sky_dashboard


def _parse_local_datetime(text):
    raw = str(text).strip().replace("T", " ")
    parts = raw.split()
    date_part = parts[0]
    time_part = parts[1] if len(parts) > 1 else "22:00"
    ymd = [int(x) for x in date_part.split("-")]
    if len(ymd) != 3:
        raise ValueError("Expected YYYY-MM-DD[ HH:MM[:SS]], got '%s'" % text)
    hms = [int(x) for x in time_part.split(":")]
    hh = hms[0] if len(hms) >= 1 else 0
    mm = hms[1] if len(hms) >= 2 else 0
    ss = hms[2] if len(hms) >= 3 else 0
    return (ymd[0], ymd[1], ymd[2], hh, mm, ss)


def _format_summary(report):
    lt = report["local_tuple"]
    sun = report["sun"]
    ev = report["sun_events"]
    moon = report["moon"]
    lines = [
        "%s  %04d-%02d-%02d %02d:%02d %s  (%.4f°N, %.4f°E)"
        % (
            report["location_name"],
            lt[0], lt[1], lt[2], lt[3], lt[4],
            report["tz_label"],
            report["lat_deg"],
            report["lon_deg"],
        ),
        "Sun: %s (alt %+.1f°, %s)  Rise %s  Set %s"
        % (
            sun["twilight"],
            sun["alt_deg"],
            sun["compass"],
            format_hhmm(*ev["sunrise"]) if ev["sunrise"] else "--:--",
            format_hhmm(*ev["sunset"]) if ev["sunset"] else "--:--",
        ),
        "Moon: %s  %d%% lit  age %.1fd  elong %.1f°  alt %+.1f° %s"
        % (
            moon["phase_name"],
            moon["illumination_pct"],
            moon["age_days"],
            moon["elong_deg"],
            moon["alt_deg"],
            moon["compass"],
        ),
        "Planets (heliocentric lon / local alt / visibility):",
    ]
    for p in report["planets"]:
        if p["key"] == "earth":
            lines.append(
                "  %-8s helio=%6.1f°  dist=%.3f AU"
                % (p["name"], p["helio_lon_deg"], p["helio_dist_au"])
            )
            continue
        if p["visible_now"]:
            status = "VISIBLE NOW"
        elif p["rises_later_tonight"]:
            status = "UP %s-%s" % (p["tonight_start_hm"], p["tonight_end_hm"])
        elif p["visible_tonight"]:
            status = "TONIGHT %s-%s" % (p["tonight_start_hm"], p["tonight_end_hm"])
        else:
            status = "NOT VISIBLE"
        tag = "" if p["naked_eye"] else "*"
        lines.append(
            "  %-8s helio=%6.1f°  alt=%+5.1f° %-2s  mag=%+4.1f  %s%s"
            % (
                p["name"] + tag,
                p["helio_lon_deg"],
                p["alt_deg"],
                p["compass"],
                p["magnitude"],
                status,
                " (%s)" % p["elong_side"] if p["elong_deg"] is not None else "",
            )
        )
    return "\n".join(lines)


def main():
    profile_keys = [k for k, _ in list_display_profiles()]
    parser = argparse.ArgumentParser(description="Preview Look_Up Hong Kong astronomy display on desktop.")
    parser.add_argument(
        "--profile",
        default=config.DISPLAY_PROFILE,
        help="Display profile from shared_ui_lib (%s)" % ", ".join(profile_keys),
    )
    parser.add_argument("--width", type=int, default=None, help="Custom display width override")
    parser.add_argument("--height", type=int, default=None, help="Custom display height override")
    parser.add_argument("--rotation", type=int, default=0, choices=(0, 90, 180, 270))
    parser.add_argument("--zoom", type=int, default=0, help="Tk preview zoom factor (0=auto)")
    parser.add_argument("--datetime", dest="dt", default=None, help='Local HKT time, e.g. "2026-12-19 22:45"')
    parser.add_argument("--save", default=None, help="Save output image (.png via Pillow or .pgm)")
    parser.add_argument("--headless", action="store_true", help="Render/save without opening a Tk window")
    parser.add_argument("--text", action="store_true", help="Print astronomical summary to stdout")
    args = parser.parse_args()

    if args.width is not None and args.height is not None:
        w, h = args.width, args.height
    else:
        prof = get_display_profile(args.profile)
        w, h = prof["width"], prof["height"]

    zoom = args.zoom if args.zoom > 0 else (2 if max(w, h) <= 480 else 1)

    if args.dt:
        clock = FixedClock(_parse_local_datetime(args.dt), tz_offset_hours=config.TZ_OFFSET_HOURS)
    else:
        _, now_local = SystemClock(tz_offset_hours=config.TZ_OFFSET_HOURS).now()
        clock = FixedClock(now_local, tz_offset_hours=config.TZ_OFFSET_HOURS)

    def render_into(display):
        utc_t, local_t = clock.now()
        report = build_sky_report(
            utc_t,
            local_t,
            config.LATITUDE,
            config.LONGITUDE,
            config.TZ_OFFSET_HOURS,
            location_name=config.LOCATION_NAME,
            tz_label=config.TZ_LABEL,
        )
        render_sky_dashboard(display, report)
        display.show()
        return report

    save_path = Path(args.save) if args.save else None
    is_png = save_path is not None and save_path.suffix.lower() == ".png"

    # Headless PNG export uses PillowAdapter directly
    if args.headless and is_png:
        kwargs = {"rotation": args.rotation}
        if args.width is not None and args.height is not None:
            kwargs["width"] = args.width
            kwargs["height"] = args.height
        display = create_display("pillow", profile=args.profile, **kwargs)
        report = render_into(display)
        display.save(str(save_path))
        if args.text:
            print(_format_summary(report))
        print("Saved %s" % save_path)
        return

    # Build Tk preview adapter
    tk_kwargs = {
        "title": "Look_Up - %s (%s %dx%d)" % (config.LOCATION_NAME, args.profile, w, h),
        "zoom": zoom,
        "save_path": str(save_path) if (save_path and not is_png) else None,
        "headless": args.headless,
        "rotation": args.rotation,
    }
    if args.width is not None and args.height is not None:
        tk_kwargs["width"] = args.width
        tk_kwargs["height"] = args.height

    holder = {}

    def on_refresh():
        rep = render_into(holder["display"])
        if args.text:
            print("\n" + _format_summary(rep))

    tk_kwargs["on_refresh"] = on_refresh
    display = create_display("tk_preview", profile=args.profile, **tk_kwargs)
    holder["display"] = display

    report = render_into(display)
    if args.text:
        print(_format_summary(report))

    if is_png and save_path is not None:
        p_kwargs = {"rotation": args.rotation}
        if args.width is not None and args.height is not None:
            p_kwargs["width"] = args.width
            p_kwargs["height"] = args.height
        p_disp = create_display("pillow", profile=args.profile, **p_kwargs)
        render_sky_dashboard(p_disp, report)
        p_disp.show()
        p_disp.save(str(save_path))
        print("Saved %s" % save_path)

    if args.headless:
        if save_path and not is_png:
            print("Saved %s" % save_path)
        return

    # Bind interactive time-stepping hotkeys if Tk window is active
    root = getattr(display, "_root", None)
    if root is not None:
        def _step(delta_sec):
            clock.advance_seconds(delta_sec)
            rep = render_into(display)
            if args.text:
                print("\n" + _format_summary(rep))

        def _reset_now():
            _, now_local = SystemClock(tz_offset_hours=config.TZ_OFFSET_HOURS).now()
            clock.set_local(now_local)
            rep = render_into(display)
            if args.text:
                print("\n" + _format_summary(rep))

        root.bind("<Left>", lambda _e: _step(-86400))
        root.bind("<Right>", lambda _e: _step(86400))
        root.bind("<Down>", lambda _e: _step(-3600))
        root.bind("<Up>", lambda _e: _step(3600))
        root.bind("n", lambda _e: _reset_now())
        root.bind("N", lambda _e: _reset_now())

        status = getattr(display, "_status", None)
        if status is not None:
            status.set("Left/Right: +-1d | Up/Down: +-1h | N: Now | S: Save | Q: Quit")

    display.run_mainloop()


if __name__ == "__main__":
    main()
