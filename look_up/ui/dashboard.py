"""Responsive sky dashboard renderer adapting to any DisplayAdapter size."""

from shared_ui_lib.assets.font_5x7 import FONT_5X7
from shared_ui_lib.core.formatting import format_hhmm
from shared_ui_lib.core.layout import Rect, fit_scale, split_columns, split_rows, truncate_text
from shared_ui_lib.core.palette import BG, FG

from look_up.ui.helio_chart import draw_heliocentric_chart
from look_up.ui.moon_widget import draw_moon_panel
from look_up.ui.planets_panel import draw_planets_panel


def _format_coord(lat_deg, lon_deg):
    ns = "N" if lat_deg >= 0.0 else "S"
    ew = "E" if lon_deg >= 0.0 else "W"
    return "%.1f°%s %.1f°%s" % (abs(lat_deg), ns, abs(lon_deg), ew)


def _format_sun_span(sun_events):
    sr = sun_events.get("sunrise")
    ss = sun_events.get("sunset")
    if sr is None or ss is None:
        return "SUN --:--"
    return "SUN %s-%s" % (format_hhmm(sr[0], sr[1]), format_hhmm(ss[0], ss[1]))


def _draw_header(display, rect, report, compact=False):
    display.draw_rect(rect.x, rect.y, rect.w, rect.h, color=FG, fill=True)
    lt = report["local_tuple"]
    tz_label = report.get("tz_label", "HKT")
    if compact:
        left_txt = "HK SKY"
        right_txt = "%02d-%02d %02d:%02d" % (lt[1], lt[2], lt[3], lt[4])
        scale = 1
    else:
        left_txt = report.get("location_name", "HONG KONG")
        right_txt = "%04d-%02d-%02d %02d:%02d %s" % (lt[0], lt[1], lt[2], lt[3], lt[4], tz_label)
        # Fit scale=2 only when both sides fit cleanly with breathing room
        max_sc = 2 if rect.h >= 22 else 1
        needed_fn = lambda _t, s: FONT_5X7.measure(left_txt, scale=s) + FONT_5X7.measure(right_txt, scale=s) + 20
        scale = fit_scale("", rect.w, needed_fn, max_scale=max_sc, min_scale=1)
        if scale == 1 and rect.h >= 22 and rect.w >= 360:
            # Keep crisp big title + date on 400x300 by shortening date slightly
            short_right = "%04d-%02d-%02d %02d:%02d" % (lt[0], lt[1], lt[2], lt[3], lt[4])
            if FONT_5X7.measure(left_txt, scale=2) + FONT_5X7.measure(short_right, scale=2) + 20 <= rect.w:
                right_txt = short_right
                scale = 2

    ty = rect.y + (rect.h - 7 * scale) // 2
    rw = FONT_5X7.measure(right_txt, scale=scale)
    if rw + 12 >= rect.w:
        r_fit = truncate_text(right_txt, rect.w - 8, lambda t: FONT_5X7.measure(t, scale=scale))
        display.draw_text(r_fit, rect.x + 4, ty, font=FONT_5X7, color=BG, scale=scale)
        return

    display.draw_text(left_txt, rect.x + 6, ty, font=FONT_5X7, color=BG, scale=scale, bold=(scale >= 2))
    display.draw_text(right_txt, rect.right - rw - 6, ty, font=FONT_5X7, color=BG, scale=scale)


def _draw_footer(display, rect, report):
    coord = _format_coord(report["lat_deg"], report["lon_deg"])
    sun_span = _format_sun_span(report["sun_events"])
    mode_txt = report["sun"]["twilight"]
    text = "HK %s | %s | %s | *BIN/TEL" % (coord, sun_span, mode_txt)
    if FONT_5X7.measure(text, scale=1) > rect.w - 8:
        text = "%s | %s | %s" % (sun_span, mode_txt, coord)
    t_fit = truncate_text(text, rect.w - 8, lambda t: FONT_5X7.measure(t, scale=1))
    tw = FONT_5X7.measure(t_fit, scale=1)
    display.draw_text(
        t_fit,
        rect.x + max(4, (rect.w - tw) // 2),
        rect.y + (rect.h - 7) // 2,
        font=FONT_5X7,
        color=FG,
        scale=1,
    )


def render_sky_dashboard(display, report):
    """Render the full Hong Kong astronomy dashboard onto any DisplayAdapter."""
    display.clear(BG)
    w = display.width
    h = display.height
    root = Rect(0, 0, w, h)

    # 1. Compact landscape (e.g., 2in9-land 296x128)
    if w >= h and h < 180:
        hdr = Rect(0, 0, w, 14)
        _draw_header(display, hdr, report, compact=True)
        body = root.inset(top=16, right=2, bottom=2, left=2)
        c_moon, c_planets, c_helio = split_columns(body, 3, gap=3, weights=(30, 38, 32))
        draw_moon_panel(display, c_moon, report["moon"], compact=True)
        draw_planets_panel(display, c_planets, report, compact=True)
        draw_heliocentric_chart(display, c_helio, report["planets"], compact=True)
        return

    # 2. Portrait (e.g., 3in7 280x480 or 2in9 128x296)
    if h > w:
        narrow = w < 160
        hdr_h = 14 if narrow else 22
        ftr_h = 0 if narrow else 14
        hdr = Rect(0, 0, w, hdr_h)
        _draw_header(display, hdr, report, compact=narrow)
        body = root.inset(top=hdr_h + 3, right=3, bottom=(ftr_h + 2) if ftr_h else 3, left=3)
        r_helio, r_moon, r_planets = split_rows(body, 3, gap=3, weights=(42, 23, 35))
        draw_heliocentric_chart(display, r_helio, report["planets"], compact=narrow)
        draw_moon_panel(display, r_moon, report["moon"], compact=narrow)
        draw_planets_panel(display, r_planets, report, compact=narrow)
        if ftr_h:
            _draw_footer(display, Rect(0, h - ftr_h, w, ftr_h), report)
        return

    # 3. Standard / Large landscape (e.g., 4in2 400x300, 3in7-land 480x280, 4in26 800x480)
    large = w >= 640 and h >= 360
    hdr_h = 30 if large else 24
    ftr_h = 18 if large else 14
    pad = 6 if large else 4
    gap = 6 if large else 4

    _draw_header(display, Rect(0, 0, w, hdr_h), report, compact=False)
    body = root.inset(top=hdr_h + pad, right=pad, bottom=ftr_h + 2, left=pad)
    col_left, col_right = split_columns(body, 2, gap=gap, weights=(48, 52))
    r_moon, r_planets = split_rows(col_left, 2, gap=gap, weights=(38, 62))

    draw_moon_panel(display, r_moon, report["moon"], compact=False)
    draw_planets_panel(display, r_planets, report, compact=False)
    draw_heliocentric_chart(display, col_right, report["planets"], compact=False)
    _draw_footer(display, Rect(0, h - ftr_h, w, ftr_h), report)
