"""Coordinate transforms and angular helpers.

Pure Python (runs unchanged on CPython and MicroPython).
"""

import math

_COMPASS_8 = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
_COMPASS_16 = (
    "N", "NNE", "NE", "ENE",
    "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW",
    "W", "WNW", "NW", "NNW",
)


def normalize_deg(deg):
    """Normalize an angle in degrees to [0, 360)."""
    return float(deg) % 360.0


def normalize_signed_deg(deg):
    """Normalize an angle in degrees to [-180, 180)."""
    return (float(deg) + 180.0) % 360.0 - 180.0


def ecliptic_to_equatorial(lon_deg, lat_deg, obl_deg):
    """Convert ecliptic (lon, lat) in degrees to equatorial (ra, dec) in degrees."""
    lam = math.radians(lon_deg)
    bet = math.radians(lat_deg)
    eps = math.radians(obl_deg)

    sin_bet = math.sin(bet)
    cos_bet = math.cos(bet)
    sin_lam = math.sin(lam)
    cos_lam = math.cos(lam)
    sin_eps = math.sin(eps)
    cos_eps = math.cos(eps)

    sin_dec = sin_bet * cos_eps + cos_bet * sin_eps * sin_lam
    if sin_dec > 1.0:
        sin_dec = 1.0
    elif sin_dec < -1.0:
        sin_dec = -1.0
    dec_deg = math.degrees(math.asin(sin_dec))

    y = cos_bet * sin_lam * cos_eps - sin_bet * sin_eps
    x = cos_bet * cos_lam
    ra_deg = normalize_deg(math.degrees(math.atan2(y, x)))
    return (ra_deg, dec_deg)


def ecliptic_xyz_to_equatorial(x, y, z, obl_deg):
    """Convert Cartesian ecliptic (x, y, z) to equatorial (ra_deg, dec_deg, dist)."""
    eps = math.radians(obl_deg)
    cos_eps = math.cos(eps)
    sin_eps = math.sin(eps)

    xeq = x
    yeq = y * cos_eps - z * sin_eps
    zeq = y * sin_eps + z * cos_eps

    dist = math.sqrt(xeq * xeq + yeq * yeq + zeq * zeq)
    ra_deg = normalize_deg(math.degrees(math.atan2(yeq, xeq)))
    dec_deg = math.degrees(math.atan2(zeq, math.sqrt(xeq * xeq + yeq * yeq)))
    return (ra_deg, dec_deg, dist)


def equatorial_to_horizontal(ra_deg, dec_deg, lst_deg_val, lat_deg):
    """Convert equatorial (ra, dec) to local horizontal (alt, az) in degrees.

    Azimuth convention: 0=North, 90=East, 180=South, 270=West.
    """
    ha = math.radians(normalize_signed_deg(lst_deg_val - ra_deg))
    dec = math.radians(dec_deg)
    lat = math.radians(lat_deg)

    sin_dec = math.sin(dec)
    cos_dec = math.cos(dec)
    sin_lat = math.sin(lat)
    cos_lat = math.cos(lat)
    cos_ha = math.cos(ha)
    sin_ha = math.sin(ha)

    sin_alt = sin_dec * sin_lat + cos_dec * cos_lat * cos_ha
    if sin_alt > 1.0:
        sin_alt = 1.0
    elif sin_alt < -1.0:
        sin_alt = -1.0
    alt_deg = math.degrees(math.asin(sin_alt))

    # Standard N=0, E=90, S=180, W=270 azimuth
    y = -sin_ha * cos_dec
    x = sin_dec * cos_lat - cos_dec * sin_lat * cos_ha
    az_deg = normalize_deg(math.degrees(math.atan2(y, x)))
    return (alt_deg, az_deg)


def azimuth_to_compass(az_deg, points=8):
    """Map an azimuth in degrees (0=N, 90=E) to a compass label."""
    az = normalize_deg(az_deg)
    if int(points) == 16:
        idx = int((az + 11.25) / 22.5) % 16
        return _COMPASS_16[idx]
    idx = int((az + 22.5) / 45.0) % 8
    return _COMPASS_8[idx]


def angular_separation_deg(ra1, dec1, ra2, dec2):
    """Great-circle angular separation in degrees using the haversine formula."""
    d_ra = math.radians(ra2 - ra1)
    d_dec = math.radians(dec2 - dec1)
    r_dec1 = math.radians(dec1)
    r_dec2 = math.radians(dec2)

    s_dec = math.sin(d_dec * 0.5)
    s_ra = math.sin(d_ra * 0.5)
    h = s_dec * s_dec + math.cos(r_dec1) * math.cos(r_dec2) * s_ra * s_ra
    if h > 1.0:
        h = 1.0
    elif h < 0.0:
        h = 0.0
    return math.degrees(2.0 * math.asin(math.sqrt(h)))
