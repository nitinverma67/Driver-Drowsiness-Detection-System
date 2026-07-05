import serial
import time

class ArduinoController:

    def __init__(self, port, baudrate):

        self.arduino = serial.Serial(port, baudrate)
        time.sleep(2)

    def set_safe(self):
        self.arduino.write(b'G')

    def set_warning(self):
        self.arduino.write(b'Y')

    def set_emergency(self):
        self.arduino.write(b'R')

    def close(self):
        self.arduino.close()