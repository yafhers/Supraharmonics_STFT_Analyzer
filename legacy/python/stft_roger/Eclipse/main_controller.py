import socket
import subprocess

HOST = "192.168.18.14"    # IP de la PC
PORT_CONTROL = 5001       # PC_Control

DMAS = [
    {'dma': 0, 'ddr_base': "0x1ff00000", 'axi_base': "0x40400000", 'port': 5002},
 #   {'dma': 1, 'ddr_base': "0x208c4000", 'axi_base': "0x40410000", 'port': 5003},
 #   {'dma': 2, 'ddr_base': "0x21288000", 'axi_base': "0x40420000", 'port': 5004},
 #   {'dma': 3, 'ddr_base': "0x21c4c000", 'axi_base': "0x40430000", 'port': 5005},
 #   {'dma': 4, 'ddr_base': "0x22610000", 'axi_base': "0x40440000", 'port': 5006},
 #   {'dma': 5, 'ddr_base': "0x22fd4000", 'axi_base': "0x40450000", 'port': 5007},
]

# Mapeo de lector por DMA:
# - 0,1 -> lector_sock.py
# - 2,3 -> lector_sock_fft.py
# - 4,5 -> lector_sock_fft_high.py
DMA_READER_SCRIPT = {
    0: "lector_sock.py",
 #   1: "lector_sock.py",
 #   2: "lector_sock.py",
 #   3: "lector_sock.py",
 #   4: "lector_sock.py",
 #   5: "lector_sock.py",
}

def run_writer(dma, ddr_base, axi_base):
    return subprocess.Popen([
        "python3", "Escritor_ADM.py",
        "--buffers", "1",
        "--ddr_base_addr", ddr_base,
        "--axi_base_addr", axi_base,
        "--dma", str(dma)
    ])

def run_reader(sock_ip, sock_port, ddr_base, script_name: str):
    return subprocess.Popen([
        "python3", script_name,
        "--buffers", "1",
        "--ddr_base_addr", ddr_base,
        "--dest_ip", sock_ip,
        "--dest_port", str(sock_port)
    ])

def stop_process(p, name, timeout=3.0):
    if p is None:
        return
    try:
        p.terminate()  # SIGTERM
        try:
            p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            print(f"{name}: no terminó con SIGTERM, enviando SIGKILL…")
            p.kill()
            p.wait(timeout=timeout)
    except Exception as e:
        print(f"Error al detener {name}: {e}")

def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((HOST, PORT_CONTROL))
        print("Conectado a la PC. Esperando comandos...")

        writers = [None] * len(DMAS)
        readers = [None] * len(DMAS)

        while True:
            cmd = s.recv(1)
            if not cmd:
                print("Conexión cerrada por la PC.")
                break

            if cmd == b'1':
                print("Comando 1 recibido: Lanzando todos los escritores y lectores.")
                for idx, params in enumerate(DMAS):
                    dma_id = params['dma']

                    # Escritor
                    if not writers[idx] or writers[idx].poll() is not None:
                        writers[idx] = run_writer(
                            dma_id, params['ddr_base'], params['axi_base'])
                        print(f"Writer DMA{dma_id} lanzado (PID {writers[idx].pid})")

                    # Lector: script según mapeo
                    script = DMA_READER_SCRIPT.get(dma_id, "lector_sock.py")
                    if not readers[idx] or readers[idx].poll() is not None:
                        readers[idx] = run_reader(
                            HOST, params['port'], params['ddr_base'], script_name=script)
                        print(f"Lector {script} DMA{dma_id} lanzado (PID {readers[idx].pid})")

            elif cmd == b'0':
                print("Comando 0 recibido: Parando todos los escritores y lectores.")
                for idx, p in enumerate(writers):
                    if p:
                        stop_process(p, f"Writer DMA{DMAS[idx]['dma']}")
                for idx, p in enumerate(readers):
                    if p:
                        stop_process(p, f"Lector DMA{DMAS[idx]['dma']}")
                writers = [None] * len(DMAS)
                readers = [None] * len(DMAS)

            else:
                print(f"Comando desconocido: {cmd}, ignorando…")

if __name__ == "__main__":
    main()