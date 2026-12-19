"""Moon phase disc renderer and info card widget."""

import math

from shared_ui_lib.assets.font_5x7 import FONT_5X7
from shared_ui_lib.core.layout import truncate_text, wrap_text
from shared_ui_lib.core.palette import BG, FG


def draw_moon_disc(display, cx, cy, radius, elong_deg):
    """Draw a crisp 1-bit Moon disc lit for Northern Hemisphere observers (HK).

    Waxing (0 < elong < 180) illuminates the right limb;
    Waning (180 <= elong < 360) illuminates the left limb.
    """
    cxi = int(cx)
    cyi = int(cy)
    r = max(4, int(radius))
    e = float(elong_deg) % 360.0
    waxing = e < 180.0
    cos_e = math.cos(math.radians(e))
    r2 = float(r * r)

    for dy in range(-r, r + 1):
        rem = r2 - float(dy * dy)
        if rem < 0.0:
            continue
        half_w = math.sqrt(rem)
        max_dx = int(round(half_w))
        py = cyi + dy

        # Fill dark disc base first, then carve out lit pixels in BG
        if max_dx >= 0:
            display.draw_line(cxi - max_dx, py, cxi + max_dx, py, color=FG, thickness=1)

        if waxing:
            # Terminator moves from right edge (+half_w at New) to left edge (-half_w at Full)
            x_term = int(round(cos_e * half_w))
            if x_term <= max_dx:
                x0 = cxi + max(-max_dx, x_term)
                x1 = cxi + max_dx
                if x0 <= x1:
                    display.draw_line(x0, py, x1, py, color=BG, thickness=1)
        else:
            # Terminator moves from right edge (+half_w at Full) to left edge (-half_w at New)
            x_term = int(round(-cos_e * half_w))
            if x_term >= -max_dx:
                x0 = cxi - max_dx
                x1 = cxi + min(max_dx, x_term)
                if x0 <= x1:
                    display.draw_line(x0, py, x1, py, color=BG, thickness=1)

    # Always draw crisp outer rim so Full Moon stands cleanly off white paper
    display.draw_circle(cxi, cyi, r, color=FG, fill=False)


def _draw_card_header(display, rect, title, header_h=15):
    display.draw_rect(rect.x, rect.y, rect.w, rect.h, color=FG, fill=False)
    display.draw_line(rect.x, rect.y + header_h, rect.right - 1, rect.y + header_h, color=FG)
    txt = truncate_text(title, rect.w - 10, lambda t: FONT_5X7.measure(t, scale=1))
    display.draw_text(txt, rect.x + 6, rect.y + (header_h - 7) // 2 + 1, font=FONT_5X7, color=FG, scale=1)
    return header_h + 1


def draw_moon_panel(display, rect, moon, compact=False):
    """Draw the Moon phase card containing disc, phase name, illumination, and HK position."""
    if rect.w < 40 or rect.h < 40:
        return

    header_h = 12 if compact else 15
    title = "MOON" if compact else "MOON PHASE"
    top_off = _draw_card_header(display, rect, title, header_h=header_h)
    inner = rect.inset(top=top_off + 3, right=4, bottom=3, left=4)
    if inner.w < 24 or inner.h < 24:
        return

    if compact:
        r = min((inner.h - 4) // 2, (inner.w - 6) // 2, 24)
        if inner.h >= inner.w:
            # Tall compact layout: disc on top, stats below
            cx = inner.cx
            cy = inner.y + r + 2
            draw_moon_disc(display, cx, cy, r, moon["elong_deg"])
            ty = cy + r + 5
            illum_txt = "%d%%" % moon["illumination_pct"]
            w_il = FONT_5X7.measure(illum_txt, scale=1)
            if ty + 7 <= inner.bottom:
                display.draw_text(illum_txt, inner.cx - w_il // 2, ty, font=FONT_5X7, color=FG, scale=1)
                ty += 10
            short_txt = truncate_text(moon["short_name"], inner.w, lambda t: FONT_5X7.measure(t, scale=1))
            w_sh = FONT_5X7.measure(short_txt, scale=1)
            if ty + 7 <= inner.bottom:
                display.draw_text(short_txt, inner.cx - w_sh // 2, ty, font=FONT_5X7, color=FG, scale=1)
                ty += 10
            sky_txt = ("%+d° %s" % (int(round(moon["alt_deg"])), moon["compass"])) if moon["is_up"] else "BELOW"
            sky_txt = truncate_text(sky_txt, inner.w, lambda t: FONT_5X7.measure(t, scale=1))
            w_sk = FONT_5X7.measure(sky_txt, scale=1)
            if ty + 7 <= inner.bottom:
                display.draw_text(sky_txt, inner.cx - w_sk // 2, ty, font=FONT_5X7, color=FG, scale=1)
        else:
            cx = inner.x + r + 3
            cy = inner.cy
            draw_moon_disc(display, cx, cy, r, moon["elong_deg"])
            tx = cx + r + 6
            tw = inner.right - tx
            ty = inner.y + 4
            if tw >= 24:
                lines = [
                    moon["short_name"],
                    "%d%% LIT" % moon["illumination_pct"],
                    "AGE %.1fd" % moon["age_days"],
                    ("%+d° %s" % (int(round(moon["alt_deg"])), moon["compass"])) if moon["is_up"] else "BELOW",
                ]
                for ln in lines:
                    if ty + 7 > inner.bottom:
                        break
                    t_fit = truncate_text(ln, tw, lambda t: FONT_5X7.measure(t, scale=1))
                    display.draw_text(t_fit, tx, ty, font=FONT_5X7, color=FG, scale=1)
                    ty += 11
        return

    # Standard / Large layout
    scale = 2 if (inner.w >= 300 and inner.h >= 120) else 1
    line_step = 10 * scale + (1 if scale == 1 else 2)

    r = min((inner.h - 4) // 2, int(inner.w * 0.24), 48 if scale == 2 else 30)
    r = max(14, r)
    cx = inner.x + r + 6
    cy = inner.cy
    draw_moon_disc(display, cx, cy, r, moon["elong_deg"])

    tx = cx + r + 10
    tw = inner.right - tx
    if tw < 30:
        return

    measure = lambda t: FONT_5X7.measure(t, scale=scale)
    phase_lines = wrap_text(moon["phase_name"].upper(), tw, measure)
    if len(phase_lines) > 2:
        phase_lines = phase_lines[:2]

    info_lines = []
    info_lines.append("%d%% LIT  %.1fd" % (moon["illumination_pct"], moon["age_days"]))
    if moon["is_up"]:
        info_lines.append("HK %+d° %s" % (int(round(moon["alt_deg"])), moon["compass"]))
    else:
        info_lines.append("HK BELOW HORIZON")

    if inner.h >= (len(phase_lines) + 3) * line_step:
        if moon["days_to_full"] < moon["days_to_new"]:
            info_lines.append("FULL IN %.1fd" % moon["days_to_full"])
        else:
            info_lines.append("NEW IN %.1fd" % moon["days_to_new"])

    total_lines = len(phase_lines) + len(info_lines)
    total_h = total_lines * line_step - 3
    ty = inner.y + max(0, (inner.h - total_h) // 2)

    for ln in phase_lines:
        if ty + 7 * scale > inner.bottom:
            break
        t_fit = truncate_text(ln, tw, measure)
        display.draw_text(t_fit, tx, ty, font=FONT_5X7, color=FG, scale=scale, bold=(scale >= 2))
        ty += line_step

    ty += 2 if scale == 1 else 3
    for ln in info_lines:
        if ty + 7 * scale > inner.bottom:
            break
        t_fit = truncate_text(ln, tw, measure)
        display.draw_text(t_fit, tx, ty, font=FONT_5X7, color=FG, scale=scale)
        ty += line_step
