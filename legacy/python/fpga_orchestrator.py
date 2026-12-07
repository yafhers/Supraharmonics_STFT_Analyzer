#%% Libraries

import os
import mmap
import time
import socket
import struct
import json
import threading

#%% Definitions

# ── Orchestrator TCP Server ──────────────────────────────────────────────────
ORCH_HOST           = "0.0.0.0"         # Listen on all interfaces
ORCH_PORT           = 5002              # Port the PC connects to send commands

# ── Data TCP Client ──────────────────────────────────────────────────────────
PC_HOST             = "192.168.18.14"   # IP of the PC running pc_server.py
PC_DATA_PORT        = 5001              # Port where pc_server.py expects raw ADC data

# ── GPIO Numbers ─────────────────────────────────────────────────────────────
GPIO_LED2_RED       = 514
GPIO_LED2_GREEN     = 513
GPIO_LED2_BLUE      = 512
GPIO_LED1_RED       = 517
GPIO_LED1_GREEN     = 516
GPIO_LED1_BLUE      = 515
GPIO_COUNTER_DIR    = 520               # 1 bit  – counter direction (0=down, 1=up)
GPIO_DDS_PHASE      = 523               # 32 bits – DDS phase word (controls frequency)
GPIO_LENGTH_TLAST   = 555               # 16 bits – samples per DMA frame

# ── DMA / DDR ────────────────────────────────────────────────────────────────
DMA_BASE_ADDR       = 0x40400000        # AXI-DMA base address in FPGA address space
DDR_ADDR            = 0x1ff00000        # Physical DDR address used as DMA destination/source
DMA_TRANSFER_SIZE   = 16 * 1024         # Transfer size in bytes (must match pc_server.py)
TCP_CHUNK_SIZE      = 16 * 1024         # TCP chunk size for sending data

# ── AXI DMA register offsets ─────────────────────────────────────────────────
S2MM_DMACR          = 0x30              # S2MM control register
S2MM_DMASR          = 0x34              # S2MM status register
S2MM_DA             = 0x48              # S2MM destination address
S2MM_LENGTH         = 0x58             # S2MM transfer length

# ── LED State Machine ─────────────────────────────────────────────────────────
# LED1 reflects capture status:  IDLE=blue, CAPTURING=green, ERROR=red
# LED2 reflects DDS activity:    OFF=off,   RUNNING=cyan,   SENDING=yellow
LED_IDLE            = {"led1": (0, 0, 1), "led2": (0, 0, 0)}   # blue / off
LED_CAPTURING       = {"led1": (0, 1, 0), "led2": (0, 1, 1)}   # green / cyan
LED_SENDING         = {"led1": (0, 1, 0), "led2": (1, 1, 0)}   # green / yellow
LED_ERROR           = {"led1": (1, 0, 0), "led2": (1, 0, 0)}   # red / red

#%% GPIO Helper Functions

def export_gpio(number):
    """Exports a GPIO so it is accessible via the Linux sysfs interface."""
    path = f"/sys/class/gpio/gpio{number}"
    if not os.path.exists(path):
        with open("/sys/class/gpio/export", "w") as f:
            f.write(str(number))
        time.sleep(0.05)
    return path

def unexport_gpio(number):
    """Releases a previously exported GPIO."""
    path = f"/sys/class/gpio/gpio{number}"
    if os.path.exists(path):
        with open("/sys/class/gpio/unexport", "w") as f:
            f.write(str(number))

def set_gpio_direction(gpio_path, direction="out"):
    """Sets the direction ('in' or 'out') of a sysfs GPIO."""
    with open(os.path.join(gpio_path, "direction"), "w") as f:
        f.write(direction)

def write_gpio_value(gpio_path, value):
    """Writes a logical 0 or 1 to a GPIO configured as output."""
    with open(os.path.join(gpio_path, "value"), "w") as f:
        f.write(str(int(bool(value))))

def export_gpio_block(base_gpio, bits=16, direction="out"):
    """Exports and configures a contiguous block of GPIOs as a bus."""
    gpio_paths = []
    for i in range(bits):
        path = export_gpio(base_gpio + i)
        set_gpio_direction(path, direction)
        gpio_paths.append(path)
    return gpio_paths

def unexport_gpio_block(base_gpio, bits):
    """Unexports a contiguous block of GPIOs."""
    for i in range(bits):
        unexport_gpio(base_gpio + i)

def write_gpio_block(gpio_paths, value):
    """Writes an integer value across a GPIO bus, LSB first."""
    for i, path in enumerate(gpio_paths):
        write_gpio_value(path, (value >> i) & 1)

#%% LED Helper Functions

def set_leds(led_paths, state):
    """
    Applies a color state dict to both LEDs.
    state format: {"led1": (R, G, B), "led2": (R, G, B)}
    led_paths format: {"led1": {"r": path, "g": path, "b": path},
                       "led2": {"r": path, "g": path, "b": path}}
    """
    for led_key in ("led1", "led2"):
        r, g, b = state[led_key]
        write_gpio_value(led_paths[led_key]["r"], r)
        write_gpio_value(led_paths[led_key]["g"], g)
        write_gpio_value(led_paths[led_key]["b"], b)

def setup_leds():
    """Exports and configures all six LED GPIO pins, returns path dict."""
    pins = {
        "led1": {
            "r": export_gpio(GPIO_LED1_RED),
            "g": export_gpio(GPIO_LED1_GREEN),
            "b": export_gpio(GPIO_LED1_BLUE),
        },
        "led2": {
            "r": export_gpio(GPIO_LED2_RED),
            "g": export_gpio(GPIO_LED2_GREEN),
            "b": export_gpio(GPIO_LED2_BLUE),
        },
    }
    for led in pins.values():
        for path in led.values():
            set_gpio_direction(path, "out")
    return pins

def teardown_leds():
    """Unexports all LED GPIO pins."""
    for num in (GPIO_LED1_RED, GPIO_LED1_GREEN, GPIO_LED1_BLUE,
                GPIO_LED2_RED, GPIO_LED2_GREEN, GPIO_LED2_BLUE):
        unexport_gpio(num)

#%% DMA Helper Functions

def dma_reg_read(dma, offset):
    """Reads a 32-bit little-endian register from the DMA memory map."""
    dma.seek(offset)
    return struct.unpack("<I", dma.read(4))[0]

def dma_reg_write(dma, offset, value):
    """Writes a 32-bit little-endian value to a DMA register."""
    dma.seek(offset)
    dma.write(struct.pack("<I", value))

def run_dma_capture(dma, dest_addr):
    """
    Executes a single S2MM DMA transfer:
      reset → idle → set destination → enable → write length → poll completion.
    Returns True on success, False on error or timeout.
    """
    # Reset the S2MM channel (bit 2 = soft reset)
    dma_reg_write(dma, S2MM_DMACR, 0x4)
    time.sleep(0.01)

    # Release reset, leave channel idle
    dma_reg_write(dma, S2MM_DMACR, 0x0)
    time.sleep(0.01)

    # Set DDR destination address
    dma_reg_write(dma, S2MM_DA, dest_addr)

    # Enable S2MM channel (RS bit = 1)
    dma_reg_write(dma, S2MM_DMACR, 0x1)

    # Kick off transfer by writing byte count
    dma_reg_write(dma, S2MM_LENGTH, DMA_TRANSFER_SIZE)

    # Poll DMASR until IOC_Irq (bit 12) or error (bits 4-7) or timeout
    t_start = time.time()
    while True:
        status = dma_reg_read(dma, S2MM_DMASR)

        if status & 0x1000:             # IOC_Irq: transfer complete
            return True

        if status & 0xF0:               # Error flags
            print(f"[DMA] Error – DMASR=0x{status:08X}")
            return False

        if time.time() - t_start > 10.0:
            print("[DMA] Timeout waiting for transfer completion")
            return False

        time.sleep(0.01)

#%% Data Transmission Function

def send_data_to_pc(pc_host, pc_port, ddr_addr):
    """
    Replicates dma_send.py exactly:
      1. Open DDR buffer via /dev/mem as read-only mmap.
      2. Retry connecting to the PC up to 10 times with 0.5 s delay between
         attempts — this tolerates the tkinter data server not being ready yet.
      3. Send 4-byte little-endian size header then payload in chunks.
    """
    # Open DDR buffer — keep file handle alive for the lifetime of the mmap
    dev_mem = open("/dev/mem", "rb")
    mem     = mmap.mmap(dev_mem.fileno(), DMA_TRANSFER_SIZE,
                        offset=ddr_addr, access=mmap.ACCESS_READ)

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # Retry loop — the PC listener might not be accept()ing yet
        connected   = False
        max_retries = 10
        for attempt in range(max_retries):
            try:
                sock.connect((pc_host, pc_port))
                connected = True
                break
            except ConnectionRefusedError:
                print(f"[NET] Connection refused (attempt {attempt+1}/{max_retries}), retrying...")
                time.sleep(0.5)
                # Need a fresh socket after a failed connect
                sock.close()
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

        if not connected:
            raise ConnectionRefusedError(
                f"Could not connect to {pc_host}:{pc_port} after {max_retries} attempts")

        # Header: total transfer size as uint32 little-endian (matches dma_send.py)
        sock.sendall(DMA_TRANSFER_SIZE.to_bytes(4, "little"))

        # Payload: send DDR buffer in chunks
        offset = 0
        while offset < DMA_TRANSFER_SIZE:
            chunk = mem[offset: offset + TCP_CHUNK_SIZE]
            if not chunk:
                break
            sock.sendall(chunk)
            offset += len(chunk)

        print(f"[NET] Sent {DMA_TRANSFER_SIZE} bytes to {pc_host}:{pc_port}")

    finally:
        sock.close()
        mem.close()
        dev_mem.close()

#%% Command Handler

def handle_capture(params, led_paths, dma):
    """
    Processes a 'capture' command from the PC:
      1. Apply DDS phase and counter direction via GPIO blocks.
      2. Wait for the signal MUX to settle.
      3. Run DMA capture into DDR.
      4. Send raw data to pc_server.py over TCP.

    Expected params keys:
      dds_phase    (int)  – phase word for the DDS Compiler AXI GPIO
      counter_dir  (int)  – 0=down, 1=up for the counter signal
      length_tlast (int)  – number of samples before TLAST assertion
    """
    dds_phase    = int(params.get("dds_phase",    1000))
    counter_dir  = int(params.get("counter_dir",  1))
    length_tlast = int(params.get("length_tlast", 4096))

    print(f"[CMD] Capture: dds_phase={dds_phase} counter_dir={counter_dir} length_tlast={length_tlast}")

    # ── Configure GPIOs ───────────────────────────────────────────────────────
    gpio_counter = export_gpio_block(GPIO_COUNTER_DIR,  bits=1,  direction="out")
    gpio_phase   = export_gpio_block(GPIO_DDS_PHASE,    bits=32, direction="out")
    gpio_tlast   = export_gpio_block(GPIO_LENGTH_TLAST, bits=16, direction="out")

    write_gpio_block(gpio_counter, counter_dir)
    write_gpio_block(gpio_phase,   dds_phase)
    write_gpio_block(gpio_tlast,   length_tlast)

    # Wait for at least one TLAST pulse so the MUX switches correctly
    time.sleep(0.1)

    # ── LED: capturing ────────────────────────────────────────────────────────
    set_leds(led_paths, LED_CAPTURING)

    # ── DMA Capture ───────────────────────────────────────────────────────────
    success = run_dma_capture(dma, DDR_ADDR)

    if not success:
        set_leds(led_paths, LED_ERROR)
        unexport_gpio_block(GPIO_COUNTER_DIR,  bits=1)
        unexport_gpio_block(GPIO_DDS_PHASE,    bits=32)
        unexport_gpio_block(GPIO_LENGTH_TLAST, bits=16)
        return {"status": "error", "message": "DMA transfer failed"}

    # ── LED: sending ──────────────────────────────────────────────────────────
    set_leds(led_paths, LED_SENDING)

    # ── Send data to PC ───────────────────────────────────────────────────────
    try:
        send_data_to_pc(PC_HOST, PC_DATA_PORT, DDR_ADDR)
    except Exception as e:
        print(f"[NET] Send failed: {e}")
        set_leds(led_paths, LED_ERROR)
        unexport_gpio_block(GPIO_COUNTER_DIR,  bits=1)
        unexport_gpio_block(GPIO_DDS_PHASE,    bits=32)
        unexport_gpio_block(GPIO_LENGTH_TLAST, bits=16)
        return {"status": "error", "message": str(e)}

    # ── LED: idle ─────────────────────────────────────────────────────────────
    set_leds(led_paths, LED_IDLE)

    # ── Release GPIO blocks ───────────────────────────────────────────────────
    unexport_gpio_block(GPIO_COUNTER_DIR,  bits=1)
    unexport_gpio_block(GPIO_DDS_PHASE,    bits=32)
    unexport_gpio_block(GPIO_LENGTH_TLAST, bits=16)

    return {"status": "ok", "bytes_sent": DMA_TRANSFER_SIZE}

#%% Client Session Handler

def handle_client(conn, addr, led_paths, dma, busy_lock):
    """
    Handles one TCP connection from pc_server.py.
    Protocol: newline-delimited JSON commands.
      → {"cmd": "capture", "params": {...}}
      ← {"status": "ok", ...}  or  {"status": "error", "message": "..."}
      → {"cmd": "ping"}
      ← {"status": "pong"}
    """
    print(f"[ORCH] Connected: {addr}")
    try:
        raw = b""
        while True:
            chunk = conn.recv(4096)
            if not chunk:
                break
            raw += chunk
            if b"\n" in raw:
                line, raw = raw.split(b"\n", 1)
                try:
                    msg = json.loads(line.decode())
                except json.JSONDecodeError:
                    conn.sendall(json.dumps({"status": "error",
                                             "message": "bad JSON"}).encode() + b"\n")
                    continue

                cmd = msg.get("cmd", "")

                if cmd == "ping":
                    conn.sendall(json.dumps({"status": "pong"}).encode() + b"\n")

                elif cmd == "capture":
                    # Reject if a capture is already running
                    if not busy_lock.acquire(blocking=False):
                        conn.sendall(json.dumps({"status": "busy"}).encode() + b"\n")
                        continue
                    try:
                        result = handle_capture(msg.get("params", {}), led_paths, dma)
                    finally:
                        busy_lock.release()
                    conn.sendall(json.dumps(result).encode() + b"\n")

                elif cmd == "set_leds":
                    # Direct LED control from PC dashboard
                    # params: {"led1": [R,G,B], "led2": [R,G,B]}
                    params = msg.get("params", {})
                    led1 = params.get("led1", [0, 0, 0])
                    led2 = params.get("led2", [0, 0, 0])
                    manual_state = {
                        "led1": tuple(led1),
                        "led2": tuple(led2),
                    }
                    set_leds(led_paths, manual_state)
                    print(f"[LED] Manual set → LED1={led1} LED2={led2}")
                    conn.sendall(json.dumps({"status": "ok"}).encode() + b"\n")

                else:
                    conn.sendall(json.dumps({"status": "error",
                                             "message": f"unknown cmd '{cmd}'"}).encode() + b"\n")
    except Exception as e:
        print(f"[ORCH] Session error: {e}")
    finally:
        conn.close()
        print(f"[ORCH] Disconnected: {addr}")

#%% Main Code

def main():
    print("=" * 60)
    print("  FPGA Orchestrator  –  Eclypse Z7 / PetaLinux")
    print("=" * 60)

    # ── Setup LEDs ────────────────────────────────────────────────────────────
    led_paths = setup_leds()
    set_leds(led_paths, LED_IDLE)
    print("[INIT] LEDs configured – IDLE (blue)")

    # ── Open AXI-DMA register map ─────────────────────────────────────────────
    dev_mem = open("/dev/mem", "r+b")
    dma     = mmap.mmap(dev_mem.fileno(), 0x10000, offset=DMA_BASE_ADDR)
    print(f"[INIT] DMA mapped at 0x{DMA_BASE_ADDR:08X}")

    # ── One lock prevents concurrent DMA captures ─────────────────────────────
    busy_lock = threading.Lock()

    # ── TCP server loop ───────────────────────────────────────────────────────
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((ORCH_HOST, ORCH_PORT))
    srv.listen(4)
    print(f"[ORCH] Listening on {ORCH_HOST}:{ORCH_PORT}  (Ctrl+C to stop)")

    try:
        while True:
            conn, addr = srv.accept()
            t = threading.Thread(target=handle_client,
                                 args=(conn, addr, led_paths, dma, busy_lock),
                                 daemon=True)
            t.start()

    except KeyboardInterrupt:
        print("\n[ORCH] Shutting down...")

    finally:
        srv.close()
        dma.close()
        dev_mem.close()
        teardown_leds()
        print("[ORCH] Cleanup complete. Bye!")

if __name__ == "__main__":
    main()