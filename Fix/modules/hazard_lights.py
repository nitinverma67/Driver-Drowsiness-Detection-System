import time

class HazardLights:

    def __init__(self):

        self.state = False

        self.last_toggle = time.time()

    def update(self):

        if (
            time.time()
            - self.last_toggle
        ) > 0.5:

            self.state = not self.state

            self.last_toggle = time.time()

    def get_text(self):

        if self.state:
            return "◀ ⚠ ▶"

        return ""