import serial
import time

arduino = serial.Serial("COM13", 9600)

time.sleep(2)

arduino.write(b'G')
print("GREEN")

time.sleep(3)

arduino.write(b'Y')
print("YELLOW")

time.sleep(3)

arduino.write(b'R')
print("RED")

time.sleep(3)

arduino.close()