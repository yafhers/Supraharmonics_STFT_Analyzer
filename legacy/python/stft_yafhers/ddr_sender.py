#!/usr/bin/env python3

#%% Libraries

import os
import mmap
import time
import socket
import argparse
from stft_processor import compute_max_hold, serialize_max_hold, FFT_SIZE

#%% Definitions

# DDR Memory
DDR_BASE_ADDR       = 0x1ff00000    # Default base address in DDR
BUFFER_TOTAL        = 40000 * 1024  # Total reserved space per buffer (40 MB)
BUFFER_BYTES        = 8980000 * 4   # Useful data size per buffer in bytes (32 bits -> 4 bytes)
FLAG_OFFSET         = BUFFER_BYTES  # Flag is placed right after the data payload

# Network
TCP_SNDBUF_BYTES    = 1 << 20       # TCP send buffer size (1 MB)

#%% Functions

# Open an optimized TCP socket with increased send buffer and no-delay enabled
def open_tx(ip, port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, TCP_SNDBUF_BYTES)
    s.connect((ip, port))
    return s

# Send a payload with a 4-byte size header
def send_payload(sock, payload):
    header = len(payload).to_bytes(4, 'big')
    sock.sendall(header + payload)

# Poll the flag byte at the given offset until it equals 1 (buffer ready)
def wait_for_flag(ddr_map, flag_offset):
    ddr_map.seek(flag_offset)
    while ddr_map.read_byte() != 1:
        time.sleep(0.001)
        ddr_map.seek(flag_offset)

# Clear the flag byte to 0 to release the buffer for the writer
def clear_flag(ddr_map, flag_offset):
    ddr_map.seek(flag_offset)
    ddr_map.write_byte(0)

#%% Main Code

try:
    # Configuration of argparse
    parser = argparse.ArgumentParser(description="Process STFT data from DDR and stream Max-Hold spectrum to PC via TCP")
    parser.add_argument('--ddr_base_addr',  type=lambda x: int(x, 0), default=DDR_BASE_ADDR,   help="Base DDR address (e.g. 0x1ff00000)")
    parser.add_argument('--buffers',        type=int,                  default=40,              help="Number of circular buffers")
    parser.add_argument('--interval',       type=float,                default=0.0,             help="Optional pause between buffers in seconds")
    parser.add_argument('--dest_ip',        type=str,                  required=True,           help="Destination PC IP address")
    parser.add_argument('--dest_port',      type=int,                  required=True,           help="Destination PC port")
    parser.add_argument('--g_tr1',          type=float,                default=1.0,             help="Channel 1 transducer gain")
    parser.add_argument('--g_tr2',          type=float,                default=1.0,             help="Channel 2 transducer gain")
    args = parser.parse_args()

    print(f"DDR base: 0x{args.ddr_base_addr:08X} | {args.buffers} buffers of {BUFFER_BYTES // 1024} KB")
    print(f"Streaming Max-Hold spectrum to {args.dest_ip}:{args.dest_port}")

    # Open TCP socket and map DDR memory region
    with open_tx(args.dest_ip, args.dest_port) as sock:
        with open("/dev/mem", "r+b") as f:
            ddr_map = mmap.mmap(f.fileno(), args.buffers * BUFFER_TOTAL, offset=args.ddr_base_addr)

            buffer_idx = 0
            while True:
                # Calculate offsets for the current buffer
                data_offset = buffer_idx * BUFFER_TOTAL
                flag_offset = data_offset + FLAG_OFFSET

                print(f"Waiting for buffer {buffer_idx} at DDR offset 0x{data_offset:X}")

                # Wait until the writer signals the buffer is ready
                wait_for_flag(ddr_map, flag_offset)

                # Read raw buffer bytes and compute Max-Hold quasi-peak spectrum
                raw_bytes       = bytes(ddr_map[data_offset : data_offset + BUFFER_BYTES])
                max_hold_ch1, max_hold_ch2 = compute_max_hold(raw_bytes, args.g_tr1, args.g_tr2)

                if max_hold_ch1 is not None:
                    payload = serialize_max_hold(max_hold_ch1, max_hold_ch2)
                    send_payload(sock, payload)
                    print(f"Buffer {buffer_idx}: Max-Hold sent ({len(payload)} bytes)")
                else:
                    print(f"Buffer {buffer_idx}: insufficient data, skipping")

                # Release buffer and advance to next
                clear_flag(ddr_map, flag_offset)
                buffer_idx = (buffer_idx + 1) % args.buffers

                if args.interval > 0:
                    time.sleep(args.interval)

except PermissionError:
    print("Error: You need superuser permissions to access /dev/mem")

except ConnectionRefusedError:
    print(f"Error: Could not connect to {args.dest_ip}:{args.dest_port}")

except KeyboardInterrupt:
    print("Interrupted by user. Closing DDR map...")