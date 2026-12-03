"""
Uno Q Linux-side Sensor Dashboard
===================================
Run this ON the Arduino Uno Q Linux processor via Arduino App Labs.
It reads sensor CSV from the Arduino MCU side over internal serial,
then serves the web dashboard over Wi-Fi.

Usage on the Linux side:
    pip install flask pyserial
    python3 app.py

Then open from your laptop:
    http://<Uno-Q-IP-address>:5000
"""

import threading
import time
import serial
import json
from flask import Flask, Response, render_template_string

# ── CHANGE THIS to the correct internal serial device ─────────────────────
# Common options:
#   /dev/ttyS0       (most Linux-on-chip boards)
#   /dev/ttyATH0     (Arduino Yun)
#   /dev/ttyUSB0     (USB-connected MCU)
#   /dev/ttyAMA0     (Raspberry Pi style)
SERIAL_DEVICE = "/dev/ttyS0"
BAUD_RATE     = 115200

# ── State ──────────────────────────────────────────────────────────────────
data = {
    "flex1": 0, "flex2": 0, "flex3": 0,
    "ax": 0.0,  "ay": 0.0,  "az": 0.0,
    "gx": 0.0,  "gy": 0.0,  "gz": 0.0,
    "temp": 0.0,
    "status": "connecting",
    "timestamp": 0,
}
lock = threading.Lock()


# ── Serial reader ──────────────────────────────────────────────────────────
def read_serial():
    while True:
        try:
            print(f"[serial] Opening {SERIAL_DEVICE} @ {BAUD_RATE}")
            with serial.Serial(SERIAL_DEVICE, BAUD_RATE, timeout=2) as ser:
                with lock:
                    data["status"] = "live"
                print("[serial] Connected!")
                while True:
                    line = ser.readline().decode("utf-8", errors="ignore").strip()
                    if not line or line.startswith("READY") or line.startswith("ERROR"):
                        continue
                    parts = line.split(",")
                    if len(parts) != 10:
                        continue
                    with lock:
                        data.update({
                            "flex1": int(parts[0]),
                            "flex2": int(parts[1]),
                            "flex3": int(parts[2]),
                            "ax":    round(float(parts[3]), 3),
                            "ay":    round(float(parts[4]), 3),
                            "az":    round(float(parts[5]), 3),
                            "gx":    round(float(parts[6]), 4),
                            "gy":    round(float(parts[7]), 4),
                            "gz":    round(float(parts[8]), 4),
                            "temp":  round(float(parts[9]), 2),
                            "status": "live",
                            "timestamp": time.time(),
                        })
        except Exception as e:
            print(f"[serial] Error: {e} — retrying in 3s")
            with lock:
                data["status"] = "disconnected"
            time.sleep(3)


# ── Flask app ──────────────────────────────────────────────────────────────
app = Flask(__name__)


@app.route("/stream")
def stream():
    def gen():
        while True:
            with lock:
                payload = json.dumps(dict(data))
            yield f"data: {payload}\n\n"
            time.sleep(0.15)
    return Response(gen(), mimetype="text/event-stream")


@app.route("/data")
def snapshot():
    with lock:
        return json.dumps(dict(data)), 200, {"Content-Type": "application/json"}


# Inline the dashboard HTML so this is a single self-contained file
DASHBOARD_HTML = open("index.html").read() if __import__("os").path.exists("index.html") else """
<!DOCTYPE html><html><body>
<h2>Put index.html in the same folder as app.py</h2>
<p>Copy the index.html from your laptop's server/templates/ folder to here.</p>
</body></html>
"""


@app.route("/")
def index():
    return DASHBOARD_HTML


if __name__ == "__main__":
    t = threading.Thread(target=read_serial, daemon=True)
    t.start()
    print("\n  Dashboard --> http://0.0.0.0:5000\n")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
