"""Visible planets list panel for Hong Kong night sky."""

from shared_ui_lib.assets.font_5x7 import FONT_5X7
from shared_ui_lib.core.layout import truncate_text
from shared_ui_lib.core.palette import FG


def draw_planets_panel(display, rect, report, compact=False):
    """Draw the visible planets table for Hong Kong (live at night, tonight by day)."""
    if rect.w < 40 or rect.h < 32:
        return

    is_night = bool(report["sun"]["is_night"])
    header_h = 12 if compact else 15
    display.draw_rect(rect.x, rect.y, rect.w, rect.h, color=FG, fill=False)
    display.draw_line(rect.x, rect.y + header_h, rect.right - 1, rect.y + header_h, color=FG)

    if compact:
        title = "PLANETS" if is_night else "TONIGHT"
    else:
        title = "PLANETS NOW" if is_night else "TONIGHT IN HK"
    t_fit = truncate_text(title, rect.w - 10, lambda t: FONT_5X7.measure(t, scale=1))
    display.draw_text(t_fit, rect.x + 6, rect.y + (header_h - 7) // 2 + 1, font=FONT_5X7, color=FG, scale=1)

    inner = rect.inset(top=header_h + 5, right=7, bottom=4, left=6)
    if inner.h < 10 or inner.w < 30:
        return

    sky_planets = report["sky_planets"]
    if is_night:
        shown = [p for p in sky_planets if p["visible_now"] or p["rises_later_tonight"]]
    else:
        shown = [p for p in sky_planets if p["visible_tonight"]]

    if not shown:
        msg = "NONE" if compact else "NO PLANETS TONIGHT"
        m_fit = truncate_text(msg, inner.w, lambda t: FONT_5X7.measure(t, scale=1))
        display.draw_text(m_fit, inner.x + 2, inner.y + 4, font=FONT_5X7, color=FG, scale=1)
        return

    scale = 2 if (not compact and inner.w >= 340 and inner.h >= 210) else 1
    row_h = 12 if compact else (24 if scale == 2 else 17)
    max_rows = max(1, inner.h // row_h)
    y = inner.y

    for idx, p in enumerate(shown):
        if idx >= max_rows or y + 7 * scale > inner.bottom:
            break

        dot_r = 3 if scale == 2 else 2
        dot_x = inner.x + dot_r + 1
        dot_y = y + (7 * scale) // 2

        if is_night:
            filled = bool(p["visible_now"])
        else:
            filled = bool(p["naked_eye"])
        display.draw_circle(dot_x, dot_y, dot_r, color=FG, fill=filled)

        tx = dot_x + dot_r + (7 if scale == 2 else 5)
        tw = inner.right - tx
        name_txt = p["short"] if compact else p["name"].upper()
        if not p["naked_eye"]:
            name_txt = name_txt + "*"

        if compact:
            if is_night and p["visible_now"]:
                line = "%s %+d° %s" % (name_txt, int(round(p["alt_deg"])), p["compass"])
            elif p["tonight_start_hm"]:
                line = "%s %s" % (name_txt, p["tonight_start_hm"])
            else:
                line = name_txt
            l_fit = truncate_text(line, tw, lambda t: FONT_5X7.measure(t, scale=1))
            display.draw_text(l_fit, tx, y, font=FONT_5X7, color=FG, scale=1)
            y += row_h
            continue

        # Standard / Large row: Name on left, details right-aligned on same line
        if is_night:
            if p["visible_now"]:
                detail = "%+d° %-2s %+.1f" % (
                    int(round(p["alt_deg"])),
                    p["compass"],
                    p["magnitude"],
                )
            else:
                detail = "UP %s %-2s" % (p["tonight_start_hm"], p["peak_compass"])
        else:
            detail = "%s-%s %-2s" % (
                p["tonight_start_hm"],
                p["tonight_end_hm"],
                p["peak_compass"],
            )

        dw = FONT_5X7.measure(detail, scale=scale)
        # If tight, fall back to shorter format so columns never collide
        if dw + FONT_5X7.measure(name_txt, scale=scale) + 6 > tw:
            name_txt = p["short"] + ("" if p["naked_eye"] else "*")
            if is_night and p["visible_now"]:
                detail = "%+d° %s" % (int(round(p["alt_deg"])), p["compass"])
            elif is_night:
                detail = "UP %s" % p["tonight_start_hm"]
            else:
                detail = "%s %s" % (p["tonight_start_hm"], p["peak_compass"])
            dw = FONT_5X7.measure(detail, scale=scale)

        max_name_w = max(0, tw - dw - 4)
        n_fit = truncate_text(name_txt, max_name_w, lambda t: FONT_5X7.measure(t, scale=scale))
        display.draw_text(n_fit, tx, y, font=FONT_5X7, color=FG, scale=scale)
        dx = inner.right - dw
        if dx >= tx:
            display.draw_text(detail, dx, y, font=FONT_5X7, color=FG, scale=scale)

        # Subtle dotted separator between rows on non-compact displays
        if idx < len(shown) - 1 and idx < max_rows - 1 and y + row_h - 4 < inner.bottom:
            sep_y = y + row_h - 4
            for sx in range(inner.x + 2, inner.right - 2, 4):
                display.draw_pixel(sx, sep_y, color=FG)
        y += row_h
