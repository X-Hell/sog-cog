from pymodbus.server.sync import StartTcpServer
from pymodbus.datastore import ModbusSlaveContext, ModbusServerContext
from pymodbus.datastore import ModbusSequentialDataBlock

# Create Modbus data store
store = ModbusSlaveContext(
    hr=ModbusSequentialDataBlock(0, [0]*120)  # Registers 0–110
)
context = ModbusServerContext(slaves=store, single=True)

# Start the server
StartTcpServer(context, address=("0.0.0.0", 502))
#This program is running fine and starting the TCP server