import cv2
import socket
import time
import shutil
import os
from collections import deque
from flask import Flask, render_template, Response, jsonify
from ultralytics import YOLO

# =======================
# ESP32 Communication Setup
# =======================
ESP32_IP = "192.168.1.45"
ESP32_PORT = 8080

def send_command_to_esp32(command):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.5)
        s.connect((ESP32_IP, ESP32_PORT))
        s.sendall((command + "\n").encode())
        s.close()
        print(f"Sent command to ESP32: {command}")
    except Exception as e:
        print(f"Error sending command: {e}")

# =======================
# YOLO Setup
# =======================
model = YOLO(r"C:\system_proto\model\YOLOv8_model.pt")
prohibited_items = ["Gun", "Knife", "Pliers", "Scissors", "Wrench"]
CONF_THRESHOLD = 0.6   # lowered for smoother detection

RUNS_DIR = r"C:\system_proto\runs"
if os.path.exists(RUNS_DIR):
    shutil.rmtree(RUNS_DIR)

model.overrides['save'] = False  
model.overrides['save_txt'] = False  
model.overrides['save_crop'] = False  

# Camera
cap = cv2.VideoCapture(0)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 800)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

# Cooldowns
last_sent_time = 0
COOLDOWN_SECONDS = 5

last_scan_time = 0
SCAN_COOLDOWN = 3   # seconds before counting another scan

# =======================
# Stats
# =======================
total_scans = 0
active_alerts = 0
average_confidence = 0.0

# =======================
# Detection Buffer (for smoothing)
# =======================
DETECTION_BUFFER = deque(maxlen=5)  # keep last 5 frames

# =======================
# Flask
# =======================
app = Flask(__name__)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/metrics")
def metrics():
    return jsonify({
        "total_scans": total_scans,
        "active_alerts": active_alerts,
        "live_accuracy": round(float(average_confidence) * 100, 2) if average_confidence else 0.0
    })

def gen_frames():
    global last_sent_time, total_scans, active_alerts, average_confidence, last_scan_time

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        detections_in_frame = 0
        conf_scores = []
        prohibited_found = False

        # Run YOLO detection with NMS
        results = model(frame, stream=True, verbose=False, project=RUNS_DIR, name="detect", agnostic_nms=True)

        for r in results:
            for box in r.boxes:
                conf = float(box.conf[0])
                label = model.names[int(box.cls[0])]

                if conf >= CONF_THRESHOLD and label in prohibited_items:
                    prohibited_found = True
                    detections_in_frame += 1
                    conf_scores.append(conf)

                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 3)  # thicker box
                    cv2.putText(frame, f"{label} {conf:.2f}", (x1, y1 - 15),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 3)

                    if time.time() - last_sent_time > COOLDOWN_SECONDS:
                        send_command_to_esp32("DETECTED")
                        last_sent_time = time.time()

        # =======================
        # Detection smoothing
        # =======================
        DETECTION_BUFFER.append(prohibited_found)

        if sum(DETECTION_BUFFER) >= 3:   # at least 3/5 frames positive
            prohibited_found = True
        else:
            prohibited_found = False

        # Handle scans vs alerts
        if prohibited_found:
            active_alerts = detections_in_frame

            # Only count as a new scan if enough time has passed
            if time.time() - last_scan_time > SCAN_COOLDOWN:
                total_scans += 1
                last_scan_time = time.time()

            if conf_scores:
                average_confidence = sum(conf_scores) / len(conf_scores)
        else:
            active_alerts = 0
            average_confidence = 0.0

        # Draw border
        color = (0, 0, 255) if prohibited_found else (0, 255, 0)
        cv2.rectangle(frame, (10, 10), (frame.shape[1]-10, frame.shape[0]-10), color, 12)

        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

@app.route("/video_feed")
def video_feed():
    return Response(gen_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
