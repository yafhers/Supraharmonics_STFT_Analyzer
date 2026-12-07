#%% Libraries
import os
import time
import argparse

#%% Definitions
GPIO_LENGTH_TLAST   = 626       # Base GPIO for the TLAST generator buffer size (16 bits)

#%% Functions

# Enables a specific GPIO so that it can be used from the PetaLinux file system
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

# Enable a group of GPIOs in block
def export_gpio_block(base_gpio, bits=16, direction="out"):
    gpio_paths = []
    for i in range(bits):
        gpio_num = base_gpio + i
        path = export_gpio(gpio_num)
        set_gpio_direction(path, direction)
        gpio_paths.append(path)
    return gpio_paths

# Write several bits starting from base_gpio
def write_gpio_block(gpio_paths, value):
    bits = len(gpio_paths)
    for i in range(bits):
        bit_val = (value >> i) & 1
        write_gpio_value(gpio_paths[i], bit_val)

#%% Main Code

try:
    # Configuration of argparse
    parser = argparse.ArgumentParser(description="Set the TLAST generator buffer size via GPIO")
    parser.add_argument('--value', required=True, type=lambda s: int(s, 0),  help="Buffer size value (e.g. 4096 or 0x1000)")
    args = parser.parse_args()

    # Mask to keep only 16 bits
    value = args.value & 0xFFFF
    print(f"Writing value: {value:d} (0x{value:04X}) to GPIOs {GPIO_LENGTH_TLAST}-{GPIO_LENGTH_TLAST + 15}")

    # Export and write GPIO block
    gpio_length_tlast = export_gpio_block(GPIO_LENGTH_TLAST, bits=16, direction="out")
    write_gpio_block(gpio_length_tlast, value)

    print("All GPIOs configured successfully")

except PermissionError:
    print("Error: You need superuser permissions to use GPIOs")

except FileNotFoundError as e:
    print(f"Error: {e}. Does /sys/class/gpio exist on this system?")