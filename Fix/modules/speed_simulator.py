import random
import time

class SpeedSimulator:

    def __init__(self):

        self.speed = random.randint(50, 90)

        self.emergency_mode = False

        self.stop_start_time = None

        self.start_speed = 0

    def update_normal(self):

        if not self.emergency_mode:

            self.speed += random.randint(-2, 2)

            self.speed = max(
                40,
                min(
                    120,
                    self.speed
                )
            )

    def start_emergency_stop(self):

        if not self.emergency_mode:

            self.emergency_mode = True

            self.stop_start_time = time.time()

            self.start_speed = self.speed

    def update_emergency(self):

        if not self.emergency_mode:
            return

        elapsed = (
            time.time()
            - self.stop_start_time
        )

        duration = 4

        if elapsed >= duration:

            self.speed = 0

            return

        ratio = elapsed / duration

        self.speed = int(
            self.start_speed
            * (1 - ratio)
        )

    def get_speed(self):
        return self.speed