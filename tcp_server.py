from pymodbus.server import StartTcpServer
from pymodbus.datastore import ModbusSlaveContext, ModbusServerContext
from pymodbus.datastore import ModbusSequentialDataBlock
from sogcog.config import get_config

# Create Modbus data store
store = ModbusSlaveContext(
    hr=ModbusSequentialDataBlock(0, [0]*120)  # Registers 0–110
)
context = ModbusServerContext(slaves=store, single=True)

# Start the server with configurable bind address/port
_cfg = get_config()
StartTcpServer(context=context, address=(_cfg["SERVER_HOST"], _cfg["SERVER_PORT"]))
#This program is running fine and starting the TCP server
