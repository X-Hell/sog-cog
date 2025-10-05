def parse_rmc(parts):
    """Return (time_fmt, date_fmt) from an RMC sentence parts array.
    time_fmt: HH:MM:SS or "--"
    date_fmt: DD-MM-20YY or "--" (keeps existing project convention of forcing 20xx)
    """
    time_raw = parts[1] if len(parts) > 1 else ""
    date_raw = parts[9] if len(parts) > 9 else ""
    if time_raw and len(time_raw) >= 6:
        time_fmt = f"{time_raw[0:2]}:{time_raw[2:4]}:{time_raw[4:6]}"
    else:
        time_fmt = "--"
    if date_raw and len(date_raw) == 6:
        date_fmt = f"{date_raw[0:2]}-{date_raw[2:4]}-20{date_raw[4:6]}"
    else:
        date_fmt = "--"
    return time_fmt, date_fmt


def parse_rmc_with_year(parts):
    """Return (time_fmt, date_fmt, year_val) with year as int, using 20YY convention.
    If date is missing, year_val = 0.
    """
    time_fmt, date_fmt = parse_rmc(parts)
    date_raw = parts[9] if len(parts) > 9 else ""
    year_val = int(f"20{date_raw[4:6]}") if date_raw and len(date_raw) == 6 else 0
    return time_fmt, date_fmt, year_val


def parse_vtg(parts):
    """Return (cog, sog_knots, sog_kmph) from a VTG sentence parts array.
    Indices per VTG: [0='$GPVTG', 1=cog, 5=sog_knots, 7=sog_kmph]
    """
    try:
        cog = float(parts[1]) if len(parts) > 1 and parts[1] else 0.0
        sog_knots = float(parts[5]) if len(parts) > 5 and parts[5] else 0.0
        sog_kmph = float(parts[7]) if len(parts) > 7 and parts[7] else 0.0
    except Exception:
        cog, sog_knots, sog_kmph = 0.0, 0.0, 0.0
    return cog, sog_knots, sog_kmph


def parse_vtg_basic(parts):
    """Return (cog, sog_knots) from a VTG parts array.
    Suitable where km/h is not needed.
    """
    try:
        cog = float(parts[1]) if len(parts) > 1 and parts[1] else 0.0
        sog_knots = float(parts[5]) if len(parts) > 5 and parts[5] else 0.0
    except Exception:
        cog, sog_knots = 0.0, 0.0
    return cog, sog_knots
