#!/usr/bin/env python3

#%% Libraries

import os
import mmap
import time
import struct
import argparse

#%% Definitions

# AXI DMA internal register offsets
S2MM_DMACR      = 0x30      # Control the channel (reset, enable)
S2MM_DMASR      = 0x34      # Read the status (idle, error, complete)
S2MM_DA         = 0x48      # Tell him where to write in DDR
S2MM_LENGTH     = 0x58      # How many bytes to transfer

# DDR Memory
DDR_BASE_ADDR   = 0x1ff00000    # Default base address in DDR
BUFFER_TOTAL    = 40000 * 1024  # Total reserved space per buffer (40 MB)
BUFFER_BYTES    = 8980000 * 4   # Useful data size per buffer in bytes
FLAG_OFFSET     = BUFFER_BYTES  # Flag is placed right after the data payload

# AXI DMA
AXI_BASE_ADDR   = 0x40400000    # Default base address of the AXI-DMA block
DMA_TIMEOUT     = 20.0          # Maximum wait time for a transfer to complete (seconds)

#%% Functions

# Read a 32-bit register from the DMA register map
def dma_reg_read(dma, offset):
    dma.seek(offset)
    return struct.unpack("<I", dma.read(4))[0]

# Write a 32-bit value to the DMA register map
def dma_reg_write(dma, offset, value):
    dma.seek(offset)
    dma.write(struct.pack("<I", value))

# Decode the S2MM status register bits into human-readable flags
def decode_dma_status(status):
    flags = []
    if status & 0x1000: flags.append("IOC_Irq")
    if status & 0x0010: flags.append("DMAIntErr")
    if status & 0x0020: flags.append("DMASlvErr")
    if status & 0x0040: flags.append("DMADecErr")
    if status & 0x0080: flags.append("SGIntErr")
    if status & 0x0002: flags.append("Err_Irq")
    if status & 0x0001: flags.append("Halted")
    return ", ".join(flags) if flags else "No flags"

# Poll the flag byte at the given offset until it equals 0 (buffer empty)
def wait_for_empty(ddr_map, flag_offset):
    ddr_map.seek(flag_offset)
    while ddr_map.read_byte() != 0:
        time.sleep(0.001)
        ddr_map.seek(flag_offset)

# Mark the buffer as ready by writing 1 to the flag byte
def set_flag_ready(ddr_map, flag_offset):
    ddr_map.seek(flag_offset)
    ddr_map.write_byte(1)

# Reset and enable the S2MM DMA channel, then launch a transfer to the given DDR address
def start_dma_transfer(dma, dst_addr):
    dma_reg_write(dma, S2MM_DMACR, 0x4)        # Reset channel
    time.sleep(0.001)
    dma_reg_write(dma, S2MM_DMACR, 0x0)        # Clear reset
    time.sleep(0.001)
    dma_reg_write(dma, S2MM_DA,     dst_addr)  # Set destination address in DDR
    dma_reg_write(dma, S2MM_DMACR, 0x1)        # Enable S2MM channel
    dma_reg_write(dma, S2MM_LENGTH, BUFFER_BYTES)  # Start transfer

# Poll the status register until transfer completes, errors out, or times out
def wait_for_transfer(dma, dma_id, buffer_idx):
    t_start = time.time()
    while True:
        status = dma_reg_read(dma, S2MM_DMASR)

        if status & 0x1000:
            print(f"DMA{dma_id} buffer {buffer_idx}: transfer complete")
            return "ok"

        if status & 0xF0:
            print(f"DMA{dma_id} buffer {buffer_idx}: transfer error — {decode_dma_status(status)}")
            return "error"

        if time.time() - t_start > DMA_TIMEOUT:
            print(f"DMA{dma_id} buffer {buffer_idx}: transfer timeout")
            return "timeout"

#%% Main Code

try:
    # Configuration of argparse
    parser = argparse.ArgumentParser(description="Continuously write STFT data from AXI DMA to DDR using circular buffers")
    parser.add_argument('--dma',            type=int,                  default=0,              help="AXI DMA index (0..5)")
    parser.add_argument('--axi_base_addr',  type=lambda x: int(x, 0), default=AXI_BASE_ADDR,  help="AXI DMA base address (e.g. 0x40400000)")
    parser.add_argument('--ddr_base_addr',  type=lambda x: int(x, 0), default=DDR_BASE_ADDR,  help="DDR base address (e.g. 0x1ff00000)")
    parser.add_argument('--buffers',        type=int,                  default=2,              help="Number of circular buffers")
    parser.add_argument('--interval',       type=float,                default=0.0,            help="Optional pause between transfers in seconds")
    args = parser.parse_args()

    print(f"DMA{args.dma} configuration:")
    print(f"  AXI base : 0x{args.axi_base_addr:08X}")
    print(f"  DDR base : 0x{args.ddr_base_addr:08X}")
    print(f"  Buffers  : {args.buffers}")

    # Open /dev/mem and map both DMA registers and DDR region
    with open("/dev/mem", "r+b") as f:
        dma     = mmap.mmap(f.fileno(), 0x10000,                    offset=args.axi_base_addr)
        ddr_map = mmap.mmap(f.fileno(), args.buffers * BUFFER_TOTAL, offset=args.ddr_base_addr)

        buffer_idx = 0
        while True:
            # Calculate offsets for the current buffer
            data_offset = buffer_idx * BUFFER_TOTAL
            flag_offset = data_offset + FLAG_OFFSET
            data_addr   = args.ddr_base_addr + data_offset

            print(f"DMA{args.dma} buffer {buffer_idx}: waiting for empty flag at 0x{data_addr:08X}")

            # Wait until the reader has consumed the previous buffer
            wait_for_empty(ddr_map, flag_offset)

            # Launch DMA transfer into the current buffer
            print(f"DMA{args.dma} buffer {buffer_idx}: starting transfer...")
            start_dma_transfer(dma, data_addr)

            # Wait for the transfer result
            result = wait_for_transfer(dma, args.dma, buffer_idx)

            if result == "ok":
                # Clear the IOC_Irq bit and mark buffer as ready for the reader
                dma_reg_write(dma, S2MM_DMASR, 1 << 12)
                set_flag_ready(ddr_map, flag_offset)
                buffer_idx = (buffer_idx + 1) % args.buffers
            else:
                # On error or timeout, wait briefly before retrying the same buffer
                print(f"DMA{args.dma}: waiting for ADC reactivation...")
                time.sleep(0.001)

            if args.interval > 0:
                time.sleep(args.interval)

except PermissionError:
    print("Error: You need superuser permissions to access /dev/mem")

except KeyboardInterrupt:
    print("Interrupted by user. Closing DMA and DDR maps...")