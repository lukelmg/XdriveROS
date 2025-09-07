#!/usr/bin/env python3
import os
os.environ["JETSON_BOARD"] = "orin-nano"

import time
import board
import busio
from adafruit_pca9685 import PCA9685

# Initialize I2C bus
i2c = busio.I2C(board.SCL, board.SDA)

# Create PCA9685 instance
pca = PCA9685(i2c)
pca.frequency = 1000  # 1kHz for LEDs; 50Hz for servos

# Select a channel
channel = pca.channels[0]

def set_duty_percent(channel, percent):
    """Set channel duty cycle using a percentage (0–100)."""
    if percent < 0: percent = 0
    if percent > 100: percent = 100
    # Convert percentage to 16-bit value (0–65535)
    channel.duty_cycle = int(percent / 100 * 0xFFFF)

while True:
    set_duty_percent(channel, 0)
    print("0%")
    time.sleep(1)

    set_duty_percent(channel, 50)
    print("50%")
    time.sleep(1)

    set_duty_percent(channel, 100)
    print("100%")
    time.sleep(1)
