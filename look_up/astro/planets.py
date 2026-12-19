"""Heliocentric and geocentric planetary ephemeris (JPL Standish 1992).

Pure Python (runs unchanged on CPython and MicroPython).
Uses Standish (1992) Table 2a Keplerian elements (with b, c, s, f outer-planet
perturbation terms) valid from 3000 BC to 3000 AD, accurate to a few arcminutes
for visual planet finding and heliocentric plotting.
"""

import math

from look_up.astro.coords import (
    angular_separation_deg,
    azimuth_to_compass,
    ecliptic_xyz_to_equatorial,
    equatorial_to_horizontal,
    normalize_deg,
    normalize_signed_deg,
)
from look_up.astro.sun import sun_position
from look_up.astro.time_math import lst_deg, obliquity_deg

# Tuple fields:
# (a0, a_dot, e0, e_dot, I0, I_dot, L0, L_dot, wbar0, wbar_dot, Omega0, Omega_dot, b, c, s, f)
_PLANET_ELEMENTS = {
    "mercury": (
        0.38709843, 0.00000000,
        0.20563661, 0.00002123,
        7.00559432, -0.00590158,
        252.25166724, 149472.67486623,
        77.45771895, 0.15940013,
        48.33961819, -0.12214182,
        0.0, 0.0, 0.0, 0.0,
    ),
    "venus": (
        0.72332102, -0.00000026,
        0.00676399, -0.00005107,
        3.39777545, 0.00043494,
        181.97970850, 58517.81560260,
        131.76755713, 0.05679648,
        76.67261496, -0.27274174,
        0.0, 0.0, 0.0, 0.0,
    ),
    "earth": (
        1.00000018, -0.00000003,
        0.01673163, -0.00003661,
        -0.00054346, -0.01337178,
        100.46691572, 35999.37306329,
        102.93005885, 0.31795260,
        -5.11260389, -0.24123856,
        0.0, 0.0, 0.0, 0.0,
    ),
    "mars": (
        1.52371243, 0.00000097,
        0.09336511, 0.00009149,
        1.85181869, -0.00724757,
        -4.56813164, 19140.29934243,
        -23.91744784, 0.45223625,
        49.71320984, -0.26852431,
        0.0, 0.0, 0.0, 0.0,
    ),
    "jupiter": (
        5.20248019, -0.00002864,
        0.04853590, 0.00018026,
        1.29861416, -0.00322699,
        34.33479152, 3034.90371757,
        14.27495244, 0.18199196,
        100.29282654, 0.13024619,
        -0.00012452, 0.06064060, -0.35635438, 38.35125000,
    ),
    "saturn": (
        9.54149883, -0.00003065,
        0.05550825, -0.00032044,
        2.49424102, 0.00451969,
        50.07571329, 1222.11494724,
        92.86136063, 0.54179478,
        113.63998702, -0.25015002,
        0.00025899, -0.13434469, 0.87320147, 38.35125000,
    ),
    "uranus": (
        19.18797948, -0.00020455,
        0.04685740, -0.00001550,
        0.77298127, -0.00180155,
        314.20276625, 428.49512595,
        172.43404441, 0.09266985,
        73.96250215, 0.05739699,
        0.00058331, -0.97731848, 0.17689245, 7.67025000,
    ),
    "neptune": (
        30.06952752, 0.00006447,
        0.00895439, 0.00000818,
        1.77005520, 0.00022400,
        304.22289287, 218.46515314,
        46.68158724, 0.01009938,
        131.78635853, -0.00606302,
        -0.00041348, 0.68346318, -0.10162547, 7.67025000,
    ),
}

PLANET_ORDER = (
    "mercury",
    "venus",
    "earth",
    "mars",
    "jupiter",
    "saturn",
    "uranus",
    "neptune",
)

PLANET_META = {
    "mercury": {"name": "Mercury", "code": "Me", "short": "MERC", "naked_eye": True, "is_giant": False, "has_rings": False},
    "venus":   {"name": "Venus",   "code": "V",  "short": "VENUS", "naked_eye": True, "is_giant": False, "has_rings": False},
    "earth":   {"name": "Earth",   "code": "E",  "short": "EARTH", "naked_eye": False, "is_giant": False, "has_rings": False},
    "mars":    {"name": "Mars",    "code": "Ma", "short": "MARS", "naked_eye": True, "is_giant": False, "has_rings": False},
    "jupiter": {"name": "Jupiter", "code": "J",  "short": "JUPIT", "naked_eye": True, "is_giant": True, "has_rings": False},
    "saturn":  {"name": "Saturn",  "code": "S",  "short": "SATRN", "naked_eye": True, "is_giant": True, "has_rings": True},
    "uranus":  {"name": "Uranus",  "code": "U",  "short": "URAN", "naked_eye": False, "is_giant": True, "has_rings": False},
    "neptune": {"name": "Neptune", "code": "N",  "short": "NEPT", "naked_eye": False, "is_giant": True, "has_rings": False},
}


def _solve_kepler(m_rad, ecc):
    """Solve M = E - e * sin(E) for eccentric anomaly E in radians."""
    e_anom = m_rad + ecc * math.sin(m_rad)
    for _ in range(6):
        f_val = e_anom - ecc * math.sin(e_anom) - m_rad
        f_prime = 1.0 - ecc * math.cos(e_anom)
        delta = f_val / f_prime
        e_anom -= delta
        if abs(delta) < 1e-7:
            break
    return e_anom


def _visual_magnitude(key, r_au, delta_au, phase_deg):
    """Approximate visual apparent magnitude (Mallama / Almanac phase curves)."""
    base = 5.0 * math.log10(max(0.01, r_au * delta_au))
    a = phase_deg
    if key == "mercury":
        return -0.60 + base + 0.0498 * a - 0.000488 * a * a + 3.02e-6 * a * a * a
    if key == "venus":
        return -4.40 + base + 0.0009 * a + 0.000239 * a * a - 6.5e-7 * a * a * a
    if key == "mars":
        return -1.52 + base + 0.016 * a
    if key == "jupiter":
        return -9.40 + base + 0.005 * a
    if key == "saturn":
        return -8.88 + base + 0.044 * a
    if key == "uranus":
        return -7.19 + base
    if key == "neptune":
        return -6.87 + base
    return 0.0


def compute_heliocentric(planet_key, d_int, day_frac):
    """Compute J2000 heliocentric ecliptic position (AU) for a planet."""
    key = str(planet_key).lower()
    el = _PLANET_ELEMENTS[key]
    a0, a_dot, e0, e_dot, i0, i_dot, l0, l_dot, w0, w_dot, o0, o_dot, b, c, s, f = el

    t = (float(d_int) + day_frac) / 36525.0
    a = a0 + a_dot * t
    ecc = e0 + e_dot * t
    inc = i0 + i_dot * t
    wbar = w0 + w_dot * t
    omega = o0 + o_dot * t

    # Keep mean longitude bounded cleanly for 32-bit float accuracy
    l_deg = normalize_deg(l0 + l_dot * t)
    m_deg = normalize_signed_deg(l_deg - wbar)
    if b != 0.0 or c != 0.0 or s != 0.0:
        ft = math.radians(f * t)
        m_deg = normalize_signed_deg(m_deg + b * t * t + c * math.cos(ft) + s * math.sin(ft))

    w_deg = wbar - omega
    e_anom = _solve_kepler(math.radians(m_deg), ecc)

    xp = a * (math.cos(e_anom) - ecc)
    yp = a * math.sqrt(1.0 - ecc * ecc) * math.sin(e_anom)

    wr = math.radians(w_deg)
    orr = math.radians(omega)
    ir = math.radians(inc)

    cos_w = math.cos(wr)
    sin_w = math.sin(wr)
    cos_o = math.cos(orr)
    sin_o = math.sin(orr)
    cos_i = math.cos(ir)
    sin_i = math.sin(ir)

    x = (cos_w * cos_o - sin_w * sin_o * cos_i) * xp + (-sin_w * cos_o - cos_w * sin_o * cos_i) * yp
    y = (cos_w * sin_o + sin_w * cos_o * cos_i) * xp + (-sin_w * sin_o + cos_w * cos_o * cos_i) * yp
    z = (sin_w * sin_i) * xp + (cos_w * sin_i) * yp

    dist = math.sqrt(x * x + y * y + z * z)
    helio_lon = normalize_deg(math.degrees(math.atan2(y, x)))
    helio_lat = math.degrees(math.atan2(z, math.sqrt(x * x + y * y)))
    return {
        "x": x,
        "y": y,
        "z": z,
        "helio_lon_deg": helio_lon,
        "helio_lat_deg": helio_lat,
        "helio_dist_au": dist,
    }


def compute_all_planets(d_int, day_frac, lat_deg, lon_deg):
    """Compute heliocentric + local geocentric data for all 8 planets."""
    d = float(d_int) + day_frac
    t = d / 36525.0
    obl = obliquity_deg(d)
    lst = lst_deg(d_int, day_frac, lon_deg)
    sun = sun_position(d_int, day_frac)

    # First-order general precession in ecliptic longitude from J2000 to date
    prec_rad = math.radians(1.396971278 * t)
    cos_p = math.cos(prec_rad)
    sin_p = math.sin(prec_rad)

    earth_h = compute_heliocentric("earth", d_int, day_frac)
    ex, ey, ez = earth_h["x"], earth_h["y"], earth_h["z"]

    results = []
    for key in PLANET_ORDER:
        meta = PLANET_META[key]
        hp = earth_h if key == "earth" else compute_heliocentric(key, d_int, day_frac)
        entry = {
            "key": key,
            "name": meta["name"],
            "code": meta["code"],
            "short": meta["short"],
            "naked_eye": meta["naked_eye"],
            "is_giant": meta["is_giant"],
            "has_rings": meta["has_rings"],
            "x": hp["x"],
            "y": hp["y"],
            "z": hp["z"],
            "helio_lon_deg": hp["helio_lon_deg"],
            "helio_lat_deg": hp["helio_lat_deg"],
            "helio_dist_au": hp["helio_dist_au"],
        }

        if key == "earth":
            entry["geo_dist_au"] = 0.0
            entry["ra_deg"] = None
            entry["dec_deg"] = None
            entry["alt_deg"] = None
            entry["az_deg"] = None
            entry["compass"] = ""
            entry["elong_deg"] = None
            entry["elong_side"] = ""
            entry["magnitude"] = None
            results.append(entry)
            continue

        # Geocentric J2000 ecliptic vector
        dx = hp["x"] - ex
        dy = hp["y"] - ey
        dz = hp["z"] - ez
        delta = math.sqrt(dx * dx + dy * dy + dz * dz)

        # Rotate ecliptic longitude for precession of equinox to date
        dx_d = dx * cos_p - dy * sin_p
        dy_d = dx * sin_p + dy * cos_p
        dz_d = dz
        geo_lon = normalize_deg(math.degrees(math.atan2(dy_d, dx_d)))

        ra_deg, dec_deg, _ = ecliptic_xyz_to_equatorial(dx_d, dy_d, dz_d, obl)
        alt_deg, az_deg = equatorial_to_horizontal(ra_deg, dec_deg, lst, lat_deg)

        elong_deg = angular_separation_deg(ra_deg, dec_deg, sun["ra_deg"], sun["dec_deg"])
        elong_diff = normalize_signed_deg(geo_lon - sun["lon_deg"])
        elong_side = "E" if elong_diff >= 0.0 else "W"

        # Phase angle at planet using law of cosines (Sun - Planet - Earth triangle)
        r_au = hp["helio_dist_au"]
        rs_au = sun["dist_au"]
        cos_phase = (r_au * r_au + delta * delta - rs_au * rs_au) / (2.0 * r_au * delta)
        if cos_phase > 1.0:
            cos_phase = 1.0
        elif cos_phase < -1.0:
            cos_phase = -1.0
        phase_deg = math.degrees(math.acos(cos_phase))
        mag = _visual_magnitude(key, r_au, delta, phase_deg)

        entry["geo_dist_au"] = delta
        entry["geo_lon_deg"] = geo_lon
        entry["ra_deg"] = ra_deg
        entry["dec_deg"] = dec_deg
        entry["alt_deg"] = alt_deg
        entry["az_deg"] = az_deg
        entry["compass"] = azimuth_to_compass(az_deg)
        entry["elong_deg"] = elong_deg
        entry["elong_side"] = elong_side
        entry["magnitude"] = mag
        results.append(entry)

    return results
