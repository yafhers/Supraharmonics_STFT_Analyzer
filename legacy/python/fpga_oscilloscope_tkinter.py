#%% Libraries

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import queue
import socket
import struct
import json
import time
import numpy as np
import csv
import os
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

#%% Definitions

# ── FPGA Orchestrator ─────────────────────────────────────────────────────────
FPGA_HOST           = "192.168.18.47"   # IP of the Eclypse Z7 running PetaLinux
FPGA_ORCH_PORT      = 5002              # Port where fpga_orchestrator.py listens

# ── Data Reception ────────────────────────────────────────────────────────────
DATA_LISTEN_HOST    = "0.0.0.0"
DATA_LISTEN_PORT    = 5001              # Port where the FPGA sends raw ADC data
TCP_CHUNK_SIZE      = 16 * 1024         # Must match dma_send.py

# ── UI Theme ──────────────────────────────────────────────────────────────────
BG          = "#050a0e"
PANEL       = "#0a1520"
BORDER      = "#0d2235"
CH1_COLOR   = "#00f5c8"
CH2_COLOR   = "#ff6b35"
ACCENT      = "#00b4d8"
TXT         = "#cdd6e0"
TXT_DIM     = "#4a6278"
OK_COLOR    = "#22c55e"
ERR_COLOR   = "#ef4444"

# ── LED Color Presets ─────────────────────────────────────────────────────────
LED_PRESETS = [
    ("OFF",  (0, 0, 0), "#555555"),
    ("RED",  (1, 0, 0), "#ff4040"),
    ("GRN",  (0, 1, 0), "#40ff40"),
    ("BLU",  (0, 0, 1), "#4080ff"),
    ("YEL",  (1, 1, 0), "#ffdd00"),
    ("CYN",  (0, 1, 1), "#00ffee"),
    ("MAG",  (1, 0, 1), "#ff00cc"),
    ("WHT",  (1, 1, 1), "#ffffff"),
]

#%% ADC Data Helper Functions

def extract_channels(raw_bytes):
    """
    Identical to tcp_server.py:
      CH1 = bits[31:16], CH2 = bits[15:0], both int16 signed.
    """
    raw = np.frombuffer(raw_bytes, dtype=np.uint32)
    ch1 = (raw >> 16).astype(np.uint16).view(np.int16)
    ch2 = (raw & 0xFFFF).astype(np.uint16).view(np.int16)
    return ch1, ch2

def compute_statistics(arr):
    a = np.array(arr, dtype=np.int32)
    return {
        "min":  int(a.min()),
        "max":  int(a.max()),
        "mean": float(round(a.mean(), 2)),
        "pp":   int(a.max() - a.min()),
    }

#%% Network Functions

def send_command_to_fpga(cmd, params=None):
    """
    Short-lived TCP connection to fpga_orchestrator.py.
    Sends one JSON command, reads one JSON reply.
    """
    msg = json.dumps({"cmd": cmd, "params": params or {}}) + "\n"
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(15.0)
        s.connect((FPGA_HOST, FPGA_ORCH_PORT))
        s.sendall(msg.encode())
        resp = b""
        while b"\n" not in resp:
            chunk = s.recv(256)
            if not chunk:
                break
            resp += chunk
        s.close()
        return json.loads(resp.strip())
    except ConnectionRefusedError:
        return {"status": "error",
                "message": f"FPGA unreachable at {FPGA_HOST}:{FPGA_ORCH_PORT}"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

def receive_buffer(conn):
    """
    Identical to tcp_server.py receive_buffer():
      read 4-byte header → loop recv until complete.
    """
    header = conn.recv(4)
    if len(header) < 4:
        raise ValueError("Incomplete header")
    bufsize = struct.unpack("<I", header)[0]
    print(f"[DATA] Expecting {bufsize} bytes...")
    received = bytearray()
    while len(received) < bufsize:
        chunk = conn.recv(TCP_CHUNK_SIZE)
        if not chunk:
            break
        received.extend(chunk)
    print(f"[DATA] Received {len(received)} bytes")
    if len(received) != bufsize:
        raise ValueError(f"Got {len(received)}/{bufsize} bytes")
    return bytes(received)

def force_close_port(port):
    """
    Opens and immediately closes a socket on the port to flush any
    lingering TIME_WAIT state before binding again.
    """
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", port))
        s.close()
    except Exception:
        pass

#%% Main Application Class

class FPGAOscilloscopeApp:
    """
    Tkinter oscilloscope for Eclypse Z7.

    Capture flow:
      1. PC opens server socket on :5001 (SO_REUSEADDR so no port conflicts).
      2. PC sends {"cmd":"capture",...} to fpga_orchestrator.py on :5002.
      3. Orchestrator runs DMA, then connects to PC:5001 and sends data,
         then replies {"status":"ok"}.
      4. PC's server accepts the connection and calls receive_buffer()
         — identical to tcp_server.py.
      5. Raw bytes are put into self._data_queue.
      6. Main loop polls the queue every 50 ms via root.after() and draws
         when data arrives — this is the safe way to update tkinter/matplotlib
         from a background thread.
    """

    def __init__(self, root):
        self.root = root
        self.root.title("Eclypse Z7 - FPGA Oscilloscope")
        self.root.configure(bg=BG)
        self.root.minsize(1000, 600)

        self.ch1_data      = np.array([], dtype=np.int16)
        self.ch2_data      = np.array([], dtype=np.int16)
        self.capture_count = 0
        self.is_busy       = False
        self.led_state     = {"led1": (0, 0, 0), "led2": (0, 0, 0)}

        # Queue used to pass raw bytes from the worker thread to the main loop
        self._data_queue   = queue.Queue()

        self._build_ui()

        # Poll the queue every 50 ms — safe way to update GUI from threads
        self._poll_queue()

    # =========================================================================
    # Queue polling — runs on main thread via root.after()
    # =========================================================================

    def _poll_queue(self):
        """
        Checks the data queue every 50 ms.
        When raw bytes arrive, processes and draws them on the main thread.
        This avoids all root.after() calls from worker threads.
        """
        try:
            item = self._data_queue.get_nowait()

            if item["type"] == "data":
                self._process_and_draw(item["raw"])

            elif item["type"] == "status":
                self._status_var.set(item["msg"])
                if item.get("busy_done"):
                    self._set_busy(False)

            elif item["type"] == "error":
                self._status_var.set(item["msg"])
                self._set_busy(False)

        except queue.Empty:
            pass

        # Schedule next poll
        self.root.after(50, self._poll_queue)

    def _post_status(self, msg, busy_done=False):
        """Thread-safe: posts a status message to the main loop via queue."""
        self._data_queue.put({"type": "status", "msg": msg,
                              "busy_done": busy_done})

    def _post_error(self, msg):
        """Thread-safe: posts an error message and releases busy state."""
        self._data_queue.put({"type": "error", "msg": msg})

    def _post_data(self, raw_bytes):
        """Thread-safe: posts raw ADC bytes for processing on main thread."""
        self._data_queue.put({"type": "data", "raw": raw_bytes})

    # =========================================================================
    # UI Construction
    # =========================================================================

    def _build_ui(self):
        self._build_toolbar()
        paned = tk.PanedWindow(self.root, orient=tk.HORIZONTAL,
                               bg=BG, sashwidth=5, sashrelief="flat")
        paned.pack(fill=tk.BOTH, expand=True)
        paned.add(self._build_left_panel(paned),  minsize=270)
        paned.add(self._build_right_panel(paned), minsize=500)
        paned.sash_place(0, 290, 0)
        self._build_statusbar()

    def _build_toolbar(self):
        bar = tk.Frame(self.root, bg=PANEL, height=44)
        bar.pack(fill=tk.X)
        bar.pack_propagate(False)
        tk.Label(bar, text="ECLYPSE Z7  //  OSCILLOSCOPE",
                 bg=PANEL, fg=ACCENT,
                 font=("Courier", 13, "bold")).pack(side=tk.LEFT, padx=16, pady=10)
        self.counter_var = tk.StringVar(value="000")
        tk.Label(bar, textvariable=self.counter_var,
                 bg=PANEL, fg=ACCENT,
                 font=("Courier", 20, "bold")).pack(side=tk.RIGHT, padx=16)
        tk.Label(bar, text="CAPTURES", bg=PANEL, fg=TXT_DIM,
                 font=("Courier", 8)).pack(side=tk.RIGHT)

    def _build_left_panel(self, parent):
        outer  = tk.Frame(parent, bg=PANEL, width=290)
        canvas = tk.Canvas(outer, bg=PANEL, highlightthickness=0)
        scroll = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        inner  = tk.Frame(canvas, bg=PANEL)
        inner.bind("<Configure>",
                   lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        p = {"padx": 12, "pady": 3}

        # CH1
        self._sep(inner, "CH1  -  COUNTER")
        dir_row = tk.Frame(inner, bg=PANEL)
        dir_row.pack(fill=tk.X, **p)
        tk.Label(dir_row, text="Direction", bg=PANEL, fg=TXT_DIM,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        self.counter_dir = tk.IntVar(value=1)
        self._btn_down = tk.Radiobutton(
            dir_row, text="DOWN", variable=self.counter_dir, value=0,
            bg=PANEL, fg=TXT_DIM, selectcolor=PANEL, activebackground=PANEL,
            font=("Courier", 10), indicatoron=0, relief="flat",
            command=self._refresh_dir_colors)
        self._btn_up = tk.Radiobutton(
            dir_row, text="UP", variable=self.counter_dir, value=1,
            bg=PANEL, fg=CH1_COLOR, selectcolor=PANEL, activebackground=PANEL,
            font=("Courier", 10), indicatoron=0, relief="flat",
            command=self._refresh_dir_colors)
        self._btn_down.pack(side=tk.RIGHT, padx=2)
        self._btn_up.pack(side=tk.RIGHT, padx=2)

        # CH2
        self._sep(inner, "CH2  -  DDS COMPILER")
        ph_hdr = tk.Frame(inner, bg=PANEL)
        ph_hdr.pack(fill=tk.X, **p)
        tk.Label(ph_hdr, text="Phase Word", bg=PANEL, fg=TXT_DIM,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        self._phase_lbl = tk.Label(ph_hdr, text="1000", bg=PANEL, fg=CH2_COLOR,
                                   font=("Courier", 11, "bold"))
        self._phase_lbl.pack(side=tk.RIGHT)
        self.dds_phase = tk.IntVar(value=1000)
        tk.Scale(inner, variable=self.dds_phase, from_=100, to=65535,
                 orient=tk.HORIZONTAL, bg=PANEL, fg=CH2_COLOR,
                 troughcolor=BORDER, highlightthickness=0, bd=0,
                 showvalue=False,
                 command=self._on_phase_change).pack(fill=tk.X, padx=12)
        self._freq_lbl = tk.Label(inner, text="Est. freq: -",
                                  bg=PANEL, fg=TXT_DIM, font=("Courier", 9))
        self._freq_lbl.pack(fill=tk.X, padx=12)

        # Frame settings
        self._sep(inner, "FRAME SETTINGS")
        tl_hdr = tk.Frame(inner, bg=PANEL)
        tl_hdr.pack(fill=tk.X, **p)
        tk.Label(tl_hdr, text="Samples / frame", bg=PANEL, fg=TXT_DIM,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        self._tlast_lbl = tk.Label(tl_hdr, text="4096", bg=PANEL, fg=ACCENT,
                                   font=("Courier", 11, "bold"))
        self._tlast_lbl.pack(side=tk.RIGHT)
        self.length_tlast = tk.IntVar(value=4096)
        tk.Scale(inner, variable=self.length_tlast, from_=256, to=4096,
                 orient=tk.HORIZONTAL, bg=PANEL, fg=ACCENT,
                 troughcolor=BORDER, highlightthickness=0, bd=0, showvalue=False,
                 command=lambda v: self._tlast_lbl.config(text=str(int(float(v))))
                 ).pack(fill=tk.X, padx=12)

        pn_hdr = tk.Frame(inner, bg=PANEL)
        pn_hdr.pack(fill=tk.X, **p)
        tk.Label(pn_hdr, text="Samples to plot", bg=PANEL, fg=TXT_DIM,
                 font=("Courier", 10)).pack(side=tk.LEFT)
        self._plotn_lbl = tk.Label(pn_hdr, text="2048", bg=PANEL, fg=ACCENT,
                                   font=("Courier", 11, "bold"))
        self._plotn_lbl.pack(side=tk.RIGHT)
        self.plot_n = tk.IntVar(value=2048)
        tk.Scale(inner, variable=self.plot_n, from_=128, to=4096,
                 orient=tk.HORIZONTAL, bg=PANEL, fg=ACCENT,
                 troughcolor=BORDER, highlightthickness=0, bd=0, showvalue=False,
                 command=self._on_plotn_change).pack(fill=tk.X, padx=12)

        # Trigger
        self._sep(inner, "TRIGGER")
        self.btn_capture = tk.Button(
            inner, text="CAPTURE",
            bg=ACCENT, fg="#000000",
            font=("Courier", 12, "bold"),
            relief="flat", pady=10,
            command=self._trigger_capture)
        self.btn_capture.pack(fill=tk.X, padx=12, pady=(4, 2))
        tk.Button(inner, text="SAVE CSV",
                  bg=PANEL, fg=TXT_DIM,
                  font=("Courier", 10), relief="flat", pady=6,
                  command=self._save_csv).pack(fill=tk.X, padx=12, pady=2)

        # LED Control
        self._sep(inner, "FPGA LED CONTROL")
        self._build_led_block(inner, led_num=1, label="LED 1")
        self._build_led_block(inner, led_num=2, label="LED 2")
        tk.Button(inner, text="ALL OFF",
                  bg=PANEL, fg=TXT_DIM,
                  font=("Courier", 10), relief="flat", pady=5,
                  command=self._all_leds_off).pack(fill=tk.X, padx=12, pady=(2, 4))

        # Statistics
        self._sep(inner, "STATISTICS")
        self._build_stats(inner)
        return outer

    def _build_led_block(self, parent, led_num, label):
        frame = tk.LabelFrame(parent, text=f"  {label}  ",
                              bg=PANEL, fg=TXT_DIM, font=("Courier", 9),
                              relief="flat", highlightbackground=BORDER,
                              highlightthickness=1)
        frame.pack(fill=tk.X, padx=12, pady=3)

        dot_row = tk.Frame(frame, bg=PANEL)
        dot_row.pack(fill=tk.X, padx=8, pady=(6, 2))
        dots = {}
        for ch, col_on, col_off in [("r","#ff2020","#2a0808"),
                                     ("g","#20ff20","#082a08"),
                                     ("b","#2060ff","#080828")]:
            lbl = tk.Label(dot_row, text="●", bg=PANEL, fg=col_off,
                           font=("Courier", 20))
            lbl.pack(side=tk.LEFT, padx=6)
            dots[ch] = {"lbl": lbl, "on": col_on, "off": col_off}
        setattr(self, f"_dots_{led_num}", dots)

        tog_row = tk.Frame(frame, bg=PANEL)
        tog_row.pack(fill=tk.X, padx=8, pady=2)
        for ch, fg_color in [("r","#ff6060"),("g","#60ff60"),("b","#6090ff")]:
            btn = tk.Button(tog_row, text=ch.upper(),
                            bg=BORDER, fg=fg_color,
                            font=("Courier", 11, "bold"),
                            relief="flat", width=4,
                            command=lambda c=ch, n=led_num: self._toggle_channel(n, c))
            btn.pack(side=tk.LEFT, padx=2)
            setattr(self, f"_togbtn_{led_num}_{ch}", btn)
        tk.Button(tog_row, text="OFF", bg=BORDER, fg=TXT_DIM,
                  font=("Courier", 10), relief="flat",
                  command=lambda n=led_num: self._apply_preset(n, (0,0,0))
                  ).pack(side=tk.LEFT, padx=2)

        pre_row = tk.Frame(frame, bg=PANEL)
        pre_row.pack(fill=tk.X, padx=8, pady=(2,8))
        for name, rgb, hex_col in LED_PRESETS:
            tk.Button(pre_row, text=name, bg=BORDER, fg=hex_col,
                      font=("Courier", 8), relief="flat",
                      command=lambda r=rgb, n=led_num: self._apply_preset(n, r)
                      ).pack(side=tk.LEFT, padx=1, ipady=2)

    def _build_stats(self, parent):
        frame = tk.Frame(parent, bg=PANEL)
        frame.pack(fill=tk.X, padx=12, pady=4)
        self._sv = {}
        for col, ch, color in [(0,"ch1",CH1_COLOR),(1,"ch2",CH2_COLOR)]:
            box = tk.Frame(frame, bg=BG)
            box.grid(row=0, column=col, padx=3, sticky="nsew")
            frame.columnconfigure(col, weight=1)
            tk.Label(box, text=ch.upper(), bg=BG, fg=color,
                     font=("Courier", 10, "bold")).pack(pady=(4,2))
            self._sv[ch] = {}
            for stat in ("min","max","mean","p-p"):
                row = tk.Frame(box, bg=BG)
                row.pack(fill=tk.X, padx=6)
                tk.Label(row, text=f"{stat:<5}", bg=BG, fg=TXT_DIM,
                         font=("Courier", 9)).pack(side=tk.LEFT)
                var = tk.StringVar(value="-")
                tk.Label(row, textvariable=var, bg=BG, fg=TXT,
                         font=("Courier", 9)).pack(side=tk.RIGHT)
                self._sv[ch][stat] = var
            tk.Frame(box, bg=BG, height=4).pack()

    def _build_right_panel(self, parent):
        frame = tk.Frame(parent, bg=BG)
        matplotlib.rcParams.update({
            "figure.facecolor": BG, "axes.facecolor": "#070d12",
            "axes.edgecolor": BORDER, "axes.labelcolor": TXT_DIM,
            "xtick.color": TXT_DIM, "ytick.color": TXT_DIM,
            "grid.color": BORDER, "grid.linestyle": "--",
            "grid.alpha": 0.5, "lines.linewidth": 1.0,
        })
        self.fig = Figure(figsize=(9, 6), dpi=96)
        self.fig.patch.set_facecolor(BG)
        self.fig.subplots_adjust(hspace=0.4, left=0.08,
                                 right=0.97, top=0.94, bottom=0.08)
        self.ax1 = self.fig.add_subplot(2, 1, 1)
        self.ax2 = self.fig.add_subplot(2, 1, 2)
        for ax, title, color in [
            (self.ax1, "CH1  -  Counter Signal",      CH1_COLOR),
            (self.ax2, "CH2  -  DDS Compiler Output", CH2_COLOR),
        ]:
            ax.set_title(title, color=color, fontsize=9, loc="left", pad=4)
            ax.set_ylabel("ADC counts", fontsize=8)
            ax.grid(True)
        self.ax2.set_xlabel("Sample index", fontsize=8)
        self.canvas_mpl = FigureCanvasTkAgg(self.fig, master=frame)
        self.canvas_mpl.get_tk_widget().pack(fill=tk.BOTH, expand=True,
                                             padx=4, pady=4)
        return frame

    def _build_statusbar(self):
        bar = tk.Frame(self.root, bg=PANEL, height=24)
        bar.pack(fill=tk.X, side=tk.BOTTOM)
        bar.pack_propagate(False)
        self._sample_info = tk.StringVar(value="-")
        tk.Label(bar, textvariable=self._sample_info,
                 bg=PANEL, fg=TXT_DIM, font=("Courier", 9)).pack(side=tk.RIGHT, padx=12)
        self._status_var = tk.StringVar(value="Ready")
        tk.Label(bar, textvariable=self._status_var,
                 bg=PANEL, fg=ACCENT, font=("Courier", 9)).pack(side=tk.LEFT, padx=12)

    # =========================================================================
    # UI helpers
    # =========================================================================

    def _sep(self, parent, text):
        f = tk.Frame(parent, bg=PANEL)
        f.pack(fill=tk.X, padx=12, pady=(10, 2))
        tk.Label(f, text=text, bg=PANEL, fg=TXT_DIM,
                 font=("Courier", 8)).pack(side=tk.LEFT)
        tk.Frame(f, bg=BORDER, height=1).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))

    def _set_busy(self, busy):
        self.is_busy = busy
        state = tk.DISABLED if busy else tk.NORMAL
        self.btn_capture.config(state=state)

    def _refresh_dir_colors(self):
        v = self.counter_dir.get()
        self._btn_down.config(fg=CH1_COLOR if v == 0 else TXT_DIM)
        self._btn_up.config(fg=CH1_COLOR   if v == 1 else TXT_DIM)

    def _on_phase_change(self, val):
        v = int(float(val))
        self._phase_lbl.config(text=str(v))
        khz = (v / 4294967296) * 100e6 / 1e3
        self._freq_lbl.config(text=f"Est. freq: ~{khz:.1f} kHz")

    def _on_plotn_change(self, val):
        self._plotn_lbl.config(text=str(int(float(val))))
        if self.ch1_data.size:
            self._draw_plots()

    # =========================================================================
    # LED Control
    # =========================================================================

    def _refresh_led_dots(self, led_num):
        rgb  = self.led_state[f"led{led_num}"]
        dots = getattr(self, f"_dots_{led_num}")
        for ch_idx, ch in enumerate(("r","g","b")):
            d = dots[ch]
            d["lbl"].config(fg=d["on"] if rgb[ch_idx] else d["off"])
            btn = getattr(self, f"_togbtn_{led_num}_{ch}", None)
            if btn:
                btn.config(bg=ACCENT if rgb[ch_idx] else BORDER)

    def _toggle_channel(self, led_num, ch):
        idx = {"r":0,"g":1,"b":2}[ch]
        rgb = list(self.led_state[f"led{led_num}"])
        rgb[idx] = 1 - rgb[idx]
        self.led_state[f"led{led_num}"] = tuple(rgb)
        self._refresh_led_dots(led_num)
        threading.Thread(target=send_command_to_fpga,
                         args=("set_leds",),
                         kwargs={"params": {"led1": list(self.led_state["led1"]),
                                            "led2": list(self.led_state["led2"])}},
                         daemon=True).start()

    def _apply_preset(self, led_num, rgb):
        self.led_state[f"led{led_num}"] = tuple(rgb)
        self._refresh_led_dots(led_num)
        threading.Thread(target=send_command_to_fpga,
                         args=("set_leds",),
                         kwargs={"params": {"led1": list(self.led_state["led1"]),
                                            "led2": list(self.led_state["led2"])}},
                         daemon=True).start()

    def _all_leds_off(self):
        self.led_state = {"led1":(0,0,0), "led2":(0,0,0)}
        self._refresh_led_dots(1)
        self._refresh_led_dots(2)
        threading.Thread(target=send_command_to_fpga,
                         args=("set_leds",),
                         kwargs={"params": {"led1":[0,0,0], "led2":[0,0,0]}},
                         daemon=True).start()

    # =========================================================================
    # Capture Flow
    # =========================================================================

    def _trigger_capture(self):
        if self.is_busy:
            return
        self._set_busy(True)
        self._status_var.set("Starting capture...")
        threading.Thread(target=self._capture_worker, daemon=True).start()

    def _capture_worker(self):
        """
        Worker thread — never touches tkinter or matplotlib directly.
        All GUI updates go through self._data_queue, read by _poll_queue()
        on the main thread every 50 ms.

        Flow:
          1. Open server socket :5001 with SO_REUSEADDR (no port conflicts).
          2. Send capture command to fpga_orchestrator.py.
          3. accept() the FPGA connection and receive_buffer().
          4. Put raw bytes in the queue for the main thread to draw.
        """
        # ── Step 1: bind server socket ────────────────────────────────────────
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            srv.bind((DATA_LISTEN_HOST, DATA_LISTEN_PORT))
            srv.listen(1)
            srv.settimeout(20.0)
        except OSError as e:
            self._post_error(f"Port {DATA_LISTEN_PORT} busy: {e} — restart the app")
            return

        # ── Step 2: send capture command to orchestrator ──────────────────────
        params = {
            "dds_phase":    self.dds_phase.get(),
            "counter_dir":  self.counter_dir.get(),
            "length_tlast": self.length_tlast.get(),
        }
        self._post_status(f"Sent capture command (phase={params['dds_phase']})...")
        print(f"[CMD] Sending capture: {params}")

        result = send_command_to_fpga("capture", params)
        print(f"[CMD] Orchestrator replied: {result}")

        if result.get("status") != "ok":
            srv.close()
            self._post_error(f"FPGA error: {result.get('message', '?')}")
            return

        # ── Step 3: accept FPGA connection and receive data ───────────────────
        # The orchestrator already sent the data before replying "ok",
        # so the connection may already be waiting in the accept queue.
        self._post_status("Receiving ADC data from FPGA...")
        try:
            conn, addr = srv.accept()
            print(f"[DATA] Connected from {addr}")
            with conn:
                raw = receive_buffer(conn)
        except socket.timeout:
            srv.close()
            self._post_error("Timeout: FPGA did not connect to :5001 within 20 s")
            return
        except Exception as e:
            srv.close()
            self._post_error(f"Receive error: {e}")
            return
        finally:
            srv.close()

        # ── Step 4: send to main thread via queue ─────────────────────────────
        print("[DATA] Posting data to main thread queue")
        self._post_data(raw)

    # =========================================================================
    # Draw (runs on main thread via _poll_queue)
    # =========================================================================

    def _process_and_draw(self, raw_bytes):
        """Called by _poll_queue on the main thread — safe to touch GUI."""
        ch1, ch2 = extract_channels(raw_bytes)
        self.ch1_data = ch1
        self.ch2_data = ch2
        self.capture_count += 1

        self._draw_plots()
        self._update_stats(ch1, ch2)

        ts = time.strftime("%H:%M:%S")
        self.counter_var.set(str(self.capture_count).zfill(3))
        self._sample_info.set(f"{len(ch1)} samples/ch  *  {ts}")
        self._status_var.set(
            f"Capture #{self.capture_count} OK  —  {len(ch1)} samples per channel")
        self._set_busy(False)

        # Restore user LED choice after orchestrator set them to idle
        threading.Thread(target=send_command_to_fpga,
                         args=("set_leds",),
                         kwargs={"params": {"led1": list(self.led_state["led1"]),
                                            "led2": list(self.led_state["led2"])}},
                         daemon=True).start()

    def _draw_plots(self):
        n = self.plot_n.get()
        self.ax1.cla()
        self.ax2.cla()

        self.ax1.plot(self.ch1_data[:n], color=CH1_COLOR, linewidth=0.8)
        self.ax1.set_title("CH1  -  Counter Signal",
                           color=CH1_COLOR, fontsize=9, loc="left", pad=4)
        self.ax1.set_ylabel("ADC counts", fontsize=8)
        self.ax1.grid(True)

        self.ax2.plot(self.ch2_data[:n], color=CH2_COLOR, linewidth=0.8)
        self.ax2.set_title("CH2  -  DDS Compiler Output",
                           color=CH2_COLOR, fontsize=9, loc="left", pad=4)
        self.ax2.set_ylabel("ADC counts", fontsize=8)
        self.ax2.set_xlabel("Sample index", fontsize=8)
        self.ax2.grid(True)

        self.fig.canvas.draw()

    def _update_stats(self, ch1, ch2):
        for ch_key, data in [("ch1", ch1), ("ch2", ch2)]:
            s = compute_statistics(data)
            self._sv[ch_key]["min"].set(str(s["min"]))
            self._sv[ch_key]["max"].set(str(s["max"]))
            self._sv[ch_key]["mean"].set(str(s["mean"]))
            self._sv[ch_key]["p-p"].set(str(s["pp"]))

    # =========================================================================
    # CSV Export
    # =========================================================================

    def _save_csv(self):
        if not self.ch1_data.size:
            messagebox.showwarning("No data", "Run a capture first.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialfile=f"fpga_capture_{int(time.time())}.csv",
        )
        if not path:
            return
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["sample", "ch1", "ch2"])
            for i, (v1, v2) in enumerate(zip(self.ch1_data, self.ch2_data)):
                w.writerow([i, int(v1), int(v2)])
        self._status_var.set(f"Saved: {os.path.basename(path)}")

#%% Entry Point

def main():
    root = tk.Tk()
    try:
        root.tk_setPalette(background=BG, foreground=TXT,
                           activeBackground=PANEL, activeForeground=TXT)
    except Exception:
        pass
    FPGAOscilloscopeApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()