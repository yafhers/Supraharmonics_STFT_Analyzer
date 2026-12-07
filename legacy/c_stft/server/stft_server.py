#%% Libraries

import os
import sys
import struct
import socket
import threading
import numpy as np
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QTextEdit
)
from PyQt5.QtCore import pyqtSignal, QObject

#%% Definitions

# Network
PORT_CONTROL        = 5001              # Control channel port
DMA_PORTS           = [5002]            # Data channel ports, one per DMA
DMA_IDS             = [0]              # DMA indices

# Storage
CAPTURES_DIR        = "captures"        # Root folder for all captures
MAX_PAYLOAD_BYTES   = 10 * 1024 * 1024  # Maximum accepted payload size (10 MB)

#%% Functions

# Create the captures folder if it doesn't exist
def create_captures_folder():
    os.makedirs(CAPTURES_DIR, exist_ok=True)
    return CAPTURES_DIR

# Build the filename for a captured Max-Hold spectrum
def build_filename(dma_id, buffer_count):
    filename = f"DMA{dma_id}_{buffer_count:06d}.bin"
    return os.path.join(CAPTURES_DIR, filename)

# Receive exactly n_bytes from a socket, assembling chunks until complete
def recv_exact(conn, n_bytes):
    buf = b''
    while len(buf) < n_bytes:
        chunk = conn.recv(n_bytes - len(buf))
        if not chunk:
            return None
        buf += chunk
    return buf

# Deserialize Max-Hold payload received from the FPGA
# Format: [4 bytes: n_bins little-endian] [n_bins x 4 bytes: ch1 float32] [n_bins x 4 bytes: ch2 float32]
def deserialize_max_hold(payload):
    n_bins  = struct.unpack('<I', payload[:4])[0]
    ch1     = np.frombuffer(payload[4              : 4 + n_bins * 4], dtype=np.float32).copy()
    ch2     = np.frombuffer(payload[4 + n_bins * 4 :],                dtype=np.float32).copy()
    return n_bins, ch1, ch2

# Save a Max-Hold spectrum to a binary file
def save_max_hold(filepath, n_bins, ch1, ch2):
    with open(filepath, 'wb') as f:
        f.write(struct.pack('<I', n_bins))
        f.write(ch1.tobytes())
        f.write(ch2.tobytes())

#%% Threads

# Signals for thread-safe communication between worker threads and the UI
class Communicate(QObject):
    log = pyqtSignal(str)

# Receives Max-Hold spectra over TCP and saves them as .bin files
class DmaReceiverThread(threading.Thread):
    def __init__(self, port, dma_id, communicator):
        super().__init__(daemon=True)
        self.port           = port
        self.dma_id         = dma_id
        self.communicator   = communicator
        self.running        = threading.Event()
        self.running.set()

    def run(self):
        buffer_count = 0
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('', self.port))
                s.listen(1)
                self.communicator.log.emit(f"DMA{self.dma_id}: Waiting for data connection on port {self.port}...")

                conn, addr = s.accept()
                self.communicator.log.emit(f"DMA{self.dma_id}: Connected from {addr}")

                while self.running.is_set():
                    # Read 4-byte header with payload size
                    len_bytes = conn.recv(4)
                    if not len_bytes:
                        self.communicator.log.emit(f"DMA{self.dma_id}: Stream ended (disconnected)")
                        break

                    n_bytes = int.from_bytes(len_bytes, 'big')
                    if n_bytes <= 0 or n_bytes > MAX_PAYLOAD_BYTES:
                        self.communicator.log.emit(f"DMA{self.dma_id}: Payload size out of range: {n_bytes} bytes")
                        break

                    # Receive full payload
                    payload = recv_exact(conn, n_bytes)
                    if payload is None:
                        self.communicator.log.emit(f"DMA{self.dma_id}: Socket closed mid-payload")
                        break

                    # Deserialize and save Max-Hold spectrum
                    n_bins, ch1, ch2 = deserialize_max_hold(payload)
                    buffer_count += 1
                    filepath = build_filename(self.dma_id, buffer_count)
                    save_max_hold(filepath, n_bins, ch1, ch2)

                    self.communicator.log.emit(f"DMA{self.dma_id}: Max-Hold #{buffer_count:06d} saved ({n_bins} bins) → {filepath}")

        except Exception as e:
            self.communicator.log.emit(f"DMA{self.dma_id}: ERROR: {e}")

    def stop(self):
        self.running.clear()

# Listens for the Zynq control connection and forwards commands to it
class ControlServerThread(threading.Thread):
    def __init__(self, communicator):
        super().__init__(daemon=True)
        self.communicator   = communicator
        self.conn           = None
        self.running        = threading.Event()
        self.running.set()
        self.control_ready  = threading.Event()

    def run(self):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('', PORT_CONTROL))
                s.listen(1)
                self.communicator.log.emit(f"Control server: waiting for Zynq on port {PORT_CONTROL}...")
                self.conn, addr = s.accept()
                self.communicator.log.emit(f"Control server: Zynq connected from {addr}")
                self.control_ready.set()
                while self.running.is_set():
                    pass
        except Exception as e:
            self.communicator.log.emit(f"Control server ERROR: {e}")

    def send_cmd(self, cmd):
        if self.conn:
            try:
                self.conn.send(cmd.encode())
                self.communicator.log.emit(f"Control server: command sent → '{cmd}'")
            except Exception as e:
                self.communicator.log.emit(f"Control server: failed to send command: {e}")

    def stop(self):
        self.running.clear()
        if self.conn:
            self.conn.close()

#%% GUI

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.comm           = Communicate()
        self.control_thread = None
        self.dma_threads    = []
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("STFT Capture Server")
        self.resize(500, 400)

        layout = QVBoxLayout()

        self.status = QTextEdit()
        self.status.setReadOnly(True)
        layout.addWidget(self.status)

        self.btn_connect = QPushButton("Wait for Zynq connection")
        self.btn_connect.clicked.connect(self.start_servers)
        layout.addWidget(self.btn_connect)

        self.btn_start = QPushButton("START (1)")
        self.btn_start.clicked.connect(lambda: self.send_control('1'))
        self.btn_start.setEnabled(False)
        layout.addWidget(self.btn_start)

        self.btn_stop = QPushButton("STOP (0)")
        self.btn_stop.clicked.connect(lambda: self.send_control('0'))
        self.btn_stop.setEnabled(False)
        layout.addWidget(self.btn_stop)

        self.btn_quit = QPushButton("QUIT (q)")
        self.btn_quit.clicked.connect(lambda: self.send_control('q'))
        self.btn_quit.setEnabled(False)
        layout.addWidget(self.btn_quit)

        self.setLayout(layout)
        self.comm.log.connect(self.log)

    def log(self, text):
        self.status.append(text)

    def start_servers(self):
        # Create captures folder if it doesn't exist
        create_captures_folder()
        self.log(f"Saving captures to: {CAPTURES_DIR}/")

        # Start one receiver thread per DMA
        self.dma_threads = []
        for dma_id, port in zip(DMA_IDS, DMA_PORTS):
            t = DmaReceiverThread(port, dma_id, self.comm)
            t.start()
            self.dma_threads.append(t)

        # Start control server and wait for Zynq to connect before enabling buttons
        self.control_thread = ControlServerThread(self.comm)
        self.control_thread.start()
        threading.Thread(target=self.wait_for_zynq, daemon=True).start()
        self.btn_connect.setEnabled(False)

    def wait_for_zynq(self):
        if self.control_thread:
            self.control_thread.control_ready.wait()
            self.btn_start.setEnabled(True)
            self.btn_stop.setEnabled(True)
            self.btn_quit.setEnabled(True)

    def send_control(self, cmd):
        if self.control_thread:
            self.control_thread.send_cmd(cmd)
            if cmd == 'q':
                self.shutdown()

    def shutdown(self):
        for t in self.dma_threads:
            t.stop()
        if self.control_thread:
            self.control_thread.stop()
        self.close()

    def closeEvent(self, event):
        self.shutdown()
        event.accept()

#%% Main Code

app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec_())