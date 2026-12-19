"""Solar position, twilight state, and local sunrise/sunset events.

Pure Python (runs unchanged on CPython and MicroPython).
Accuracy: ~0.01 deg solar position, ~1-2 min rise/set times for Hong Kong.
"""

import math

from look_up.astro.coords import (
    azimuth_to_compass,
    ecliptic_to_equatorial,
    equatorial_to_horizontal,
    normalize_deg,
    normalize_signed_deg,
)
from look_up.astro.time_math import (
    linear_angle_deg,
    lst_deg,
    obliquity_deg,
    ymd_to_jdn,
)

_J2000_JDN = 2451545
_SIDEREAL_PER_SOLAR = 1.00273790935


def sun_position(d_int, day_frac):
    """Compute geocentric solar ecliptic/equatorial position and distance (AU)."""
    d = float(d_int) + day_frac
    g_deg = linear_angle_deg(357.5291, 0.98560028, d_int, day_frac)
    q_deg = linear_angle_deg(280.459, 0.98564736, d_int, day_frac)
    g_rad = math.radians(g_deg)

    lon_deg = normalize_deg(
        q_deg + 1.91466647 * math.sin(g_rad) + 0.01999464 * math.sin(2.0 * g_rad)
    )
    dist_au = (
        1.00014061
        - 0.01670861 * math.cos(g_rad)
        - 0.00013958 * math.cos(2.0 * g_rad)
    )
    obl = obliquity_deg(d)
    ra_deg, dec_deg = ecliptic_to_equatorial(lon_deg, 0.0, obl)
    return {
        "lon_deg": lon_deg,
        "ra_deg": ra_deg,
        "dec_deg": dec_deg,
        "dist_au": dist_au,
    }


def _twilight_label(alt_deg):
    if alt_deg >= -0.833:
        return "DAY"
    if alt_deg >= -6.0:
        return "CIVIL"
    if alt_deg >= -12.0:
        return "NAUTICAL"
    if alt_deg >= -18.0:
        return "ASTRO"
    return "NIGHT"


def sun_horizontal(d_int, day_frac, lat_deg, lon_deg):
    """Compute solar position plus local altitude/azimuth and twilight state."""
    pos = sun_position(d_int, day_frac)
    lst = lst_deg(d_int, day_frac, lon_deg)
    alt_deg, az_deg = equatorial_to_horizontal(pos["ra_deg"], pos["dec_deg"], lst, lat_deg)
    pos["alt_deg"] = alt_deg
    pos["az_deg"] = az_deg
    pos["compass"] = azimuth_to_compass(az_deg)
    pos["is_night"] = alt_deg < -6.0
    pos["twilight"] = _twilight_label(alt_deg)
    return pos


def _ut_hours_to_frac(ut_hours):
    return (ut_hours - 12.0) / 24.0


def _solve_sun_event_ut_hours(d_int, lat_deg, lon_deg, ut_transit, target_alt_deg, is_rise):
    """Iteratively solve UT hour (relative to d_int 00:00 UT) for a solar altitude event."""
    lat_rad = math.radians(lat_deg)
    sin_lat = math.sin(lat_rad)
    cos_lat = math.cos(lat_rad)
    sin_alt0 = math.sin(math.radians(target_alt_deg))

    # Initial hour angle at transit
    pos = sun_position(d_int, _ut_hours_to_frac(ut_transit))
    dec_rad = math.radians(pos["dec_deg"])
    cos_h = (sin_alt0 - sin_lat * math.sin(dec_rad)) / (cos_lat * math.cos(dec_rad))
    if cos_h > 1.0 or cos_h < -1.0:
        return None
    h_deg = math.degrees(math.acos(cos_h))

    ut_h = ut_transit - h_deg / 15.0 if is_rise else ut_transit + h_deg / 15.0
    for _ in range(3):
        frac = _ut_hours_to_frac(ut_h)
        pos = sun_position(d_int, frac)
        dec_rad = math.radians(pos["dec_deg"])
        cos_h = (sin_alt0 - sin_lat * math.sin(dec_rad)) / (cos_lat * math.cos(dec_rad))
        if cos_h > 1.0 or cos_h < -1.0:
            return None
        h_deg = math.degrees(math.acos(cos_h))
        target_ha = -h_deg if is_rise else h_deg
        ha_now = normalize_signed_deg(lst_deg(d_int, frac, lon_deg) - pos["ra_deg"])
        err = normalize_signed_deg(ha_now - target_ha)
        ut_h -= err / (15.0 * _SIDEREAL_PER_SOLAR)
    return ut_h


def _ut_hours_to_local_hm(ut_hours, tz_offset_hours):
    if ut_hours is None:
        return None
    local_min = int(round((ut_hours + tz_offset_hours) * 60.0)) % 1440
    return (local_min // 60, local_min % 60)


def sun_events_for_local_date(year, month, day, lat_deg, lon_deg, tz_offset_hours):
    """Compute sunrise/sunset and civil/astronomical twilight for a local calendar date.

    Returns (hour, minute) local-time tuples (or None if circumpolar).
    """
    d_int = ymd_to_jdn(year, month, day) - _J2000_JDN

    # Solve local solar noon in UT hours relative to d_int 00:00 UT
    ut_transit = 12.0 - float(tz_offset_hours)
    for _ in range(3):
        frac = _ut_hours_to_frac(ut_transit)
        pos = sun_position(d_int, frac)
        ha = normalize_signed_deg(lst_deg(d_int, frac, lon_deg) - pos["ra_deg"])
        ut_transit -= ha / (15.0 * _SIDEREAL_PER_SOLAR)

    sunrise_ut = _solve_sun_event_ut_hours(d_int, lat_deg, lon_deg, ut_transit, -0.833, True)
    sunset_ut = _solve_sun_event_ut_hours(d_int, lat_deg, lon_deg, ut_transit, -0.833, False)
    civil_dawn_ut = _solve_sun_event_ut_hours(d_int, lat_deg, lon_deg, ut_transit, -6.0, True)
    civil_dusk_ut = _solve_sun_event_ut_hours(d_int, lat_deg, lon_deg, ut_transit, -6.0, False)
    astro_dawn_ut = _solve_sun_event_ut_hours(d_int, lat_deg, lon_deg, ut_transit, -18.0, True)
    astro_dusk_ut = _solve_sun_event_ut_hours(d_int, lat_deg, lon_deg, ut_transit, -18.0, False)

    return {
        "sunrise": _ut_hours_to_local_hm(sunrise_ut, tz_offset_hours),
        "sunset": _ut_hours_to_local_hm(sunset_ut, tz_offset_hours),
        "civil_dawn": _ut_hours_to_local_hm(civil_dawn_ut, tz_offset_hours),
        "civil_dusk": _ut_hours_to_local_hm(civil_dusk_ut, tz_offset_hours),
        "astro_dawn": _ut_hours_to_local_hm(astro_dawn_ut, tz_offset_hours),
        "astro_dusk": _ut_hours_to_local_hm(astro_dusk_ut, tz_offset_hours),
        "solar_noon": _ut_hours_to_local_hm(ut_transit, tz_offset_hours),
    }
