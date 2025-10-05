# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

Project overview
- Purpose: Read GPS NMEA ($GPRMC, $GPVTG) from a serial port, display key fields (time, date, COG, SOG) in a browser via Flask-SocketIO, and optionally write COG/SOG/time/date into a Modbus TCP server’s holding registers.
- Language: Python 3
- Entry points: gps_server.py, modbus_tcp_out.py, tcp_server.py, dummy_gps.py
- UI: Flask templates/templates/index.html with static assets in static/

Common commands (PowerShell on Windows)
- Create and activate a virtual environment, then install dependencies:
  ```powershell
  py -3 -m venv .venv
  .\.venv\Scripts\Activate.ps1
  python -m pip install --upgrade pip
  pip install -r requirements.txt
  ```

- Run the GPS + Web UI (reads serial COM4, serves UI on http://localhost:5000):
  ```powershell
  python gps_server.py
  ```

- Start the Modbus TCP server (listens on 0.0.0.0:502; holding registers 0..119):
  ```powershell
  python tcp_server.py
  ```

- End-to-end with simulated GPS to Modbus + UI:
  1) In one terminal, start the Modbus TCP server:
     ```powershell
     python tcp_server.py
     ```
  2) In another terminal, start the simulator that writes to Modbus and emits UI updates:
     ```powershell
     python dummy_gps.py
     ```
  3) Open http://localhost:5000 in a browser to see live updates.

- End-to-end with real GPS (serial COM4) to Modbus + UI:
  1) In one terminal, start the Modbus TCP server:
     ```powershell
     python tcp_server.py
     ```
  2) In another terminal, start the serial-to-Modbus bridge and UI server:
     ```powershell
     python modbus_tcp_out.py
     ```
  3) Open http://localhost:5000.

- Linting and tests: This repository does not include a configured linter or test suite at this time.

High-level architecture
- Data flow (serial → UI):
  - gps_server.py
    - Opens serial port COM4 at 4800 baud (pyserial)
    - Parses $GPRMC for time/date, and $GPVTG for COG/SOG
    - Updates a process-level data_store dict
    - Emits ‘gps_data’ events via Flask-SocketIO to the browser
    - UI (templates/index.html) listens on ‘gps_data’ and updates DOM

- Data flow (serial/simulated → Modbus → UI):
  - tcp_server.py
    - Pymodbus StartTcpServer with a ModbusSlaveContext (hr: 0..119)
  - modbus_tcp_out.py
    - Reads COM4 → parses RMC/VTG → maintains data_store
    - Converts float values to two 16-bit registers (IEEE-754 big endian)
      - COG → HR[100..101]
      - SOG (knots) → HR[102..103]
      - Time/date components → HR[104]=hour, 105=minute, 106=second, 107=day, 108=month, 109=year
    - Writes to a ModbusTcpClient at 127.0.0.1:502
    - Emits ‘gps_data’ via Flask-SocketIO to the browser
  - dummy_gps.py
    - Simulates COG/SOG and current time/date
    - Writes same register mapping to the Modbus server and emits UI updates

- Web UI (templates/index.html):
  - Uses Flask’s static routing for CSS/images
  - Includes inline scripts that call io() to subscribe to ‘gps_data’
  - Displays DATE, TIME, COG, SOG values

Key files and roles
- gps_server.py: Serial NMEA → SocketIO → Browser UI (no Modbus writes)
- modbus_tcp_out.py: Serial NMEA → SocketIO + Modbus client writes (register map starting at 100)
- dummy_gps.py: Simulated data → SocketIO + Modbus client writes (same register map)
- tcp_server.py: Modbus TCP server with HR[0..119]
- templates/index.html and static/index_html.css: UI layout and styles
- requirements.txt: Flask, Flask-SocketIO, pyserial, pymodbus

Operational notes for Warp
- Serial port: COM4 and baud 4800 are hard-coded in gps_server.py and modbus_tcp_out.py. Change as needed for your environment.
- Ports:
  - Flask-SocketIO serves on 0.0.0.0:5000 by default (both gps_server.py and modbus_tcp_out.py)
  - Modbus server listens on 0.0.0.0:502 (tcp_server.py)
- Browser assets:
  - index.html references /static/js/socket.io.min.js. If the Socket.IO client is not present under static/js, use a CDN or adjust the reference per Flask-SocketIO docs.
- UI fields:
  - gps_server.py emits time, date, COG, SOG in knots and km/h; modbus_tcp_out.py emits time, date, COG, SOG in knots only.
- No CLAUDE, Cursor, or Copilot rules were found, and there is no README.md at the time of writing.
