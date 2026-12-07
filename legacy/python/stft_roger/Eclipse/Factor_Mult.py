#!/usr/bin/env python3
# mutiplica ambos canales por un factor antes de STFT
import os
import time
import argparse

def export_gpio(number):
    path = f"/sys/class/gpio/gpio{number}"
    if not os.path.exists(path):
        with open("/sys/class/gpio/export", "w") as f:
            f.write(str(number))
        # Espere a que udev/sysfs cree el directorio
        time.sleep(0.05)
    return path

def set_gpio_direction(gpio_path, direction="out"):
    with open(os.path.join(gpio_path, "direction"), "w") as f:
        f.write(direction)

def write_gpio_value(gpio_path, value):
    with open(os.path.join(gpio_path, "value"), "w") as f:
        f.write(str(int(bool(value))))

def write_word_to_gpios(start_gpio, word):
    # Escribe 16 bits (LSB en start_gpio)
    for i in range(16):
        gpio_num = start_gpio + i
        gpio_path = export_gpio(gpio_num)
        set_gpio_direction(gpio_path, "out")
        bit = (word >> i) & 1
        write_gpio_value(gpio_path, bit)

def parse_args():
    p = argparse.ArgumentParser(
        description="Escribe un valor de 16 bits en 16 GPIOs consecutivos (LSB primero)."
    )
    # Permite decimal (ej. 15000) o 0xHEX (ej. 0x3A98). Si quieres solo decimal, usa type=int.
    p.add_argument("--value", required=True, type=lambda s: int(s, 0),
                   help="Valor a escribir (decimal p.ej. 15000, también se acepta 0xHEX).")
    p.add_argument("--start-gpio", type=int, default=594, #GPIO 4 canal 1 part 1
                   help="GPIO inicial (LSB). Por defecto 691.")
    return p.parse_args()

def main():
    args = parse_args()
    val = args.value & 0xFFFF  # nos quedamos con 16 bits
    print(f"Escribiendo valor: {val:d} (0x{val:04X}) en GPIOs {args.start_gpio}-{args.start_gpio+16}")
    try:
        write_word_to_gpios(args.start_gpio, val)
    except PermissionError:
        print("ERROR: Permisos insuficientes. Ejecute con sudo o ajuste permisos de /sys/class/gpio.")
        return
    except FileNotFoundError as e:
        print(f"ERROR: {e}. ¿Existe /sys/class/gpio en este sistema?")
        return
    print("Todos los GPIOs han sido configurados.")

if __name__ == "__main__":
    main()