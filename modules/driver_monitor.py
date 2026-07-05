import time
import cv2
import numpy as np

class DriverMonitor:

    def __init__(self):

        self.face_missing_start = None
        self.head_down_start = None
        self.look_away_start = None

        self.face_missing = False
        self.head_down = False
        self.looking_away = False

    def update(
        self,
        face_detected,
        nose_point,
        frame_width,
        frame_height
    ):

        current_time = time.time()

        self.face_missing = False
        self.head_down = False
        self.looking_away = False

        if not face_detected:

            if self.face_missing_start is None:
                self.face_missing_start = current_time

            if current_time - self.face_missing_start > 5:
                self.face_missing = True

        else:

            self.face_missing_start = None

        if nose_point is not None:

            x, y = nose_point

            if y > frame_height * 0.75:

                if self.head_down_start is None:
                    self.head_down_start = current_time

                if current_time - self.head_down_start > 5:
                    self.head_down = True

            else:
                self.head_down_start = None

            if (
                x < frame_width * 0.25
                or
                x > frame_width * 0.75
            ):

                if self.look_away_start is None:
                    self.look_away_start = current_time

                if current_time - self.look_away_start > 5:
                    self.looking_away = True

            else:
                self.look_away_start = None

        return (
            self.face_missing,
            self.head_down,
            self.looking_away
        )