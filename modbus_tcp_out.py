import serial
import struct
import threading
import logging
from flask import Flask, render_template
from flask_socketio import SocketIO
from pymodbus.client import ModbusTcpClient

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flask app setup
app = Flask(__name__, static_url_path='/static', static_folder='static')
socketio = SocketIO(app)

# Serial port setup
try:
    ser = serial.Serial('COM4', 4800, timeout=1)
    logger.info("✅ Serial port COM4 opened successfully.")
except serial.SerialException as e:
    logger.error(f"❌ Serial port error: {e}")
    ser = None

# Modbus TCP client setup
modbus_client = ModbusTcpClient('127.0.0.1', port=502)
if modbus_client.connect():
    logger.info("✅ Connected to Modbus TCP server at 127.0.0.1:502")
else:
    logger.error("❌ Failed to connect to Modbus TCP server.")

# Data store
data_store = {'time': '--', 'date': '--', 'cog': 0.0, 'sog_knots': 0.0}
prev_data = {}

@app.route('/')
def index():
    return render_template('index.html')

def float_to_regs(value):
    """Convert float to two 16-bit Modbus registers (IEEE 754)"""
    packed = struct.pack('>f', value)
    high, low = struct.unpack('>HH', packed)
    return [high, low]

def parse_rmc(parts):
    time_raw = parts[1]
    date_raw = parts[9]
    time_fmt = f"{time_raw[0:2]}:{time_raw[2:4]}:{time_raw[4:6]}" if time_raw and len(time_raw) >= 6 else "--"
    date_fmt = f"{date_raw[0:2]}-{date_raw[2:4]}-20{date_raw[4:6]}" if date_raw and len(date_raw) == 6 else "--"
    year_val = int(f"20{date_raw[4:6]}") if date_raw and len(date_raw) == 6 else 0
    return time_fmt, date_fmt, year_val

def parse_vtg(parts):
    try:
        cog = float(parts[1]) if parts[1] else 0.0
        sog_knots = float(parts[5]) if parts[5] else 0.0
    except ValueError:
        cog, sog_knots = 0.0, 0.0
    return cog, sog_knots

def read_serial():
    global prev_data
    year_val = 0
    while True:
        try:
            if ser:
                line = ser.readline().decode('ascii', errors='replace').strip()
                if line.startswith('$GPRMC'):
                    parts = line.split(',')
                    time_fmt, date_fmt, year_val = parse_rmc(parts)
                    data_store['time'] = time_fmt
                    data_store['date'] = date_fmt
                elif line.startswith('$GPVTG'):
                    parts = line.split(',')
                    cog, sog_knots = parse_vtg(parts)
                    data_store['cog'] = cog
                    data_store['sog_knots'] = sog_knots

                if data_store != prev_data:
                    socketio.emit('gps_data', data_store)
                    prev_data = data_store.copy()

                    cog_regs = float_to_regs(data_store['cog'])       # 100–101
                    sog_regs = float_to_regs(data_store['sog_knots']) # 102–103

                    # Extract time and date components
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

                        logger.info(f"📡 Modbus Write: COG={data_store['cog']}, SOG={data_store['sog_knots']}, Time={data_store['time']}, Date={data_store['date']}")
                    else:
                        logger.warning("⚠️ Modbus socket not open. Skipping write.")
        except Exception as e:
            logger.error(f"❌ Error parsing: {e}")

@socketio.on('connect')
def on_connect():
    logger.info("🌐 Web client connected.")

if __name__ == '__main__':
    try:
        threading.Thread(target=read_serial, daemon=True).start()
        socketio.run(app, host='0.0.0.0', port=5000)
    except KeyboardInterrupt:
        logger.info("🛑 Shutting down...")
    finally:
        if ser:
            ser.close()
        modbus_client.close()
#Need to check this code with actual GPS