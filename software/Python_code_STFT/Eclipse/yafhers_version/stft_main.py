#!/usr/bin/env python3

#%% Libraries

import socket
import subprocess

#%% Definitions

# Network
HOST                = "192.168.18.14"   # PC server IP address
PORT_CONTROL        = 5001              # Control channel port

# DMA Configuration
DMAS = [
    {'dma': 0, 'ddr_base': "0x1ff00000", 'axi_base': "0x40400000", 'port': 5002},
#   {'dma': 1, 'ddr_base': "0x208c4000", 'axi_base': "0x40410000", 'port': 5003},
#   {'dma': 2, 'ddr_base': "0x21288000", 'axi_base': "0x40420000", 'port': 5004},
#   {'dma': 3, 'ddr_base': "0x21c4c000", 'axi_base': "0x40430000", 'port': 5005},
#   {'dma': 4, 'ddr_base': "0x22610000", 'axi_base': "0x40440000", 'port': 5006},
#   {'dma': 5, 'ddr_base': "0x22fd4000", 'axi_base': "0x40450000", 'port': 5007},
]

# Reader script assigned to each DMA index
DMA_READER_SCRIPT = {
    0: "ddr_sender.py",
#   1: "lector_sock.py",
#   2: "lector_sock.py",
#   3: "lector_sock.py",
#   4: "lector_sock.py",
#   5: "lector_sock.py",
}

#%% Functions

# Launch the writer subprocess that captures data from DDR via DMA
def run_writer(dma, ddr_base, axi_base):
    return subprocess.Popen([
        "python3", "dma_writer.py",
        "--buffers",        "1",
        "--ddr_base_addr",  ddr_base,
        "--axi_base_addr",  axi_base,
        "--dma",            str(dma)
    ])

# Launch the reader subprocess that sends DDR data to the PC via socket
def run_reader(sock_ip, sock_port, ddr_base, script_name):
    return subprocess.Popen([
        "python3", script_name,
        "--buffers",        "1",
        "--ddr_base_addr",  ddr_base,
        "--dest_ip",        sock_ip,
        "--dest_port",      str(sock_port)
    ])

# Gracefully terminate a subprocess, escalating to SIGKILL if needed
def stop_process(process, name, timeout=3.0):
    if process is None:
        return
    try:
        process.terminate()
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            print(f"{name}: did not stop with SIGTERM, sending SIGKILL...")
            process.kill()
            process.wait(timeout=timeout)
    except Exception as e:
        print(f"Error stopping {name}: {e}")

#%% Main Code

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.connect((HOST, PORT_CONTROL))
    print("Connected to PC. Waiting for commands...")

    writers = [None] * len(DMAS)
    readers = [None] * len(DMAS)

    while True:
        cmd = s.recv(1)
        if not cmd:
            print("Connection closed by PC.")
            break

        if cmd == b'1':
            print("Command 1 received: launching all writers and readers.")
            for idx, params in enumerate(DMAS):
                dma_id = params['dma']

                # Launch writer if not already running
                if not writers[idx] or writers[idx].poll() is not None:
                    writers[idx] = run_writer(dma_id, params['ddr_base'], params['axi_base'])
                    print(f"Writer DMA{dma_id} launched (PID {writers[idx].pid})")

                # Launch reader using the script assigned to this DMA
                script = DMA_READER_SCRIPT.get(dma_id, "lector_sock.py")
                if not readers[idx] or readers[idx].poll() is not None:
                    readers[idx] = run_reader(HOST, params['port'], params['ddr_base'], script)
                    print(f"Reader {script} DMA{dma_id} launched (PID {readers[idx].pid})")

        elif cmd == b'0':
            print("Command 0 received: stopping all writers and readers.")
            for idx, p in enumerate(writers):
                stop_process(p, f"Writer DMA{DMAS[idx]['dma']}")
            for idx, p in enumerate(readers):
                stop_process(p, f"Reader DMA{DMAS[idx]['dma']}")
            writers = [None] * len(DMAS)
            readers = [None] * len(DMAS)

        else:
            print(f"Unknown command: {cmd}, ignoring...")