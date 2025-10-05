import math
import struct

import pytest

from sogcog.nmea import parse_rmc, parse_rmc_with_year, parse_vtg, parse_vtg_basic
from sogcog.modbus_utils import float_to_regs


def test_parse_rmc_and_with_year():
    # Example: $GPRMC,123519,A,....,230394,...
    rmc = "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A"
    parts = rmc.split(',')
    time_fmt, date_fmt = parse_rmc(parts)
    assert time_fmt == "12:35:19"
    # Project convention: 20YY, so 94 -> 2094
    assert date_fmt == "23-03-2094"

    time_fmt2, date_fmt2, year_val = parse_rmc_with_year(parts)
    assert (time_fmt2, date_fmt2) == (time_fmt, date_fmt)
    assert year_val == 2094


def test_parse_vtg_and_basic():
    # Example VTG: $GPVTG,054.7,T,034.4,M,005.5,N,010.2,K*48
    vtg = "$GPVTG,054.7,T,034.4,M,005.5,N,010.2,K*48"
    parts = vtg.split(',')
    cog, sog_knots, sog_kmph = parse_vtg(parts)
    assert pytest.approx(cog, rel=1e-6) == 54.7
    assert pytest.approx(sog_knots, rel=1e-6) == 5.5
    assert pytest.approx(sog_kmph, rel=1e-6) == 10.2

    cog2, sog_knots2 = parse_vtg_basic(parts)
    assert pytest.approx(cog2, rel=1e-6) == 54.7
    assert pytest.approx(sog_knots2, rel=1e-6) == 5.5


def regs_to_float(regs):
    """Helper for test: convert two 16-bit regs back to float (big-endian)."""
    high, low = regs
    packed = struct.pack('>HH', high, low)
    return struct.unpack('>f', packed)[0]


def test_float_to_regs_roundtrip():
    for value in [0.0, 1.0, -1.0, 123.128, 333.189, math.pi, 1e-3, 1e3]:
        regs = float_to_regs(value)
        assert isinstance(regs, list) and len(regs) == 2
        back = regs_to_float(regs)
        assert pytest.approx(back, rel=1e-6, abs=1e-6) == value
