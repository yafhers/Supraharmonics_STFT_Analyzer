#%% Libraries

import socket
import struct
import numpy as np
import matplotlib.pyplot as plt
import argparse

#%% Definitions

# TCP Server
HOST           = "0.0.0.0"
PORT           = 5001

# Reception
TCP_CHUNK_SIZE = 16 * 1024      # Size of each received TCP chunk in bytes

# Data Interpretation
SAMPLES_TO_PRINT = 4096          # Number of samples to print to console
SAMPLES_TO_PLOT  = 4096          # Number of samples to plot

#%% Functions

# Creates a TCP server socket, binds to host:port and waits for a client connection
def start_server(host, port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((host, port))
    s.listen(1)
    print(f"Server listening on {host}:{port} ...")
    conn, addr = s.accept()
    print(f"Client connected from {addr}")
    return conn

# Receives the DMA buffer from the client over TCP
def receive_buffer(conn):
    header = conn.recv(4)
    if len(header) < 4:
        raise ValueError("Incomplete header received")
    bufsize = struct.unpack("<I", header)[0]
    print(f"Expecting {bufsize} bytes...")
    received_data = bytearray()
    while len(received_data) < bufsize:
        chunk = conn.recv(TCP_CHUNK_SIZE)
        if not chunk:
            break
        received_data.extend(chunk)
    print(f"Received {len(received_data)} bytes")
    return received_data

# Extracts CH1 from bits[31:16] and CH2 from bits[15:0] of each 32-bit word,
# interpreting both as 16-bit signed integers
def extract_channels(data):
    raw = np.frombuffer(data, dtype=np.uint32)
    ch1 = (raw >> 16).astype(np.uint16).view(np.int16)
    ch2 = (raw & 0xFFFF).astype(np.uint16).view(np.int16)
    return ch1, ch2

# Prints the first N samples of both channels to console
def print_samples(ch1, ch2, n):
    print(f"\nFirst {n} samples:")
    print(f"  {'idx':>4}  {'CH1':>8}  {'CH2':>8}")
    for i in range(min(n, len(ch1))):
        print(f"  [{i:04d}]  {ch1[i]:>8}  {ch2[i]:>8}")

# Plots CH1 and CH2 as time-domain waveforms in separate subplots
def plot_channels(ch1, ch2, n):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 6), sharex=True)

    ax1.plot(ch1[:n], linewidth=0.7, color="steelblue")
    ax1.set_title("Channel 1 (bits[31:16])")
    ax1.set_ylabel("Amplitude (16-bit signed)")
    ax1.grid(True)

    ax2.plot(ch2[:n], linewidth=0.7, color="tomato")
    ax2.set_title("Channel 2 (bits[15:0])")
    ax2.set_ylabel("Amplitude (16-bit signed)")
    ax2.set_xlabel("Sample")
    ax2.grid(True)

    plt.tight_layout()
    plt.show()

#%% Main Code

conn = None

try:
    # Configuration of argparse
    parser = argparse.ArgumentParser(description="TCP server to receive and plot dual-channel ADC data")
    parser.add_argument('--host',          type=str, default=HOST,            help="Interface to listen on (default: 0.0.0.0)")
    parser.add_argument('--port',          type=int, default=PORT,            help="TCP port to listen on (default: 5001)")
    parser.add_argument('--samples_print', type=int, default=SAMPLES_TO_PRINT, help="Number of samples to print to console")
    parser.add_argument('--samples_plot',  type=int, default=SAMPLES_TO_PLOT,  help="Number of samples to plot")
    args = parser.parse_args()

    # Start TCP server and wait for client connection
    conn = start_server(args.host, args.port)

    with conn:
        # Receive raw bytes from the DMA buffer
        data = receive_buffer(conn)

        # Extract both channels from 32-bit packed words
        ch1, ch2 = extract_channels(data)

        # Print first N samples to console
        print_samples(ch1, ch2, args.samples_print)

        # Plot first N samples
        plot_channels(ch1, ch2, args.samples_plot)

except KeyboardInterrupt:
    print("\nInterrupted by user. Shutting down server...")

except ValueError as e:
    print(f"Data error: {e}")

except Exception as e:
    print(f"Unexpected error: {e}")

finally:
    if conn:
        conn.close()