import struct

def float_to_regs(value: float) -> list:
    """Convert a Python float to two 16-bit Modbus registers (big-endian IEEE 754).
    Returns [high, low].
    """
    packed = struct.pack('>f', float(value))
    high, low = struct.unpack('>HH', packed)
    return [high, low]
