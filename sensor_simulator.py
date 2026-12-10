"""
Rideau Canal Skateway - IoT Sensor Simulator
Simulates 3 sensors (Dow's Lake, Fifth Avenue, NAC) sending readings
to Azure IoT Hub every 10 seconds.

Usage:
    python sensor_simulator.py            # send to IoT Hub
    python sensor_simulator.py --dry-run  # print readings only, no Azure needed
"""
import json
import os
import random
import sys
import time
from datetime import datetime, timezone

from azure.iot.device import IoTHubDeviceClient, Message
from dotenv import load_dotenv

load_dotenv()  # reads connection strings from .env

SEND_INTERVAL_SECONDS = 10
DRY_RUN = "--dry-run" in sys.argv

# Location -> name of the .env variable holding its device connection string
DEVICES = {
    "Dow's Lake": "DEVICE_CONN_DOWS_LAKE",
    "Fifth Avenue": "DEVICE_CONN_FIFTH_AVENUE",
    "NAC": "DEVICE_CONN_NAC",
}

# Starting conditions per location. They differ on purpose so the dashboard
# shows a mix of Safe (Dow's Lake), Caution (Fifth Avenue) and Unsafe (NAC).
state = {
    "Dow's Lake":   {"ice": 33.0, "surface": -5.0, "snow": 2.0, "external": -9.0},
    "Fifth Avenue": {"ice": 28.0, "surface": -1.5, "snow": 4.0, "external": -6.0},
    "NAC":          {"ice": 25.0, "surface": -0.5, "snow": 6.0, "external": -3.0},
}


def drift(value, step, low, high):
    """Move a value by a small random step, kept inside a realistic range.
    This makes readings change gradually (smoother charts) instead of jumping."""
    new_value = value + random.uniform(-step, step)
    return round(min(max(new_value, low), high), 2)


def next_reading(location):
    """Update a location's conditions and return one reading as a dict."""
    s = state[location]
    s["ice"] = drift(s["ice"], 0.3, 15, 45)            # cm
    s["surface"] = drift(s["surface"], 0.3, -15, 3)    # °C
    s["snow"] = drift(s["snow"], 0.2, 0, 20)           # cm
    s["external"] = drift(s["external"], 0.4, -25, 5)  # °C

    return {
        "location": location,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "iceThickness": s["ice"],
        "surfaceTemperature": s["surface"],
        "snowAccumulation": s["snow"],
        "externalTemperature": s["external"],
    }


def connect_clients():
    """Create and connect one IoT Hub client per device."""
    clients = {}
    for location, env_var in DEVICES.items():
        conn_str = os.getenv(env_var)
        if not conn_str:
            sys.exit(f"Missing {env_var} in .env - see .env.example")
        client = IoTHubDeviceClient.create_from_connection_string(conn_str)
        client.connect()
        clients[location] = client
        print(f"Connected: {location}")
    return clients


def main():
    clients = {} if DRY_RUN else connect_clients()
    print(f"Sending every {SEND_INTERVAL_SECONDS}s{' (dry run)' if DRY_RUN else ''}. Ctrl+C to stop.")

    try:
        while True:
            for location in DEVICES:
                reading = next_reading(location)
                payload = json.dumps(reading)

                if not DRY_RUN:
                    # Send as real JSON (not str(dict)) so Stream Analytics can parse it
                    message = Message(payload)
                    message.content_encoding = "utf-8"
                    message.content_type = "application/json"
                    clients[location].send_message(message)

                print(f"Sent: {payload}")
            time.sleep(SEND_INTERVAL_SECONDS)
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        for client in clients.values():
            client.shutdown()


if __name__ == "__main__":
    main()