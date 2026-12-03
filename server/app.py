"""
ASL Tutor Glove — Flask Backend
=================================
Reads 12-value CSV from Arduino:
  THUMB, INDEX, MIDDLE, RING, PINKY, AX, AY, AZ, GX, GY, GZ, TEMP

Runs ASL letter classifier and streams everything to the dashboard.

Usage:
    pip install flask pyserial
    python app.py  →  http://localhost:5000
"""

import threading
import time
import serial
import serial.tools.list_ports
from flask import Flask, render_template, Response, jsonify, request
import json

# ── Configuration ─────────────────────────────────────────────────────────────
BAUD_RATE    = 115200
READ_TIMEOUT = 2

# ── Flex sensor calibration ────────────────────────────────────────────────────
# Adjust these per your sensors (read from Serial Monitor when straight/bent)
FLEX_MIN = 200   # ADC value when finger is fully straight
FLEX_MAX = 1023  # ADC value when finger is fully bent

# ── ASL Recognition ───────────────────────────────────────────────────────────
# Bend levels: S=straight(0-35%), H=half(35-65%), B=bent(65-100%)
# Pattern: (thumb, index, middle, ring, pinky)
# Based on standard ASL hand shapes detectable via flex sensors

ASL_PATTERNS = {
    'A': ('H', 'B', 'B', 'B', 'B'),   # Fist, thumb at side
    'B': ('B', 'S', 'S', 'S', 'S'),   # All fingers up, thumb across palm
    'C': ('H', 'H', 'H', 'H', 'H'),   # All curved like letter C
    'D': ('H', 'S', 'B', 'B', 'B'),   # Index pointing up, others bent
    'E': ('B', 'B', 'B', 'B', 'B'),   # All fingers fully bent/hooked
    'F': ('H', 'B', 'S', 'S', 'S'),   # Index bent to thumb, others up
    'I': ('B', 'B', 'B', 'B', 'S'),   # Only pinky up
    'L': ('S', 'S', 'B', 'B', 'B'),   # Thumb and index make L shape
    'O': ('H', 'H', 'B', 'B', 'B'),   # Fingers curved to form O with thumb
    'S': ('S', 'B', 'B', 'B', 'B'),   # Fist with thumb over fingers
    'W': ('B', 'S', 'S', 'S', 'B'),   # Index, middle, ring up
    'Y': ('S', 'B', 'B', 'B', 'S'),   # Thumb and pinky out
}


def normalize_flex(val):
    """Convert raw ADC value to 0-100 bend percentage."""
    return max(0.0, min(100.0, (val - FLEX_MIN) / (FLEX_MAX - FLEX_MIN) * 100))


def get_bend_level(pct):
    """Convert percentage to S/H/B level."""
    if pct <= 38:
        return 'S'  # Straight
    elif pct <= 62:
        return 'H'  # Half bent
    else:
        return 'B'  # Bent


def classify_asl(thumb, index, middle, ring, pinky):
    """
    Match current finger positions against ASL patterns.
    Returns (letter, confidence%) or ('?', 0) if no match.
    """
    levels = (
        get_bend_level(normalize_flex(thumb)),
        get_bend_level(normalize_flex(index)),
        get_bend_level(normalize_flex(middle)),
        get_bend_level(normalize_flex(ring)),
        get_bend_level(normalize_flex(pinky)),
    )

    best_letter = '?'
    best_score  = 0

    for letter, pattern in ASL_PATTERNS.items():
        # Count matching fingers (exact + partial matches)
        score = 0
        for actual, expected in zip(levels, pattern):
            if actual == expected:
                score += 2          # Exact match
            elif abs(ord(actual) - ord(expected)) == 1:
                score += 1          # Close match (S↔H or H↔B)
        pct = round(score / (len(pattern) * 2) * 100)
        if pct > best_score:
            best_score  = pct
            best_letter = letter

    # Only report a letter if confidence is above threshold
    if best_score >= 70:
        return best_letter, best_score
    return '?', best_score


# ── Shared state ──────────────────────────────────────────────────────────────
latest_data = {
    "thumb": 0, "index": 0, "middle": 0, "ring": 0, "pinky": 0,
    "thumb_pct": 0, "index_pct": 0, "middle_pct": 0, "ring_pct": 0, "pinky_pct": 0,
    "ax": 0.0, "ay": 0.0, "az": 0.0,
    "gx": 0.0, "gy": 0.0, "gz": 0.0,
    "temp": 0.0,
    "letter": "?",
    "confidence": 0,
    "status": "disconnected",
    "port": "—",
    "timestamp": 0,
}
data_lock = threading.Lock()

# Serial control
serial_port_obj = None
serial_thread   = None
serial_stop_evt = threading.Event()


# ── Port helpers ──────────────────────────────────────────────────────────────
def get_ports():
    return [{"device": p.device, "description": p.description or p.device}
            for p in serial.tools.list_ports.comports()]


# ── Serial reader ─────────────────────────────────────────────────────────────
def serial_reader(port: str, stop_event: threading.Event):
    global serial_port_obj

    with data_lock:
        latest_data["status"] = "connecting"
        latest_data["port"]   = port

    print(f"[serial] Connecting to {port}...")

    while not stop_event.is_set():
        try:
            with serial.Serial(port, BAUD_RATE, timeout=READ_TIMEOUT) as ser:
                serial_port_obj = ser
                with data_lock:
                    latest_data["status"] = "connected"
                print(f"[serial] Connected to {port}")

                while not stop_event.is_set():
                    raw = ser.readline().decode("utf-8", errors="ignore").strip()
                    if not raw or raw.startswith("READY") or raw.startswith("ERROR"):
                        continue

                    parts = raw.split(",")
                    if len(parts) < 12:
                        # Support old 10-field format (3 flex sensors) for backward compat
                        if len(parts) == 10:
                            parts = [parts[0], parts[1], parts[2], "512", "512"] + parts[3:]
                        else:
                            continue

                    try:
                        thumb  = int(parts[0])
                        index  = int(parts[1])
                        middle = int(parts[2])
                        ring   = int(parts[3])
                        pinky  = int(parts[4])

                        letter, conf = classify_asl(thumb, index, middle, ring, pinky)

                        with data_lock:
                            latest_data.update({
                                "thumb":  thumb,
                                "index":  index,
                                "middle": middle,
                                "ring":   ring,
                                "pinky":  pinky,
                                "thumb_pct":  round(normalize_flex(thumb)),
                                "index_pct":  round(normalize_flex(index)),
                                "middle_pct": round(normalize_flex(middle)),
                                "ring_pct":   round(normalize_flex(ring)),
                                "pinky_pct":  round(normalize_flex(pinky)),
                                "ax":   round(float(parts[5]), 3),
                                "ay":   round(float(parts[6]), 3),
                                "az":   round(float(parts[7]), 3),
                                "gx":   round(float(parts[8]), 4),
                                "gy":   round(float(parts[9]), 4),
                                "gz":   round(float(parts[10]), 4),
                                "temp": round(float(parts[11]), 2),
                                "letter":     letter,
                                "confidence": conf,
                                "status":     "live",
                                "timestamp":  time.time(),
                            })
                    except (ValueError, IndexError):
                        continue

        except serial.SerialException as e:
            if stop_event.is_set():
                break
            print(f"[serial] Lost connection — {e}. Retrying in 3s...")
            with data_lock:
                latest_data["status"] = "disconnected"
            serial_port_obj = None
            time.sleep(3)

    serial_port_obj = None
    with data_lock:
        latest_data["status"] = "disconnected"


def start_serial(port: str):
    global serial_thread, serial_stop_evt
    if serial_thread and serial_thread.is_alive():
        serial_stop_evt.set()
        serial_thread.join(timeout=5)
    serial_stop_evt = threading.Event()
    serial_thread   = threading.Thread(
        target=serial_reader, args=(port, serial_stop_evt), daemon=True)
    serial_thread.start()


# ── Flask ─────────────────────────────────────────────────────────────────────
app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/ports")
def api_ports():
    return jsonify(get_ports())


@app.route("/api/connect", methods=["POST"])
def api_connect():
    body = request.get_json(silent=True) or {}
    port = body.get("port", "").strip()
    if not port:
        return jsonify({"ok": False, "error": "No port"}), 400
    start_serial(port)
    return jsonify({"ok": True, "port": port})


@app.route("/api/disconnect", methods=["POST"])
def api_disconnect():
    global serial_thread, serial_stop_evt
    if serial_thread and serial_thread.is_alive():
        serial_stop_evt.set()
    with data_lock:
        latest_data["status"] = "disconnected"
        latest_data["port"]   = "—"
    return jsonify({"ok": True})


@app.route("/api/vibrate", methods=["POST"])
def api_vibrate():
    """Send vibration command to Arduino: s=short, l=long, t=triple"""
    body = request.get_json(silent=True) or {}
    cmd  = body.get("cmd", "s")
    if serial_port_obj and serial_port_obj.is_open:
        try:
            serial_port_obj.write(cmd.encode())
        except Exception:
            pass
    return jsonify({"ok": True})


@app.route("/stream")
def stream():
    def gen():
        while True:
            with data_lock:
                payload = json.dumps(dict(latest_data))
            yield f"data: {payload}\n\n"
            time.sleep(0.12)
    return Response(gen(), mimetype="text/event-stream")


@app.route("/data")
def data():
    with data_lock:
        return jsonify(dict(latest_data))


if __name__ == "__main__":
    print("\n  ASL Tutor Dashboard --> http://localhost:5000\n")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
