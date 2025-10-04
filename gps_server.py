import serial
import threading
import logging
import time
from flask import Flask, render_template
from flask_socketio import SocketIO
from sogcog.nmea import parse_rmc, parse_vtg
from sogcog.config import get_config

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Serve static files from 'static' folder
app = Flask(__name__, static_url_path='/static', static_folder='static')
# Use threading mode for portability; allow cross-origin by default for local dev
socketio = SocketIO(app, async_mode='threading', cors_allowed_origins='*')

_cfg = get_config()

# Robust serial initialization
try:
    ser = serial.Serial(_cfg['COM_PORT'], _cfg['BAUD_RATE'], timeout=1)
    logger.info("Serial port %s@%s opened", _cfg['COM_PORT'], _cfg['BAUD_RATE'])
except Exception as e:
    logger.warning("Serial unavailable: %s. Running without serial input.", e)
    ser = None

# Shared data store (emitted to clients)
data_store = {
    'time': '--',
    'date': '--',
    'cog': 0.0,
    'sog_knots': 0.0,
    'sog_kmph': 0.0,
}
_prev_data = {}

@app.route('/')
def index():
    return render_template('index.html')

def read_serial():
    global _prev_data
    while True:
        try:
            if ser:
                line = ser.readline().decode('ascii', errors='replace').strip()
                if not line:
                    time.sleep(0.05)
                    continue
                if line.startswith('$GPRMC'):
                    parts = line.split(',')
                    time_fmt, date_fmt = parse_rmc(parts)
                    data_store['time'] = time_fmt
                    data_store['date'] = date_fmt
                elif line.startswith('$GPVTG'):
                    parts = line.split(',')
                    cog, sog_knots, sog_kmph = parse_vtg(parts)
                    data_store['cog'] = cog
                    data_store['sog_knots'] = sog_knots
                    data_store['sog_kmph'] = sog_kmph
            # Emit only on change to reduce noise
            if data_store != _prev_data:
                socketio.emit('gps_data', data_store)
                _prev_data = data_store.copy()
            time.sleep(0.1)
        except Exception as e:
            logger.error("Error in read_serial: %s", e)
            time.sleep(0.2)

@socketio.on('connect')
def on_connect():
    logger.info("Web client connected")

if __name__ == '__main__':
    threading.Thread(target=read_serial, daemon=True).start()
    socketio.run(app, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)
# End of file
