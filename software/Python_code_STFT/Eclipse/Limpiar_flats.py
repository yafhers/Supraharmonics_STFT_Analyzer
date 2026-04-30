import argparse
import mmap
import os

BUFFER_TOTAL = 500 * 1024           # Tamaño reservado por buffer (500 KB)
BUFFER_BYTES = 4096 * 4             # Tamaño útil (16 KB)
FLAG_OFFSET_IN_BUFFER = BUFFER_BYTES

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ddr_base_addr', type=lambda x: int(x,0), default=0x1ff00000, help='Base DDR')
    parser.add_argument('--buffers', type=int, default=160)
    parser.add_argument('--buffer_total', type=int, default=BUFFER_TOTAL)
    args = parser.parse_args()

    total_mem = args.buffers * args.buffer_total

    with open("/dev/mem", "r+b") as f:
        ddr_map = mmap.mmap(f.fileno(), total_mem, offset=args.ddr_base_addr)

        # Limpiar toda la región asignada para los buffers
        ddr_map.seek(0)
        ddr_map.write(b'\x00' * total_mem)
        print(f"Toda la DDR del rango 0x{args.ddr_base_addr:X} - 0x{args.ddr_base_addr+total_mem-1:X} ({total_mem} bytes) fue limpiada a cero.")

        #ddr_map.flush()
        ddr_map.close()

if __name__ == "__main__":
    main()