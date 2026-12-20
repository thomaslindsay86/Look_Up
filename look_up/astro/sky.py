"""High-level sky report and tonight's planet visibility scan for Hong Kong.

Pure Python (runs unchanged on CPython and MicroPython).
"""

from shared_pi_core.runtime.formatting import format_hhmm

from look_up.astro.coords import azimuth_to_compass, equatorial_to_horizontal
from look_up.astro.moon import moon_phase_info
from look_up.astro.planets import compute_all_planets
from look_up.astro.sun import sun_events_for_local_date, sun_horizontal
from look_up.astro.time_math import days_since_j2000_split, lst_deg, shift_datetime


def _visibility_thresholds(planet_key):
    if planet_key in ("mercury", "venus"):
        return (3.0, 10.0)
    return (5.0, 12.0)


def _hm_to_utc_tuple(local_ymd, hm_tuple, tz_offset_hours):
    if hm_tuple is None:
        return None
    y, m, d = local_ymd
    hh, mm = hm_tuple
    return shift_datetime(y, m, d, hh, mm, 0, -int(round(tz_offset_hours * 3600)))


def _tonight_window_utc(local_tuple, lat_deg, lon_deg, tz_offset_hours):
    """Return (start_utc, end_utc) for tonight's dark window (civil dusk to dawn)."""
    ly, lm, ld, lh, _lmin, _lsec = local_tuple
    if lh < 12:
        prev_local = shift_datetime(ly, lm, ld, 12, 0, 0, -86400)
        dusk_ymd = (prev_local[0], prev_local[1], prev_local[2])
        dawn_ymd = (ly, lm, ld)
    else:
        dusk_ymd = (ly, lm, ld)
        next_local = shift_datetime(ly, lm, ld, 12, 0, 0, 86400)
        dawn_ymd = (next_local[0], next_local[1], next_local[2])

    ev_dusk = sun_events_for_local_date(dusk_ymd[0], dusk_ymd[1], dusk_ymd[2], lat_deg, lon_deg, tz_offset_hours)
    ev_dawn = sun_events_for_local_date(dawn_ymd[0], dawn_ymd[1], dawn_ymd[2], lat_deg, lon_deg, tz_offset_hours)

    dusk_hm = ev_dusk["civil_dusk"] or ev_dusk["sunset"] or (18, 30)
    dawn_hm = ev_dawn["civil_dawn"] or ev_dawn["sunrise"] or (6, 30)

    start_utc = _hm_to_utc_tuple(dusk_ymd, dusk_hm, tz_offset_hours)
    end_utc = _hm_to_utc_tuple(dawn_ymd, dawn_hm, tz_offset_hours)
    return (start_utc, end_utc)


def _utc_diff_seconds(a_utc, b_utc):
    from look_up.astro.time_math import ymd_to_jdn

    days = ymd_to_jdn(a_utc[0], a_utc[1], a_utc[2]) - ymd_to_jdn(b_utc[0], b_utc[1], b_utc[2])
    secs = (a_utc[3] - b_utc[3]) * 3600 + (a_utc[4] - b_utc[4]) * 60 + (a_utc[5] - b_utc[5])
    return days * 86400 + secs


def _scan_planet_tonight(planet, start_utc, total_seconds, lat_deg, lon_deg, tz_offset_hours):
    """Scan tonight's dark window in 15-min steps using fixed RA/Dec."""
    min_alt, min_elong = _visibility_thresholds(planet["key"])
    ra = planet["ra_deg"]
    dec = planet["dec_deg"]
    elong = planet["elong_deg"]

    if elong is None or elong < min_elong or total_seconds <= 0:
        return {
            "visible_tonight": False,
            "tonight_start_hm": None,
            "tonight_end_hm": None,
            "peak_alt_deg": -90.0,
            "peak_compass": "",
        }

    step_sec = 900
    steps = total_seconds // step_sec
    first_sec = None
    last_sec = None
    peak_alt = -90.0
    peak_az = 0.0
    tz_sec = int(round(tz_offset_hours * 3600))

    for i in range(steps + 1):
        offset = i * step_sec
        if offset > total_seconds:
            offset = total_seconds
        u = shift_datetime(
            start_utc[0], start_utc[1], start_utc[2],
            start_utc[3], start_utc[4], start_utc[5],
            offset,
        )
        di, df = days_since_j2000_split(u[0], u[1], u[2], u[3], u[4], u[5])
        lst = lst_deg(di, df, lon_deg)
        alt, az = equatorial_to_horizontal(ra, dec, lst, lat_deg)
        if alt >= min_alt:
            if first_sec is None:
                first_sec = offset
            last_sec = offset
            if alt > peak_alt:
                peak_alt = alt
                peak_az = az

    if first_sec is None:
        return {
            "visible_tonight": False,
            "tonight_start_hm": None,
            "tonight_end_hm": None,
            "peak_alt_deg": -90.0,
            "peak_compass": "",
        }

    t_start = shift_datetime(
        start_utc[0], start_utc[1], start_utc[2],
        start_utc[3], start_utc[4], start_utc[5],
        first_sec + tz_sec,
    )
    t_end = shift_datetime(
        start_utc[0], start_utc[1], start_utc[2],
        start_utc[3], start_utc[4], start_utc[5],
        last_sec + tz_sec,
    )
    return {
        "visible_tonight": True,
        "tonight_start_hm": format_hhmm(t_start[3], t_start[4]),
        "tonight_end_hm": format_hhmm(t_end[3], t_end[4]),
        "peak_alt_deg": peak_alt,
        "peak_compass": azimuth_to_compass(peak_az),
    }


def build_sky_report(
    utc_tuple,
    local_tuple,
    lat_deg,
    lon_deg,
    tz_offset_hours,
    location_name="HONG KONG",
    tz_label="HKT",
):
    """Build a complete local sky report dict for the given UTC and local timestamps."""
    uy, um, ud, uh, umin, usec = utc_tuple
    ly, lm, ld, _lh, _lmin, _lsec = local_tuple

    d_int, day_frac = days_since_j2000_split(uy, um, ud, uh, umin, usec)
    sun = sun_horizontal(d_int, day_frac, lat_deg, lon_deg)
    sun_events = sun_events_for_local_date(ly, lm, ld, lat_deg, lon_deg, tz_offset_hours)
    moon = moon_phase_info(d_int, day_frac, lat_deg, lon_deg)
    planets = compute_all_planets(d_int, day_frac, lat_deg, lon_deg)

    start_utc, end_utc = _tonight_window_utc(local_tuple, lat_deg, lon_deg, tz_offset_hours)
    total_sec = _utc_diff_seconds(end_utc, start_utc)
    if total_sec < 0:
        total_sec = 0

    sky_planets = []
    for p in planets:
        if p["key"] == "earth":
            continue
        min_alt, min_elong = _visibility_thresholds(p["key"])
        vis_now = (
            bool(sun["is_night"])
            and p["alt_deg"] >= min_alt
            and p["elong_deg"] >= min_elong
        )
        scan = _scan_planet_tonight(p, start_utc, total_sec, lat_deg, lon_deg, tz_offset_hours)
        p["visible_now"] = vis_now
        p["visible_tonight"] = scan["visible_tonight"]
        p["tonight_start_hm"] = scan["tonight_start_hm"]
        p["tonight_end_hm"] = scan["tonight_end_hm"]
        p["peak_alt_deg"] = scan["peak_alt_deg"]
        p["peak_compass"] = scan["peak_compass"]
        p["rises_later_tonight"] = bool(sun["is_night"]) and (not vis_now) and scan["visible_tonight"]
        sky_planets.append(p)

    if sun["is_night"]:
        sky_planets.sort(
            key=lambda p: (
                0 if p["visible_now"] else (1 if p["rises_later_tonight"] else 2),
                0 if p["naked_eye"] else 1,
                p["magnitude"],
            )
        )
    else:
        sky_planets.sort(
            key=lambda p: (
                0 if p["visible_tonight"] else 1,
                0 if p["naked_eye"] else 1,
                p["magnitude"],
            )
        )

    return {
        "location_name": location_name,
        "lat_deg": float(lat_deg),
        "lon_deg": float(lon_deg),
        "tz_offset_hours": tz_offset_hours,
        "tz_label": tz_label,
        "utc_tuple": tuple(utc_tuple),
        "local_tuple": tuple(local_tuple),
        "sun": sun,
        "sun_events": sun_events,
        "moon": moon,
        "planets": planets,
        "sky_planets": sky_planets,
    }
