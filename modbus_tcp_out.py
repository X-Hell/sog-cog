import serial
import threading
import logging
import time
from flask import Flask, render_template
from flask_socketio import SocketIO
from pymodbus.client import ModbusTcpClient
from sogcog.nmea import parse_rmc_with_year, parse_vtg_basic
from sogcog.modbus_utils import float_to_regs
from sogcog.config import get_config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flask app setup
app = Flask(__name__, static_url_path='/static', static_folder='static')
# Use threading mode for portability; allow cross-origin by default for local dev
socketio = SocketIO(app, async_mode='threading', cors_allowed_origins='*')

# Load runtime configuration
_cfg = get_config()

# Serial port setup
try:
    ser = serial.Serial(_cfg['COM_PORT'], _cfg['BAUD_RATE'], timeout=1)
    logger.info("Serial port %s@%s opened", _cfg['COM_PORT'], _cfg['BAUD_RATE'])
except Exception as e:
    logger.warning("Serial unavailable: %s. Running without serial input.", e)
    ser = None

# Modbus TCP client setup
modbus_client = ModbusTcpClient(_cfg['MODBUS_HOST'], port=_cfg['MODBUS_PORT'])
if modbus_client.connect():
    logger.info("Connected to Modbus TCP server at %s:%s", _cfg['MODBUS_HOST'], _cfg['MODBUS_PORT'])
else:
    logger.error("Failed to connect to Modbus TCP server at %s:%s", _cfg['MODBUS_HOST'], _cfg['MODBUS_PORT'])

# Data store
data_store = {'time': '--', 'date': '--', 'cog': 0.0, 'sog_knots': 0.0}
prev_data = {}

@app.route('/')
def index():
    return render_template('index.html')

# New route to serve display.html
@app.route('/display')
def display():
    return render_template('display.html')

def read_serial():
    global prev_data
    year_val = 0
    while True:
        try:
            if ser:
                line = ser.readline().decode('ascii', errors='replace').strip()
                if not line:
                    time.sleep(0.05)
                    continue
                if line.startswith('$GPRMC'):
                    parts = line.split(',')
                    time_fmt, date_fmt, year_val = parse_rmc_with_year(parts)
                    data_store['time'] = time_fmt
                    data_store['date'] = date_fmt
                elif line.startswith('$GPVTG'):
                    parts = line.split(',')
                    cog, sog_knots = parse_vtg_basic(parts)
                    data_store['cog'] = cog
                    data_store['sog_knots'] = sog_knots

            if data_store != prev_data:
                # Prepare display-friendly payload (rounded integers) without changing stored floats
                emit_data = data_store.copy()
                try:
                    emit_data['cog_display'] = int(round(float(emit_data.get('cog', 0.0))))
                except Exception:
                    emit_data['cog_display'] = 0
                try:
                    emit_data['sog_knots_display'] = int(round(float(emit_data.get('sog_knots', 0.0))))
                except Exception:
                    emit_data['sog_knots_display'] = 0

                socketio.emit('gps_data', emit_data)
                prev_data = data_store.copy()

                # Write floats and time/date components to Modbus
                cog_regs = float_to_regs(data_store['cog'])       # 100–101
                sog_regs = float_to_regs(data_store['sog_knots']) # 102–103
                try:
                    hour, minute, second = map(int, data_store['time'].split(':'))
                    day, month, _ = map(int, data_store['date'].split('-'))
                except ValueError:
                    hour = minute = second = day = month = 0

                if modbus_client.is_socket_open():
                    modbus_client.write_registers(100, cog_regs)
                    modbus_client.write_registers(102, sog_regs)
                    modbus_client.write_register(104, hour)
                    modbus_client.write_register(105, minute)
                    modbus_client.write_register(106, second)
                    modbus_client.write_register(107, day)
                    modbus_client.write_register(108, month)
                    modbus_client.write_register(109, year_val)
                    logger.info(
                        "Modbus write OK: COG=%s, SOG=%s, Time=%s, Date=%s",
                        data_store['cog'], data_store['sog_knots'], data_store['time'], data_store['date']
                    )
                else:
                    logger.warning("Modbus socket not open. Skipping write.")
            time.sleep(0.1)
        except Exception as e:
            logger.error("Error in read_serial: %s", e)
            time.sleep(0.2)

@socketio.on('connect')
def on_connect():
    logger.info("Web client connected")

if __name__ == '__main__':
    try:
        threading.Thread(target=read_serial, daemon=True).start()
        socketio.run(app, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        try:
            if ser:
                ser.close()
        finally:
            modbus_client.close()
# End of file
