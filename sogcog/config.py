import os

try:
    # Load variables from a local .env file if present
    from dotenv import load_dotenv  # optional dependency
    load_dotenv()
except Exception:
    # If python-dotenv isn't installed, silently proceed; env-only mode still works
    pass


def _as_int(value: str, default: int) -> int:
    try:
        return int(value)
    except Exception:
        return default


def get_config() -> dict:
    """Return runtime configuration sourced from env vars (and .env if available).

    Supported keys (with defaults):
      - COM_PORT (default: 'COM4')
      - BAUD_RATE (default: 4800)
      - MODBUS_HOST (default: '127.0.0.1')
      - MODBUS_PORT (default: 502)
      - SERVER_HOST (default: '0.0.0.0')  # Modbus TCP server bind host
      - SERVER_PORT (default: 502)        # Modbus TCP server bind port
    """
    com_port = os.getenv("COM_PORT", "COM4")
    baud_rate = _as_int(os.getenv("BAUD_RATE", "4800"), 4800)

    modbus_host = os.getenv("MODBUS_HOST", "127.0.0.1")
    modbus_port = _as_int(os.getenv("MODBUS_PORT", "502"), 502)

    server_host = os.getenv("SERVER_HOST", "0.0.0.0")
    server_port = _as_int(os.getenv("SERVER_PORT", "502"), 502)

    return {
        "COM_PORT": com_port,
        "BAUD_RATE": baud_rate,
        "MODBUS_HOST": modbus_host,
        "MODBUS_PORT": modbus_port,
        "SERVER_HOST": server_host,
        "SERVER_PORT": server_port,
    }
