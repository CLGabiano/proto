import subprocess
import time
import threading
import tkinter as tk
import webbrowser
import requests
import os

# =========================
# SETTINGS
# =========================
PROJECT_DIR = r"C:\Users\Leonard Gabiano\system_proto_leo\prototype_system"
APP_PATH = os.path.join(PROJECT_DIR, "app.py")
FLASK_URL = "http://127.0.0.1:5000/dashboard"

ARDUINO_CLI_PATH = r"C:\Program Files\Arduino IDE\arduino-cli.exe"  # adjust if needed
SKETCH_PATH = os.path.join(PROJECT_DIR, "arduino.cpp", "arduino.cpp.ino")
BOARD = "esp32:esp32:esp32"
PORT = "COM3"  # Replace with your ESP32 COM port

# =========================
# FUNCTIONS
# =========================
def log(msg, color="black"):
    log_box.insert(tk.END, msg + "\n", color)
    log_box.see(tk.END)
    root.update()

def run_arduino_upload():
    log("🔨 Uploading Arduino sketch...", "blue")
    try:
        subprocess.run([ARDUINO_CLI_PATH, "compile", "--fqbn", BOARD, SKETCH_PATH], check=True)
        subprocess.run([ARDUINO_CLI_PATH, "upload", "-p", PORT, "--fqbn", BOARD, SKETCH_PATH], check=True)
        log("Arduino upload complete!", "green")
    except Exception as e:
        log(f"Arduino upload failed: {e}", "red")

def start_flask():
    log("Starting Flask app in new console...", "blue")
    try:
        if not os.path.exists(APP_PATH):
            log(f"Flask app not found at {APP_PATH}", "red")
            return

        # Run Flask in project folder so paths are correct
        subprocess.Popen(
            ["cmd.exe", "/k", "python", "app.py"],
            cwd=PROJECT_DIR,
            creationflags=subprocess.CREATE_NEW_CONSOLE
        )
        log("Waiting for Flask to start...", "blue")

        # Wait until Flask is responsive
        def wait_and_open():
            for _ in range(30):  # try for ~30 seconds
                time.sleep(1)
                try:
                    r = requests.get("http://127.0.0.1:5000")
                    if r.status_code == 200:
                        log("✅ Flask app is running!", "green")
                        webbrowser.open(FLASK_URL)
                        log(f"🌐 Opened {FLASK_URL} in browser", "blue")
                        return
                except Exception:
                    continue
            log("Flask did not respond in time. Open manually: http://127.0.0.1:5000", "red")

        threading.Thread(target=wait_and_open, daemon=True).start()

    except Exception as e:
        log(f"Failed to start Flask: {e}", "red")

def runner():
    run_arduino_upload()
    time.sleep(2)  # let ESP32 reboot
    start_flask()

# =========================
# GUI
# =========================
root = tk.Tk()
root.title("TEAM21 Auto Runner")
root.geometry("600x400")

title_label = tk.Label(root, text="TEAM21 System Runner", font=("Arial", 14, "bold"))
title_label.pack(pady=10)

log_box = tk.Text(root, height=20, width=70, wrap="word")
log_box.pack(pady=10)

# Define text colors
log_box.tag_config("red", foreground="red")
log_box.tag_config("green", foreground="green")
log_box.tag_config("blue", foreground="blue")
log_box.tag_config("black", foreground="black")

# Run steps automatically in background
threading.Thread(target=runner, daemon=True).start()

root.mainloop()
