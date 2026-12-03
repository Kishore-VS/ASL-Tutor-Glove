# ASL Tutor Glove

A smart wearable glove for American Sign Language (ASL) gesture recognition and real-time sensor visualization. It reads five finger flex sensors and an MPU6050 6-axis IMU over serial, classifies ASL hand shapes in Python, provides haptic feedback via a vibration motor, and streams live telemetry to a web dashboard.

![System Block Diagram](ARM%20Block%20diagram.png)

## Features

- **5-Finger Flex Sensing:** Reads analog bend values for Thumb, Index, Middle, Ring, and Pinky (`A0`–`A4`).
- **6-Axis Motion & Temperature:** Reads 3-axis acceleration, 3-axis gyroscope, and die temperature from an MPU6050 IMU over I2C.
- **ASL Letter Classification:** Classifies 12 ASL letters (`A`, `B`, `C`, `D`, `E`, `F`, `I`, `L`, `O`, `S`, `W`, `Y`) using calibrated bend levels (`Straight`, `Half`, `Bent`) and confidence scoring.
- **Haptic Feedback:** PWM vibration motor on `D9` triggered via serial commands (`s` short buzz, `l` long buzz, `t` triple buzz).
- **Live Web Dashboard:** Flask + Server-Sent Events (SSE) UI with serial port selection, real-time finger & IMU gauges, light/dark themes, and English/Tamil (`en`/`ta`) language support.
- **Linux-on-Chip Support:** Includes a standalone server (`linux_side/app.py`) for boards like Arduino Uno Q.

## Project Structure

```text
.
├── ARM Block diagram.png                  # Hardware & system architecture diagram
├── arduino/
│   └── sensor_dashboard/
│       └── sensor_dashboard.ino           # Main Arduino sketch (5 flex + MPU6050 + vibration)
├── final/
│   └── final.ino                          # Hardware test sketch (5 flex + MPU6050 serial print)
├── final1/
│   └── final1.ino                         # Single flex sensor test sketch (A0)
├── linux_side/
│   └── app.py                             # Standalone Flask dashboard for Linux-side MCU (/dev/ttyS0)
└── server/
    ├── app.py                             # Flask backend, serial reader & ASL classifier
    ├── requirements.txt                   # Python dependencies (flask, pyserial)
    ├── start.bat                          # Windows quick-start launcher
    └── templates/
        └── index.html                     # Live web dashboard UI
```

## Hardware Wiring

| Component | Pin | Notes |
| --- | --- | --- |
| Thumb Flex Sensor | `A0` | Voltage divider: `3.3V -> flex -> A0 -> 10kΩ -> GND` |
| Index Flex Sensor | `A1` | Voltage divider |
| Middle Flex Sensor | `A2` | Voltage divider |
| Ring Flex Sensor | `A3` | Voltage divider |
| Pinky Flex Sensor | `A4` | Voltage divider |
| MPU6050 IMU | `SDA` / `SCL` | I2C address `0x68` |
| Vibration Motor | `D9` | PWM output |

## Getting Started

### 1. Flash the Arduino

1. Install the **Adafruit MPU6050** and **Adafruit Unified Sensor** libraries in the Arduino IDE.
2. Open [`arduino/sensor_dashboard/sensor_dashboard.ino`](arduino/sensor_dashboard/sensor_dashboard.ino) and upload it to your board.
3. The sketch communicates at `115200` baud and outputs 12-value CSV lines every 100 ms:
   ```text
   THUMB,INDEX,MIDDLE,RING,PINKY,AX,AY,AZ,GX,GY,GZ,TEMP
   ```

### 2. Run the Web Dashboard (PC / Laptop)

**Windows (Quick Start):**
```bat
cd server
start.bat
```

**Manual Setup (Windows / macOS / Linux):**
```bash
cd server
pip install -r requirements.txt
python app.py
```

Open **http://localhost:5000** in your browser, select the Arduino serial port from the dropdown, and click **Connect**.

> **Calibration:** Adjust `FLEX_MIN` (default `200`) and `FLEX_MAX` (default `1023`) in [`server/app.py`](server/app.py) to match your flex sensors' straight and fully bent ADC readings.

### 3. Linux-Side Deployment (Optional)

If running directly on an Arduino Uno Q or similar Linux-on-chip board, copy `server/templates/index.html` into `linux_side/` and run:

```bash
cd linux_side
pip install flask pyserial
python3 app.py
```

Update `SERIAL_DEVICE` in [`linux_side/app.py`](linux_side/app.py) if your internal serial port differs from `/dev/ttyS0`.

## API Endpoints (`server/app.py`)

| Endpoint | Method | Description |
| --- | --- | --- |
| `/` | `GET` | Serves the web dashboard |
| `/api/ports` | `GET` | Lists available serial COM/TTY ports |
| `/api/connect` | `POST` | Connects to a serial port (`{"port": "COM3"}`) |
| `/api/disconnect` | `POST` | Disconnects from the active serial port |
| `/api/vibrate` | `POST` | Sends haptic command (`{"cmd": "s" \| "l" \| "t"}`) |
| `/stream` | `GET` | SSE stream of live sensor & classification JSON |
| `/data` | `GET` | Latest sensor & classification JSON snapshot |
