import cv2
import time
import pygame
import serial  # <-- Imported serial module
from flask import Flask, render_template, Response, request
from flask_socketio import SocketIO

# --- FLASK & SOCKETIO INITIALIZATION ---
app = Flask(__name__)
socketio = SocketIO(
    app,
    async_mode="threading"
)

from modules.config import (
    EAR_THRESHOLD,
    WARNING_TIME,
    EMERGENCY_TIME,
    CAMERA_SOURCE,
    PREDICTOR_PATH
)

from modules.eye_detection import initialize_predictor, get_ear
from modules.mobile_detection import detect_phone
from modules.driver_monitor import DriverMonitor
from modules.speed_simulator import SpeedSimulator
from modules.hazard_lights import HazardLights
from modules.adas_manager import ADASManager

system_enabled = True
arduino_connected = False

# --- ARDUINO CONFIGURATION ---
try:
    arduino = serial.Serial(
        port='COM13',
        baudrate=9600,
        timeout=0.1
    )
    time.sleep(2)  # Give the connection time to initialize
    print("Arduino connected successfully!")
    arduino_connected = True
except Exception as e:
    print(f"Warning: Arduino not connected. Error: {e}")
    arduino = None
    arduino_connected = False

# --- GLOBAL VIDEO CAPTURE INITIALIZATION ---
# Initializing here prevents multiple threads from trying to lock the camera resource.
# Reduced to 640x480 for a massive performance jump.
video = cv2.VideoCapture(0, cv2.CAP_DSHOW)
video.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
video.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

@app.route("/toggle_system", methods=["POST"])
def toggle_system():
    global system_enabled
    system_enabled = not system_enabled
    return {"enabled": system_enabled}

@app.route("/")
def index():
    return render_template(
        "index.html",
        arduino_connected=arduino_connected
    )

def send_to_arduino(command):
    """Sends a single character command to the Arduino."""
    if arduino and arduino.is_open:
        try:
            arduino.write(command.encode())
            arduino.flush()  # Forces immediate delivery across the serial buffer
        except Exception as e:
            print(f"Failed to send to Arduino: {e}")

WARNING_MP3 = "sounds/warning.mp3"
EMERGENCY_MP3 = "sounds/emergency.mp3"

pygame.mixer.init()

predictor = initialize_predictor(PREDICTOR_PATH)

driver_monitor = DriverMonitor()
speed_simulator = SpeedSimulator()
hazards = HazardLights()
adas = ADASManager()

# Unified danger timer tracking
danger_start_time = None
warning_active = False
emergency_triggered = False
WARNING_DURATION = 5  # seconds

current_alarm = None
last_sent_state = None  # Track state to avoid redundant serial flooding

def play_sound(sound_file):
    global current_alarm
    if current_alarm != sound_file:
        pygame.mixer.music.stop()
        pygame.mixer.music.load(sound_file)
        pygame.mixer.music.play(-1)
        current_alarm = sound_file

def stop_sound():
    global current_alarm
    pygame.mixer.music.stop()
    current_alarm = None

# --- WEB FLASK ROUTES ---
@app.route('/video_feed')
def video_feed():
    return Response(
        generate_frames(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

# --- CORE PROCESSING GENERATOR ---
def generate_frames():
    global danger_start_time, warning_active, emergency_triggered, current_alarm, last_sent_state
    
    # Send default green light state right away on boot
    send_to_arduino('G')
    last_sent_state = 'G'
    
    frame_counter = 0
    phone_detected = False
    phone_box = None
    
    while True:
        success, frame = video.read()
        if not success or frame is None:
            time.sleep(0.01)
            continue
        
        frame_counter += 1
        frame = cv2.flip(frame, 1)
        status = "SAFE"
        arduino_state = 'G' 
            
        if system_enabled:
            # Eye and landmark tracking (run every frame for safety/accuracy)
            ear, face, nose = get_ear(frame, predictor)
            
            # OPTIMIZATION: Only run heavy object detection every 3rd frame to save CPU
            if frame_counter % 3 == 0:
                phone_detected, phone_box = detect_phone(frame)

            face_missing, head_down, looking_away = driver_monitor.update(
                face is not None,
                nose,
                frame.shape[1],
                frame.shape[0]
            )
        else:
            phone_detected = False
            face_missing = False
            head_down = False
            looking_away = False
            ear = None
            
        if not system_enabled:
            stop_sound()
            danger_start_time = None
            warning_active = False
            emergency_triggered = False
            status = "SYSTEM OFF"
            arduino_state = 'G'
            
            cv2.putText(
                frame, "SYSTEM OFF", (50, 100),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3
            )    
        else:
            # Visual overlay processing
            if phone_detected and phone_box is not None:
                x1, y1, x2, y2 = phone_box
                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                cv2.putText(
                    frame, "PHONE DETECTED", (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2
                )

            if face_missing:
                cv2.putText(
                    frame, "DRIVER MISSING", (20, 180),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2
                )

            if head_down:
                cv2.putText(
                    frame, "HEAD DOWN", (20, 220),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2
                )

            if looking_away:
                cv2.putText(
                    frame, "LOOKING AWAY", (20, 260),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2
                )

            # Evaluate eye status
            eye_closed = False
            if ear is not None:
                cv2.putText(
                    frame, f"EAR: {ear:.2f}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2
                )
                if ear < EAR_THRESHOLD:
                    eye_closed = True

            # Base flag tracking
            any_driver_error = (
                eye_closed 
                or phone_detected 
                or face_missing 
                or head_down 
                or looking_away
            )

            # --- MAIN STATE ENGINE & ALARM MANAGEMENT ---
            if any_driver_error:
                if danger_start_time is None:
                    danger_start_time = time.time()

                elapsed_danger_time = time.time() - danger_start_time

                if elapsed_danger_time < WARNING_DURATION:
                    status = "WARNING"
                    warning_active = True
                    emergency_triggered = False
                    play_sound(WARNING_MP3)
                else:
                    status = "EMERGENCY"
                    warning_active = False
                    emergency_triggered = True
                    play_sound(EMERGENCY_MP3)
            else:
                danger_start_time = None
                warning_active = False
                emergency_triggered = False
                stop_sound()
                status = "SAFE"

            # --- SPEED SIMULATION LOGIC ---
            if emergency_triggered:
                speed_simulator.start_emergency_stop()
                speed_simulator.update_emergency()
            else:
                speed_simulator.update_normal()

            speed = speed_simulator.get_speed()

            cv2.putText(
                frame, f"Speed: {speed} km/h", (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2
            )

            if speed == 0:
                hazards.update()
                cv2.putText(
                    frame, hazards.get_text(), (20, 120),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2
                )

            # --- ARDUINO STATE DECISION LOGIC ---
            if emergency_triggered:
                arduino_state = 'R'      # Red LED
            elif warning_active:
                arduino_state = 'Y'      # Orange LED
            else:
                arduino_state = 'G'      # Green LED (Safe / Normal)

            adas_status = adas.get_status(speed, emergency_triggered)

            cv2.putText(
                frame, adas_status, (20, 300),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2
            )

            cv2.putText(
                frame, status, (20, 160),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2
            )

        # Send state to Arduino if it changed
        if arduino_state != last_sent_state:
            send_to_arduino(arduino_state)
            last_sent_state = arduino_state

        # --- SOCKET.IO LIVE DATA EMIT ---
        # Throttled update data to client side
        if frame_counter % 2 == 0:
            socketio.emit(
                "update",
                {
                    "status": status,
                    "ear": round(ear, 2) if ear is not None else 0.0,
                    "speed": speed if system_enabled else 0
                }
            )

        # --- PREPARE FRAME FOR FLASK STREAMING ---
        _, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()
        
        yield (
            b'--frame\r\n'
            b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n'
        )

# Cleanup handling when app shuts down cleanly
import atexit
def cleanup():
    video.release()
    stop_sound()
    if arduino and arduino.is_open:
        arduino.close()
atexit.register(cleanup)

# --- APPLICATION ENTRY POINT ---
if __name__ == "__main__":
    socketio.run(
        app,
        host="0.0.0.0",
        port=5000,
        debug=False
    )