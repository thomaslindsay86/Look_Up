"""Calendar, Julian Day, sidereal time, and 32-bit-float-safe time helpers.

Pure Python (runs unchanged on CPython and MicroPython).
Never stores a full Julian Date (~2.46e6) in a floating-point number so
RP2350 MicroPython 32-bit floats retain sub-arcminute precision.
"""

_J2000_JDN = 2451545


def ymd_to_jdn(year, month, day):
    """Return exact integer Julian Day Number (at 12:00 UT) for a Gregorian date."""
    y = int(year)
    m = int(month)
    d = int(day)
    a = (14 - m) // 12
    y2 = y + 4800 - a
    m2 = m + 12 * a - 3
    return d + (153 * m2 + 2) // 5 + 365 * y2 + y2 // 4 - y2 // 100 + y2 // 400 - 32045


def jdn_to_ymd(jdn):
    """Convert an exact integer Julian Day Number back to Gregorian (year, month, day)."""
    a = int(jdn) + 32044
    b = (4 * a + 3) // 146097
    c = a - (146097 * b) // 4
    d = (4 * c + 3) // 1461
    e = c - (1461 * d) // 4
    m = (5 * e + 2) // 153
    day = e - (153 * m + 2) // 5 + 1
    month = m + 3 - 12 * (m // 10)
    year = 100 * b + d - 4800 + (m // 10)
    return (year, month, day)


def shift_datetime(year, month, day, hour, minute, second, delta_seconds):
    """Shift a (Y, M, D, h, m, s) tuple by delta_seconds using exact integer math."""
    total_sec = int(hour) * 3600 + int(minute) * 60 + int(second) + int(delta_seconds)
    day_delta, sec_of_day = divmod(total_sec, 86400)
    jdn = ymd_to_jdn(year, month, day) + day_delta
    ny, nm, nd = jdn_to_ymd(jdn)
    nh, rem = divmod(sec_of_day, 3600)
    nmin, nsec = divmod(rem, 60)
    return (ny, nm, nd, nh, nmin, nsec)


def days_since_j2000_split(year, month, day, hour=0, minute=0, second=0):
    """Return (d_int, day_frac) relative to J2000.0 (2000-01-01 12:00:00 UT).

    d_int is an exact integer day offset from J2000.0.
    day_frac is the fractional day relative to 12:00 UT, in [-0.5, 0.5).
    """
    d_int = ymd_to_jdn(year, month, day) - _J2000_JDN
    sec_from_noon = (int(hour) - 12) * 3600 + int(minute) * 60 + float(second)
    day_frac = sec_from_noon / 86400.0
    return (d_int, day_frac)


def days_since_j2000(year, month, day, hour=0, minute=0, second=0):
    """Return floating-point days since J2000.0 (2000-01-01 12:00:00 UT)."""
    d_int, day_frac = days_since_j2000_split(year, month, day, hour, minute, second)
    return float(d_int) + day_frac


def linear_angle_deg(c0, rate_per_day, d_int, day_frac):
    """Evaluate (c0 + rate_per_day * (d_int + day_frac)) % 360 safely in float32.

    Splits rate_per_day into integer and fractional parts so intermediate products
    stay small even when |d_int| exceeds 10,000 days.
    """
    di = int(d_int)
    r_int = int(rate_per_day)
    r_frac = rate_per_day - float(r_int)
    part_int = (r_int * (di % 360)) % 360
    part_frac = (r_frac * di) % 360.0
    part_day = rate_per_day * day_frac
    return (c0 + part_int + part_frac + part_day) % 360.0


def gmst_deg(d_int, day_frac):
    """Greenwich Mean Sidereal Time in degrees [0, 360), safe in 32-bit float.

    Drops full 360 * d_int revolutions analytically so precision stays high on Pico 2.
    """
    di = int(d_int)
    t = (float(di) + day_frac) / 36525.0
    theta = (
        280.46061837
        + 0.98564736629 * di
        + 360.98564736629 * day_frac
        + 0.000387933 * t * t
    )
    return theta % 360.0


def lst_deg(d_int, day_frac, lon_deg):
    """Local Sidereal Time in degrees [0, 360) for east-positive longitude."""
    return (gmst_deg(d_int, day_frac) + float(lon_deg)) % 360.0


def obliquity_deg(d):
    """Mean obliquity of the ecliptic in degrees for days d since J2000.0."""
    t = float(d) / 36525.0
    return 23.4392911 - 0.013004167 * t
