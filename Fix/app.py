import cv2
import time

from modules.config import (
    EAR_THRESHOLD,
    WARNING_TIME,
    EMERGENCY_TIME,
    CAMERA_SOURCE,
    WARNING_SOUND,
    EMERGENCY_SOUND,
    PREDICTOR_PATH
)

from modules.eye_detection import initialize_predictor, get_ear
from modules.mobile_detection import detect_phone
from modules.driver_monitor import DriverMonitor
from modules.speed_simulator import SpeedSimulator
from modules.hazard_lights import HazardLights
from modules.alarm_manager import (
    play_warning,
    play_emergency,
    stop_alarm
)
from modules.adas_manager import ADASManager

predictor = initialize_predictor(PREDICTOR_PATH)

driver_monitor = DriverMonitor()

speed_simulator = SpeedSimulator()

hazards = HazardLights()

adas = ADASManager()

video = cv2.VideoCapture(CAMERA_SOURCE)

eye_closed_start = None

warning_triggered = False
emergency_triggered = False

while True:

    ret, frame = video.read()

    if not ret:
        break

    status = "SAFE"

    ear, face, nose = get_ear(
        frame,
        predictor
    )
    if ear is not None:
        print(f"EAR = {ear:.2f}")
    phone_detected, phone_box = detect_phone(frame)

    face_missing, head_down, looking_away = (
        driver_monitor.update(
            face is not None,
            nose,
            frame.shape[1],
            frame.shape[0]
        )
    )

    if phone_detected and phone_box is not None:

        x1, y1, x2, y2 = phone_box

        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            (0, 0, 255),
            2
        )

        cv2.putText(
            frame,
            "PHONE DETECTED",
            (x1, y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2
        )

    if face_missing:
        cv2.putText(
            frame,
            "DRIVER MISSING",
            (20, 240),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 255),
            2
        )

    if head_down:
        cv2.putText(
            frame,
            "HEAD DOWN",
            (20, 280),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 255),
            2
        )

    if looking_away:
        cv2.putText(
            frame,
            "LOOKING AWAY",
            (20, 320),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 255),
            2
        )

    if ear is not None:

        cv2.putText(
            frame,
            f"EAR: {ear:.2f}",
            (20, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

        if ear < EAR_THRESHOLD:
            EAR_THRESHOLD = 0.28

            if eye_closed_start is None:
                eye_closed_start = time.time()

            closed_time = (
                time.time()
                - eye_closed_start
            )
            closed_time = time.time() - eye_closed_start
            cv2.putText(
    frame,
    f"Closed: {closed_time:.1f}s",
    (20, 400),
    cv2.FONT_HERSHEY_SIMPLEX,
    0.8,
    (0, 255, 255),
    2
)

            if (
                closed_time >= WARNING_TIME
                and
                not warning_triggered
            ):

                print("WARNING TRIGGERED")

                play_warning(
                    WARNING_SOUND
                )

                warning_triggered = True

                status = "WARNING"

            if (
                closed_time >= EMERGENCY_TIME
                and
                not emergency_triggered
            ):

                print("EMERGENCY TRIGGERED")

                play_emergency(
                    EMERGENCY_SOUND
                )

                emergency_triggered = True

                status = "EMERGENCY"

        else:

            eye_closed_start = None

            warning_triggered = False

            emergency_triggered = False

            stop_alarm()

            status = "SAFE"

    else:

        status = "FACE NOT DETECTED"

    danger_detected = (
        emergency_triggered
        or phone_detected
        or face_missing
        or head_down
        or looking_away
    )

    if danger_detected:

        speed_simulator.start_emergency_stop()

        speed_simulator.update_emergency()

    else:

        speed_simulator.update_normal()

    speed = speed_simulator.get_speed()

    cv2.putText(
        frame,
        f"Speed: {speed} km/h",
        (20, 140),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (255, 255, 0),
        2
    )

    if speed == 0:

        hazards.update()

        cv2.putText(
            frame,
            hazards.get_text(),
            (20, 190),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 255),
            3
        )

    adas_status = adas.get_status(
        speed,
        danger_detected
    )

    cv2.putText(
        frame,
        adas_status,
        (20, 360),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (255, 255, 0),
        2
    )

    cv2.putText(
        frame,
        status,
        (20, 90),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 0, 255),
        3
    )

    cv2.imshow(
        "Driver Drowsiness Detection System",
        frame
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

video.release()

stop_alarm()

cv2.destroyAllWindows()