# Rideau Canal Sensor Simulation

Python IoT sensor simulator for the CST8916 final project. It sends simulated ice and weather readings from three Rideau Canal Skateway locations to Azure IoT Hub every 10 seconds.

Part of the [Rideau Canal Monitoring System](https://github.com/HananAli89/rideau-canal-monitoring).

---

## 1. Overview

The simulator acts as three independent IoT devices, one per location:

| Location | Device ID | Starting conditions |
|---|---|---|
| Dow's Lake | `dows-lake` | Thick ice, cold surface (tends towards **Safe**) |
| Fifth Avenue | `fifth-avenue` | Ice near 28 cm, surface near −1.5 °C (tends towards **Caution**) |
| NAC | `nac` | Thinner ice, surface near 0 °C (tends towards **Unsafe**) |

Every 10 seconds, each device sends one JSON message containing ice thickness, surface temperature, snow accumulation, external temperature, its location and a UTC timestamp. Values drift gradually between readings instead of jumping randomly, so trends are realistic and a location's safety status can change over time.

**Technologies:** Python 3, [`azure-iot-device`](https://pypi.org/project/azure-iot-device/) (Azure IoT Device SDK), [`python-dotenv`](https://pypi.org/project/python-dotenv/).

## 2. Prerequisites

- Python 3.10 or later
- An Azure IoT Hub (the Free tier is enough: 8,000 messages/day; the simulator sends about 1,080 per hour)
- Three devices registered in the hub with the IDs `dows-lake`, `fifth-avenue` and `nac` (symmetric key authentication)

## 3. Installation

```powershell
git clone https://github.com/HananAli89/rideau-canal-sensor-simulation.git
cd rideau-canal-sensor-simulation
python -m venv .venv
.venv\Scripts\Activate.ps1        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## 4. Configuration

Copy `.env.example` to `.env` and paste each device's **Primary connection string** (IoT Hub → Devices → select the device):

```dotenv
DEVICE_CONN_DOWS_LAKE=HostName=<your-hub>.azure-devices.net;DeviceId=dows-lake;SharedAccessKey=<key>
DEVICE_CONN_FIFTH_AVENUE=HostName=<your-hub>.azure-devices.net;DeviceId=fifth-avenue;SharedAccessKey=<key>
DEVICE_CONN_NAC=HostName=<your-hub>.azure-devices.net;DeviceId=nac;SharedAccessKey=<key>
```

`.env` is excluded by `.gitignore`, so device keys are never committed.

## 5. Usage

Send readings to IoT Hub:

```powershell
python sensor_simulator.py
```

Test without Azure (prints the readings without connecting or sending):

```powershell
python sensor_simulator.py --dry-run
```

Stop with **Ctrl+C**; the clients are shut down cleanly. Keep the simulator in its own terminal window for the whole run. Closing or reusing that terminal stops it.

## 6. Code Structure

All logic is in `sensor_simulator.py`.

| Component | Purpose |
|---|---|
| `DEVICES` | Maps each location to the `.env` variable holding its connection string |
| `state` | Current conditions per location; each starts from a different baseline |
| `drift(value, step, low, high)` | Moves a value by a small random step and keeps it within a realistic range, giving gradual changes and smooth trend lines |
| `next_reading(location)` | Updates the location's conditions and returns one reading as a dictionary with a UTC ISO 8601 timestamp |
| `connect_clients()` | Creates and connects one `IoTHubDeviceClient` per device; exits with a clear message if a connection string is missing |
| `main()` | Sends a reading for every location every 10 seconds; handles Ctrl+C and shuts the clients down in `finally` |

Each message is serialised with `json.dumps()` and sent with `content_type = "application/json"` and `content_encoding = "utf-8"`. Sending `str()` of a dictionary (as in the course's IoT lab) produces Python syntax with single quotes, which isn't valid JSON and can't be parsed by Stream Analytics.

## 7. Sensor Data Format

**Schema**

| Field | Type | Unit | Description |
|---|---|---|---|
| `location` | string | — | `Dow's Lake`, `Fifth Avenue` or `NAC` |
| `timestamp` | string | ISO 8601 (UTC) | When the reading was generated |
| `iceThickness` | number | cm | Range 15–45 |
| `surfaceTemperature` | number | °C | Range −15 to 3 |
| `snowAccumulation` | number | cm | Range 0–20 |
| `externalTemperature` | number | °C | Range −25 to 5 |

**Example output**

```json
{"location": "Fifth Avenue", "timestamp": "2026-12-10T02:51:24.286854+00:00", "iceThickness": 27.78, "surfaceTemperature": -1.46, "snowAccumulation": 3.84, "externalTemperature": -6.31}
```

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| `Missing DEVICE_CONN_... in .env` | `.env` doesn't exist, isn't saved, or a variable name is misspelled. It must be in the repository root. |
| Connection or authentication error | Check each value is the full connection string pasted **once**. A common mistake is pasting it after `SharedAccessKey=`, which gives `HostName=` twice on one line. Also check the `DeviceId` matches the variable. |
| `Activate.ps1 cannot be loaded` (PowerShell) | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`, then activate again. |
| Stream Analytics shows no data or parse errors | Make sure the simulator is running and messages are valid JSON (use `--dry-run` to inspect them). |
| Messages stop unexpectedly | The terminal running the simulator was closed or reused (for example, opening another folder in the same VS Code window with `code -r`). Run it in its own window (`code -n`). |
| IoT Hub rejects messages | The Free tier's daily limit (8,000 messages) was reached; it resets at 00:00 UTC. |
