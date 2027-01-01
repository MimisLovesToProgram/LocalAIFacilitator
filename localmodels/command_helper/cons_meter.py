# The script that runs on the compute node,
# starts measuring energy consumption with Zeus,
# waits for the signal to stop measuring (waiting for stdin)
# and prints the result (going to stdout, where we will collect it from)

# This file is not ran directly, but read and passed as an argument to python -c

import json, sys
from zeus.monitor import ZeusMonitor

NOT_AVAILABLE = "not available"

monitor = ZeusMonitor()
monitor.begin_window("run")
print("READY", flush=True)

sys.stdin.readline()  # wait for the login node
m = monitor.end_window("run")

readings = {
    "gpu": m.gpu_energy,
    "cpu": m.cpu_energy,
    "dram": m.dram_energy,
}

# Get the time and sum up each component over all devices (joules).
result = {"time": m.time}
result.update( { key: sum(value.values()) if value else NOT_AVAILABLE for key, value in readings.items() } )

print("RESULT " + json.dumps(result), flush=True)
