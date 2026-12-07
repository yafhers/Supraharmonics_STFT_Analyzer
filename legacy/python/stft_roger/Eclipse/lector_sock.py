import argparse
import mmap
import time
import socket
import os

BUFFER_TOTAL = 40000 * 1024
BUFFER_BYTES = 8980000 * 4
FLAG_OFFSET_IN_BUFFER = BUFFER_BYTES

# --- NUEVO: utilidades de socket "ágil" --------------------------------------

def open_tx(ip, port, sndbuf_bytes=1<<20, nodelay=True):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if nodelay:
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    # aumentar buffer de envío (absorbe ráfagas)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, sndbuf_bytes)
    s.connect((ip, port))
    return s

def send_header_and_payload(sock, header_bytes, mv_payload):
    """
    Envía cabecera + payload evitando copias y minimizando syscalls.
    En Linux, usa sendmsg (scatter/gather). En otros, cae a dos sendall().
    """
    try:
        sendmsg = getattr(sock, "sendmsg")
        # Un solo syscall con cabecera + payload (cero-copia en payload)
        sendmsg([header_bytes, mv_payload])
    except Exception:
        # Fallback portátil
        sock.sendall(header_bytes)
        sock.sendall(mv_payload)

# -----------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ddr_base_addr', type=lambda x: int(x, 0), default=0x1ff00000)
    parser.add_argument('--buffers', type=int, default=40)
    parser.add_argument('--interval', type=float, default=0.0)  # <- por defecto sin pausa
    parser.add_argument('--dest_ip', type=str, required=True)
    parser.add_argument('--dest_port', type=int, required=True)
    args = parser.parse_args()

    print(f"Lector DDR Base 0x{args.ddr_base_addr:X}, {args.buffers} buffers de {BUFFER_BYTES//1024}KB")
    print(f"Enviando a {args.dest_ip}:{args.dest_port}")

    # Socket optimizado
    with open_tx(args.dest_ip, args.dest_port) as sock:
        with open("/dev/mem", "r+b") as f_mem:
            ddr_map = mmap.mmap(f_mem.fileno(), args.buffers * BUFFER_TOTAL, offset=args.ddr_base_addr)
            buffer_idx = 0
            try:
                while True:
                    buffer_base = args.ddr_base_addr + buffer_idx * BUFFER_TOTAL
                    flag_off = buffer_base + FLAG_OFFSET_IN_BUFFER
                    data_off = buffer_base
                    print(f"Esperando buffer {buffer_idx} en 0x{data_off:X} (flag en 0x{flag_off:X})")
                    # Esperar a flag = 1 (listo). Nota: este sleep añade latencia; ajustar si hace falta.
                    ddr_map.seek(flag_off - args.ddr_base_addr)
                    while ddr_map.read_byte() != 1:
                        time.sleep(0.001)  # reduzca si necesita menos latencia
                        ddr_map.seek(flag_off - args.ddr_base_addr)

                    # Cabecera de 4 bytes (big-endian) con el tamaño
                    header = BUFFER_BYTES.to_bytes(4, 'big')

                    # Vista cero-copia del payload
                    mv = memoryview(ddr_map)[data_off - args.ddr_base_addr : data_off - args.ddr_base_addr + BUFFER_BYTES]

                    # Enviar cabecera + payload con mínima fragmentación
                    send_header_and_payload(sock, header, mv)

                    # Liberar el buffer
                    ddr_map.seek(flag_off - args.ddr_base_addr)
                    ddr_map.write_byte(0)

                    buffer_idx = (buffer_idx + 1) % args.buffers
                    if args.interval > 0:
                        time.sleep(args.interval)
                    print(f"Buffer {buffer_idx} enviado.")
            finally:
                print("Cerrando mapeo DDR...")
                ddr_map.close()

if __name__ == "__main__":
    main()