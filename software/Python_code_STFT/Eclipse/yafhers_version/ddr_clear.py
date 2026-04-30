#%% Libraries
import os
import mmap
import argparse

#%% Definitions

# DDR Memory
DDR_BASE_ADDR       = 0x1ff00000    # Base address in DDR where buffers are stored
BUFFER_TOTAL        = 500 * 1024    # Total reserved space per buffer (500 KB)
BUFFER_BYTES        = 4096 * 4      # Useful data size per buffer (16 KB)
NUM_BUFFERS         = 160           # Number of buffers to clean

#%% Main Code

try:
    # Configuration of argparse
    parser = argparse.ArgumentParser(description="Clear DDR memory region used by capture buffers")
    parser.add_argument('--ddr_base_addr',  type=lambda x: int(x, 0), default=DDR_BASE_ADDR,   help="Base DDR address (e.g. 0x1ff00000)")
    parser.add_argument('--buffers',        type=int,                  default=NUM_BUFFERS,     help="Number of buffers to clear")
    parser.add_argument('--buffer_total',   type=int,                  default=BUFFER_TOTAL,    help="Reserved size per buffer in bytes")
    args = parser.parse_args()

    # Calculate total memory region to clear
    total_mem = args.buffers * args.buffer_total

    # Open /dev/mem and map the DDR region
    with open("/dev/mem", "r+b") as f:
        ddr_map = mmap.mmap(f.fileno(), total_mem, offset=args.ddr_base_addr)

        # Write zeros across the entire mapped region
        ddr_map.seek(0)
        ddr_map.write(b'\x00' * total_mem)
        ddr_map.close()

    print(f"DDR cleared: 0x{args.ddr_base_addr:08X} - 0x{args.ddr_base_addr + total_mem - 1:08X} ({total_mem} bytes)")

except PermissionError:
    print("Error: You need superuser permissions to access /dev/mem")

except FileNotFoundError as e:
    print(f"Error: {e}. Is /dev/mem available on this system?")