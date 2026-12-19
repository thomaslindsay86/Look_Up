"""Heliocentric Solar System orrery chart widget for B&W e-Paper."""

import math

from shared_ui_lib.assets.font_5x7 import FONT_5X7
from shared_ui_lib.core.layout import Rect, truncate_text
from shared_ui_lib.core.palette import BG, FG


def _draw_dotted_circle(display, cx, cy, r, step_px=7):
    if r <= 2:
        return
    circ = 2.0 * math.pi * float(r)
    count = max(12, int(circ / float(step_px)))
    for i in range(count):
        ang = (2.0 * math.pi * i) / count
        px = int(round(cx + r * math.cos(ang)))
        py = int(round(cy - r * math.sin(ang)))
        display.draw_pixel(px, py, color=FG)


def _rects_overlap(a, b, pad=1):
    return not (
        a.right + pad <= b.x
        or b.right + pad <= a.x
        or a.bottom + pad <= b.y
        or b.bottom + pad <= a.y
    )


def _place_label(text, px, py, marker_r, bounds, placed, scale=1):
    """Choose a non-overlapping label top-left position around (px, py)."""
    lw = FONT_5X7.measure(text, scale=scale)
    lh = 7 * scale
    gap = marker_r + 3

    # 8 candidate anchors around marker: right, up, left, down, diagonals
    candidates = (
        (px + gap, py - lh // 2),
        (px - lw // 2, py - gap - lh),
        (px - gap - lw, py - lh // 2),
        (px - lw // 2, py + gap),
        (px + gap, py - gap - lh + 1),
        (px + gap, py + gap - 1),
        (px - gap - lw, py - gap - lh + 1),
        (px - gap - lw, py + gap - 1),
        (px + gap + 6, py - lh // 2),
        (px - gap - lw - 6, py - lh // 2),
        (px - lw // 2, py - gap - lh - 6),
        (px - lw // 2, py + gap + 6),
    )

    best_rect = None
    best_overlaps = 999
    for cx0, cy0 in candidates:
        x0 = max(bounds.x + 1, min(bounds.right - lw - 1, int(cx0)))
        y0 = max(bounds.y + 1, min(bounds.bottom - lh - 1, int(cy0)))
        cand = Rect(x0, y0, lw, lh)
        overlaps = 0
        for other in placed:
            if _rects_overlap(cand, other, pad=1):
                overlaps += 1
        if overlaps == 0:
            placed.append(cand)
            return (x0, y0)
        if overlaps < best_overlaps:
            best_overlaps = overlaps
            best_rect = cand

    if best_rect is None:
        x0 = max(bounds.x + 1, min(bounds.right - lw - 1, int(px + gap)))
        y0 = max(bounds.y + 1, min(bounds.bottom - lh - 1, int(py - lh // 2)))
        best_rect = Rect(x0, y0, lw, lh)
    placed.append(best_rect)
    return (best_rect.x, best_rect.y)


def _draw_sun(display, cx, cy, r):
    display.draw_circle(cx, cy, r, color=FG, fill=True)
    if r >= 4:
        ray = r + 3
        display.draw_line(cx - ray, cy, cx - r - 1, cy, color=FG)
        display.draw_line(cx + r + 1, cy, cx + ray, cy, color=FG)
        display.draw_line(cx, cy - ray, cx, cy - r - 1, color=FG)
        display.draw_line(cx, cy + r + 1, cx, cy + ray, color=FG)


def _draw_planet_marker(display, planet, px, py, r):
    key = planet["key"]
    # Clear small BG halo so marker stands cleanly off orbit dots
    display.draw_circle(px, py, r + 1, color=BG, fill=True)

    if key == "earth":
        # Distinct Earth marker: outer ring + inner filled dot
        outer = max(3, r + 1)
        display.draw_circle(px, py, outer, color=FG, fill=False)
        display.draw_circle(px, py, max(1, outer - 2), color=FG, fill=True)
        return outer

    display.draw_circle(px, py, r, color=FG, fill=True)
    if planet["has_rings"]:
        ring_len = r + 3
        display.draw_line(px - ring_len, py + 2, px + ring_len, py - 2, color=FG, thickness=1)
        return ring_len
    return r


def draw_heliocentric_chart(display, rect, planets, compact=False):
    """Draw a top-down (North Ecliptic Pole, CCW) heliocentric chart of the planets."""
    if rect.w < 50 or rect.h < 50:
        return

    header_h = 12 if compact else 15
    display.draw_rect(rect.x, rect.y, rect.w, rect.h, color=FG, fill=False)
    display.draw_line(rect.x, rect.y + header_h, rect.right - 1, rect.y + header_h, color=FG)

    title = "SOLAR SYS" if compact else "HELIOCENTRIC"
    t_fit = truncate_text(title, rect.w - 10, lambda t: FONT_5X7.measure(t, scale=1))
    display.draw_text(t_fit, rect.x + 6, rect.y + (header_h - 7) // 2 + 1, font=FONT_5X7, color=FG, scale=1)

    show_legend = (not compact) and (rect.h >= 160) and (rect.w >= 140)
    legend_h = 13 if show_legend else 0
    plot = rect.inset(top=header_h + 3, right=4, bottom=legend_h + 3, left=4)
    if plot.w < 36 or plot.h < 36:
        return

    cx = plot.cx
    cy = plot.cy
    r_max = min(plot.w, plot.h) // 2 - (9 if compact else 11)
    if r_max < 18:
        r_max = min(plot.w, plot.h) // 2 - 4

    # Use inner 6 planets on very tiny plots so orbits never collide
    if r_max < 42:
        visible = [p for p in planets if p["key"] not in ("uranus", "neptune")]
    else:
        visible = list(planets)

    n = len(visible)
    if n == 0:
        return

    r_min = max(10, int(r_max * 0.20))
    sun_r = 4 if r_max >= 55 else 3
    if sun_r >= r_min - 2:
        sun_r = max(2, r_min - 3)

    step = float(r_max - r_min) / max(1, n - 1) if n > 1 else 0.0
    orbit_radii = [int(round(r_min + i * step)) for i in range(n)]

    # Reserve bounding boxes for Sun and optional 0 deg tick/label before placing labels
    placed = [Rect(cx - sun_r - 2, cy - sun_r - 2, 2 * sun_r + 4, 2 * sun_r + 4)]

    # Draw subtle 0 deg (vernal equinox) tick at +X edge
    tick_x0 = cx + r_max + 2
    tick_x1 = min(plot.right - 2, cx + r_max + 5)
    if tick_x1 >= tick_x0:
        display.draw_line(tick_x0, cy, tick_x1, cy, color=FG)
        placed.append(Rect(tick_x0 - 1, cy - 2, tick_x1 - tick_x0 + 2, 5))
    if not compact and r_max >= 55 and cx + r_max + 19 <= plot.right:
        zero_lbl = "0°"
        zw = FONT_5X7.measure(zero_lbl, scale=1)
        zx = cx + r_max + 7
        zy = cy - 3
        display.draw_text(zero_lbl, zx, zy, font=FONT_5X7, color=FG, scale=1)
        placed.append(Rect(zx - 1, zy - 1, zw + 2, 9))

    # Draw dotted orbit rings
    dot_step = 8 if r_max >= 65 else 6
    for r_orb in orbit_radii:
        _draw_dotted_circle(display, cx, cy, r_orb, step_px=dot_step)

    # Draw central Sun
    _draw_sun(display, cx, cy, sun_r)

    # Draw planet markers and reserve their bounding boxes
    marker_info = []
    for idx, p in enumerate(visible):
        r_orb = orbit_radii[idx]
        ang = math.radians(p["helio_lon_deg"])
        px = int(round(cx + r_orb * math.cos(ang)))
        py = int(round(cy - r_orb * math.sin(ang)))
        if p["is_giant"]:
            mr = 3 if r_max >= 55 else 2
        else:
            mr = 2 if r_max >= 55 else 1
        eff_r = _draw_planet_marker(display, p, px, py, mr)
        placed.append(Rect(px - eff_r - 1, py - eff_r - 1, 2 * eff_r + 2, 2 * eff_r + 2))
        marker_info.append((p, px, py, eff_r))

    # Place labels cleanly around markers
    label_scale = 2 if (not compact and r_max >= 150) else 1
    show_labels = r_max >= 32
    if show_labels:
        for p, px, py, eff_r in marker_info:
            code = p["code"]
            lx, ly = _place_label(code, px, py, eff_r, plot, placed, scale=label_scale)
            # Clear tiny white box behind label so orbit dots never obscure text
            lw = FONT_5X7.measure(code, scale=label_scale)
            lh = 7 * label_scale
            display.draw_rect(lx - 1, ly - 1, lw + 2, lh + 2, color=BG, fill=True)
            display.draw_text(code, lx, ly, font=FONT_5X7, color=FG, scale=label_scale)

    if show_legend:
        legend = "N-POLE CCW  0°  E=EARTH"
        l_fit = truncate_text(legend, rect.w - 10, lambda t: FONT_5X7.measure(t, scale=1))
        lw = FONT_5X7.measure(l_fit, scale=1)
        display.draw_text(
            l_fit,
            rect.x + max(4, (rect.w - lw) // 2),
            rect.bottom - 11,
            font=FONT_5X7,
            color=FG,
            scale=1,
        )
