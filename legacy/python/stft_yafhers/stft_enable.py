#!/usr/bin/env python3

#%% Libraries

import os
import time
import argparse

#%% Definitions

# GPIO Address
GPIO_ENABLE_STFT    = 725       # Enable/disable STFT calculation (1 bit)

#%% Functions

# Enables a specific GPIO so that it can be used from the Linux file system
def export_gpio(number):
    path = f"/sys/class/gpio/gpio{number}"
    if not os.path.exists(path):
        with open("/sys/class/gpio/export", "w") as f:
            f.write(str(number))
        time.sleep(0.05)
    return path

# Configure the GPIO direction
def set_gpio_direction(gpio_path, direction="out"):
    with open(os.path.join(gpio_path, "direction"), "w") as f:
        f.write(direction)

# Write a logical value (0 or 1) to the GPIO configured as an output
def write_gpio_value(gpio_path, value):
    with open(os.path.join(gpio_path, "value"), "w") as f:
        f.write(str(int(bool(value))))

#%% Main Code

try:
    # Configuration of argparse
    parser = argparse.ArgumentParser(description="Enable or disable the STFT calculation block")
    parser.add_argument('--value', required=True, type=lambda s: int(s, 0), help="1 to enable, 0 to disable")
    args = parser.parse_args()

    # Mask to keep only 1 bit
    value = args.value & 0x1
    print(f"Writing value: {value} to GPIO {GPIO_ENABLE_STFT}")

    # Export, configure and write the GPIO
    gpio_enable_stft = export_gpio(GPIO_ENABLE_STFT)
    set_gpio_direction(gpio_enable_stft, "out")
    write_gpio_value(gpio_enable_stft, value)

    print("STFT calculation block enabled successfully" if value else "STFT calculation block disabled successfully")

except PermissionError:
    print("Error: You need superuser permissions to use GPIOs")

except FileNotFoundError as e:
    print(f"Error: {e}. Does /sys/class/gpio exist on this system?")