import serial
import threading
from flask import Flask, render_template
from flask_socketio import SocketIO

# Serve static files from 'static' folder
app = Flask(__name__, static_url_path='/static', static_folder='static')
socketio = SocketIO(app)

ser = serial.Serial('COM4', 4800, timeout=1)

data_store = {'time': '--', 'date': '--', 'cog': 0.0, 'sog_knots': 0.0, 'sog_kmph': 0.0}

@app.route('/')
def index():
    return render_template('index.html')

def parse_rmc(parts):
    time_raw = parts[1]
    date_raw = parts[9]
    if time_raw and len(time_raw) >= 6:
        time_fmt = f"{time_raw[0:2]}:{time_raw[2:4]}:{time_raw[4:6]}"
    else:
        time_fmt = "--"
    if date_raw and len(date_raw) == 6:
        date_fmt = f"{date_raw[0:2]}-{date_raw[2:4]}-20{date_raw[4:6]}"
    else:
        date_fmt = "--"
    return time_fmt, date_fmt

def parse_vtg(parts):
    try:
        cog = float(parts[1]) if parts[1] else 0.0
        sog_knots = float(parts[5]) if parts[5] else 0.0
        sog_kmph = float(parts[7]) if parts[7] else 0.0
    except ValueError:
        cog, sog_knots, sog_kmph = 0.0, 0.0, 0.0
    return cog, sog_knots, sog_kmph

def read_serial():
    while True:
        try:
            line = ser.readline().decode('ascii', errors='replace').strip()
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

            socketio.emit('gps_data', data_store)
        except Exception as e:
            print("Error parsing:", e)

@socketio.on('connect')
def on_connect():
    print("Client connected.")

if __name__ == '__main__':
    threading.Thread(target=read_serial, daemon=True).start()
    socketio.run(app, host='0.0.0.0', port=5000)
#This program runs fine with GPS and crome.