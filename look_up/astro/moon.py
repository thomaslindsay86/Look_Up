"""Lunar position and phase calculations (truncated Meeus Ch. 47).

Pure Python (runs unchanged on CPython and MicroPython).
Accuracy: ~0.05-0.1 deg ecliptic longitude, ~0.5% illumination.
"""

import math

from look_up.astro.coords import (
    azimuth_to_compass,
    ecliptic_to_equatorial,
    equatorial_to_horizontal,
    normalize_deg,
)
from look_up.astro.sun import sun_position
from look_up.astro.time_math import linear_angle_deg, lst_deg, obliquity_deg

_SYNODIC_MONTH_DAYS = 29.530588853


def moon_position(d_int, day_frac):
    """Compute geocentric lunar ecliptic and equatorial position."""
    d = float(d_int) + day_frac

    # Fundamental lunar/solar arguments (degrees), evaluated safely for float32
    lp = linear_angle_deg(218.3164477, 13.17639648, d_int, day_frac)
    dd = linear_angle_deg(297.8501921, 12.19074912, d_int, day_frac)
    m = linear_angle_deg(357.5291092, 0.98560028, d_int, day_frac)
    mp = linear_angle_deg(134.9633964, 13.06499295, d_int, day_frac)
    f = linear_angle_deg(93.2720950, 13.22935024, d_int, day_frac)

    dr = math.radians(dd)
    mr = math.radians(m)
    mpr = math.radians(mp)
    fr = math.radians(f)

    # Eccentricity correction factor (varies slowly; ~1.0 near J2000)
    t = d / 36525.0
    e_corr = 1.0 - 0.002516 * t

    # Top 16 longitude perturbation terms (degrees) from Meeus Table 47.A
    dlon = (
        6.288774 * math.sin(mpr)
        + 1.274027 * math.sin(2.0 * dr - mpr)
        + 0.658314 * math.sin(2.0 * dr)
        + 0.213618 * math.sin(2.0 * mpr)
        - 0.185116 * e_corr * math.sin(mr)
        - 0.114332 * math.sin(2.0 * fr)
        + 0.058793 * math.sin(2.0 * dr - 2.0 * mpr)
        + 0.057066 * e_corr * math.sin(2.0 * dr - mr - mpr)
        + 0.053322 * math.sin(2.0 * dr + mpr)
        + 0.045758 * e_corr * math.sin(2.0 * dr - mr)
        - 0.040923 * e_corr * math.sin(mr - mpr)
        - 0.034720 * math.sin(dr)
        - 0.030383 * e_corr * math.sin(mr + mpr)
        + 0.015327 * math.sin(2.0 * dr - 2.0 * fr)
        - 0.012528 * math.sin(mpr + 2.0 * fr)
        + 0.010980 * math.sin(mpr - 2.0 * fr)
    )

    # Top 8 latitude perturbation terms (degrees) from Meeus Table 47.B
    dlat = (
        5.128122 * math.sin(fr)
        + 0.280602 * math.sin(mpr + fr)
        + 0.277693 * math.sin(mpr - fr)
        + 0.173237 * math.sin(2.0 * dr - fr)
        + 0.055413 * math.sin(2.0 * dr - mpr + fr)
        + 0.046271 * math.sin(2.0 * dr - mpr - fr)
        + 0.032573 * math.sin(2.0 * dr + fr)
        + 0.017198 * math.sin(2.0 * mpr + fr)
    )

    lon_deg = normalize_deg(lp + dlon)
    lat_deg = dlat
    obl = obliquity_deg(d)
    ra_deg, dec_deg = ecliptic_to_equatorial(lon_deg, lat_deg, obl)
    return {
        "lon_deg": lon_deg,
        "lat_deg": lat_deg,
        "ra_deg": ra_deg,
        "dec_deg": dec_deg,
    }


def _phase_names(elong_deg):
    e = normalize_deg(elong_deg)
    if e < 7.0 or e >= 353.0:
        return ("New Moon", "NEW MOON")
    if e < 83.0:
        return ("Waxing Crescent", "WAX CRES")
    if e <= 97.0:
        return ("First Quarter", "1ST QTR")
    if e < 173.0:
        return ("Waxing Gibbous", "WAX GIBB")
    if e <= 187.0:
        return ("Full Moon", "FULL MOON")
    if e < 263.0:
        return ("Waning Gibbous", "WAN GIBB")
    if e <= 277.0:
        return ("Last Quarter", "LAST QTR")
    return ("Waning Crescent", "WAN CRES")


def moon_phase_info(d_int, day_frac, lat_deg, lon_deg):
    """Compute Moon phase, illumination, age, and local Hong Kong sky position."""
    mpos = moon_position(d_int, day_frac)
    spos = sun_position(d_int, day_frac)

    elong_deg = normalize_deg(mpos["lon_deg"] - spos["lon_deg"])
    phase_fraction = elong_deg / 360.0
    illumination = 0.5 * (1.0 - math.cos(math.radians(elong_deg)))
    illumination_pct = int(round(illumination * 100.0))
    age_days = phase_fraction * _SYNODIC_MONTH_DAYS
    waxing = elong_deg < 180.0
    phase_name, short_name = _phase_names(elong_deg)

    lst = lst_deg(d_int, day_frac, lon_deg)
    alt_geo, az_deg = equatorial_to_horizontal(mpos["ra_deg"], mpos["dec_deg"], lst, lat_deg)
    # Approximate horizontal parallax correction for topocentric lunar altitude
    alt_deg = alt_geo - 0.95 * math.cos(math.radians(alt_geo))

    days_to_full = ((180.0 - elong_deg) % 360.0) / 360.0 * _SYNODIC_MONTH_DAYS
    days_to_new = ((360.0 - elong_deg) % 360.0) / 360.0 * _SYNODIC_MONTH_DAYS

    return {
        "lon_deg": mpos["lon_deg"],
        "lat_deg": mpos["lat_deg"],
        "ra_deg": mpos["ra_deg"],
        "dec_deg": mpos["dec_deg"],
        "elong_deg": elong_deg,
        "phase_fraction": phase_fraction,
        "illumination": illumination,
        "illumination_pct": illumination_pct,
        "age_days": age_days,
        "waxing": waxing,
        "phase_name": phase_name,
        "short_name": short_name,
        "alt_deg": alt_deg,
        "az_deg": az_deg,
        "compass": azimuth_to_compass(az_deg),
        "is_up": alt_deg > 0.0,
        "days_to_full": days_to_full,
        "days_to_new": days_to_new,
    }
