import sys
import socket
import threading
import struct
from datetime import datetime
from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout, QLabel, QTextEdit
)
from PyQt5.QtCore import pyqtSignal, QObject

# Configuración
PORT_CONTROL = 5001
DMA_PORTS = [5002 ]
DMA_IDS = [0]

# --- Señales personalizadas para comunicación thread <-> UI ---
class Communicate(QObject):
    log = pyqtSignal(str)

# --- Receptor de datos (en hilo propio) ---
class DmaReceiverThread(threading.Thread):
    def __init__(self, port, dma_id, communicator):
        super().__init__(daemon=True)
        self.port = port
        self.dma_id = dma_id
        self.running = threading.Event()
        self.running.set()
        self.communicator = communicator

    def nombre_archivo(self):
        dt = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"DMA{self.dma_id}_{dt}_{self.recibidos}.bin"

    def run(self):
        self.recibidos = 0
        lote = 0
        archivo = None
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('', self.port))
                s.listen(1)
                self.communicator.log.emit(
                    f"DMA {self.dma_id}: Esperando conexión de datos en puerto {self.port}...")

                conn, addr = s.accept()
                self.communicator.log.emit(
                    f"DMA {self.dma_id}: Conectado desde {addr}.")

                while self.running.is_set():
                    # Nuevo archivo cada 15 buffers
                    if archivo is None or self.recibidos % 1 == 0:
                        if archivo is not None:
                            archivo.close()
                            lote += 1
                        filename = self.nombre_archivo()
                        archivo = open(filename, 'wb')
                        self.communicator.log.emit(
                            f"DMA {self.dma_id}: Guardando en {filename}")

                    len_bytes = conn.recv(4)
                    if not len_bytes:
                        self.communicator.log.emit(f'DMA {self.dma_id}: desconectado (fin de stream)')
                        break
                    n_bytes = int.from_bytes(len_bytes, 'big')
                    if n_bytes <= 0 or n_bytes > 100*1024*1024:
                        self.communicator.log.emit(f'DMA {self.dma_id}: tamaño fuera de rango: {n_bytes}')
                        break
                    buf = b''
                    while len(buf) < n_bytes:
                        chunk = conn.recv(n_bytes - len(buf))
                        if not chunk:
                            self.communicator.log.emit(f'DMA {self.dma_id}: socket cerrado en medio de buffer')
                            break
                        buf += chunk
                    archivo.write(struct.pack('<I', n_bytes))
                    archivo.write(buf)
                    self.recibidos += 1
                    self.communicator.log.emit(
                        f"DMA {self.dma_id}: buffer #{self.recibidos} ({n_bytes} bytes)")
        except Exception as e:
            self.communicator.log.emit(f"DMA {self.dma_id}: ERROR: {e}")
        finally:
            if archivo:
                archivo.close()
                self.communicator.log.emit(f"DMA {self.dma_id}: Archivo cerrado (fin receptor)")

    def stop(self):
        self.running.clear()

# --- Servidor de control (hilo propio) ---
class ControlServerThread(threading.Thread):
    def __init__(self, communicator):
        super().__init__(daemon=True)
        self.control_sock = None
        self.conn = None
        self.communicator = communicator
        self.running = threading.Event()
        self.running.set()
        self.control_ready = threading.Event()
        self.is_connected = False

    def run(self):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                self.control_sock = s
                s.bind(('', PORT_CONTROL))
                s.listen(1)
                self.communicator.log.emit(f"[CONTROL] Esperando conexión en puerto {PORT_CONTROL}...")
                self.conn, addr = s.accept()
                self.is_connected = True
                self.communicator.log.emit(f"[CONTROL] Conectado desde {addr}")
                self.control_ready.set()
                while self.running.is_set():
                    # Espera operaciones (esta conexión es semi-pasiva)
                    pass
        except Exception as e:
            self.communicator.log.emit(f"[CONTROL] ERROR: {e}")

    def send_cmd(self, cmd):
        if self.conn:
            try:
                self.conn.send(cmd.encode())
                self.communicator.log.emit(f"[CONTROL] Enviado comando: {cmd}")
            except Exception as e:
                self.communicator.log.emit(f"[CONTROL] FALLO envío: {e}")

    def stop(self):
        self.running.clear()
        if self.conn: self.conn.close()

# --- Interfaz Gráfica ---
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.comm = Communicate()
        self.initUI()
        self.control_thread = None
        self.dma_threads = []

    def initUI(self):
        layout = QVBoxLayout()
        self.setWindowTitle("Control y Captura Multi-DMA")

        self.status = QTextEdit()
        self.status.setReadOnly(True)
        layout.addWidget(self.status)

        self.btn_connect = QPushButton("Esperar conexión Zynq y preparar recepción")
        self.btn_connect.clicked.connect(self.iniciar_servidores)
        layout.addWidget(self.btn_connect)

        self.btn_start = QPushButton("START (1)")
        self.btn_start.clicked.connect(lambda: self.enviar_control('1'))
        self.btn_start.setEnabled(False)
        layout.addWidget(self.btn_start)

        self.btn_stop = QPushButton("STOP (0)")
        self.btn_stop.clicked.connect(lambda: self.enviar_control('0'))
        self.btn_stop.setEnabled(False)
        layout.addWidget(self.btn_stop)

        self.btn_quit = QPushButton("QUIT (q)")
        self.btn_quit.clicked.connect(lambda: self.enviar_control('q'))
        self.btn_quit.setEnabled(False)
        layout.addWidget(self.btn_quit)

        self.setLayout(layout)
        self.comm.log.connect(self.log)

    def log(self, text):
        self.status.append(text)

    def iniciar_servidores(self):
        self.log("Iniciando hilos de recepción DMA y CONTROL...")
        # Iniciar DMA
        self.dma_threads = []
        for dma_id, port in zip(DMA_IDS, DMA_PORTS):
            thr = DmaReceiverThread(port, dma_id, self.comm)
            thr.start()
            self.dma_threads.append(thr)
        # Iniciar control
        self.control_thread = ControlServerThread(self.comm)
        self.control_thread.start()
        # Una vez conectados, habilitar control
        threading.Thread(target=self.esperar_control_conexion, daemon=True).start()
        self.btn_connect.setEnabled(False)

    def esperar_control_conexion(self):
        # Espera la conexión de la Zynq antes de habilitar los botones
        if self.control_thread:
            self.control_thread.control_ready.wait()
            self.btn_start.setEnabled(True)
            self.btn_stop.setEnabled(True)
            self.btn_quit.setEnabled(True)

    def enviar_control(self, cmd):
        if self.control_thread:
            self.control_thread.send_cmd(cmd)
            if cmd == 'q':
                self.cerrar_todo()

    def cerrar_todo(self):
        for t in self.dma_threads:
            t.stop()
        if self.control_thread:
            self.control_thread.stop()
        self.close()

    def closeEvent(self, event):
        self.cerrar_todo()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    mainWin = MainWindow()
    mainWin.resize(500, 400)
    mainWin.show()
    sys.exit(app.exec_())