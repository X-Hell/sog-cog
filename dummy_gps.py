import time
import threading
import logging
from flask import Flask, render_template
from flask_socketio import SocketIO
from pymodbus.client import ModbusTcpClient
from sogcog.modbus_utils import float_to_regs
from sogcog.config import get_config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flask app setup
app = Flask(__name__, static_url_path='/static', static_folder='static')
# Use threading mode for portability; allow cross-origin by default for local dev
socketio = SocketIO(app, async_mode='threading', cors_allowed_origins='*')

# Modbus TCP client setup
_cfg = get_config()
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

def simulate_gps_data():
    global prev_data
    while True:
        try:
            # Simulated values (retain decimals for UI testing)
            cog = 123.128
            sog_knots = 333.189

            now = time.localtime()
            hour, minute, second = now.tm_hour, now.tm_min, now.tm_sec
            day, month, year = now.tm_mday, now.tm_mon, now.tm_year  # Full year

            data_store['time'] = f"{hour:02d}:{minute:02d}:{second:02d}"
            data_store['date'] = f"{day:02d}-{month:02d}-{year}"
            data_store['cog'] = cog
            data_store['sog_knots'] = sog_knots

            if data_store != prev_data:
                socketio.emit('gps_data', data_store)
                prev_data = data_store.copy()

                # Convert floats to Modbus registers
                cog_regs = float_to_regs(cog)        # 100–101
                sog_regs = float_to_regs(sog_knots)  # 102–103

                if modbus_client.is_socket_open():
                    modbus_client.write_registers(100, cog_regs)
                    modbus_client.write_registers(102, sog_regs)
                    modbus_client.write_register(104, hour)
                    modbus_client.write_register(105, minute)
                    modbus_client.write_register(106, second)
                    modbus_client.write_register(107, day)
                    modbus_client.write_register(108, month)
                    modbus_client.write_register(109, year)
                    logger.info("Modbus write OK: COG=%s, SOG=%s, Time=%s, Date=%s", cog, sog_knots, data_store['time'], data_store['date'])
                else:
                    logger.warning("Modbus socket not open. Skipping write.")

            time.sleep(2)
        except Exception as e:
            logger.error("Error during simulation: %s", e)

@socketio.on('connect')
def on_connect():
    logger.info("Web client connected")

if __name__ == '__main__':
    try:
        threading.Thread(target=simulate_gps_data, daemon=True).start()
        socketio.run(app, host='0.0.0.0', port=5000, allow_unsafe_werkzeug=True)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
    finally:
        modbus_client.close()
# End of file
