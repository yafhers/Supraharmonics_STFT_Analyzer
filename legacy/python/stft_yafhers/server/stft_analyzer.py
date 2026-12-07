#!/usr/bin/env python3

#%% Libraries

import datetime
import struct
import numpy as np
import matplotlib
matplotlib.use("TkAgg")
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

#%% Definitions

# Signal Parameters
FFT_SIZE        = 3592          # Number of frequency bins per FFT frame
FREQ_RES        = 50            # Frequency resolution per bin (50 Hz)

# Plot
FREQ_XLIM       = 150           # Default x-axis limit in kHz (CISPR Band A)
COLORS          = ['red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'gray']

#%% Functions

# Read and deserialize a Max-Hold .bin file produced by stft_server.py
# Format: [4 bytes: n_bins little-endian] [n_bins x 4 bytes: ch1 float32] [n_bins x 4 bytes: ch2 float32]
def load_max_hold(filepath):
    with open(filepath, 'rb') as f:
        n_bins  = struct.unpack('<I', f.read(4))[0]
        ch1     = np.frombuffer(f.read(n_bins * 4), dtype=np.float32).copy()
        ch2     = np.frombuffer(f.read(n_bins * 4), dtype=np.float32).copy()
    freqs = np.arange(n_bins) * FREQ_RES
    return freqs, ch1, ch2

# Build a matplotlib figure with a navigation toolbar inside a notebook tab
def build_plot_tab(notebook, title, figsize=(8, 5)):
    frame = ttk.Frame(notebook)
    notebook.add(frame, text=title)
    fig = Figure(figsize=figsize)

    toolbar_frame = tk.Frame(frame)
    toolbar_frame.pack(side=tk.TOP, fill=tk.X)

    canvas_frame = tk.Frame(frame)
    canvas_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=1)

    ax      = fig.add_subplot(111)
    canvas  = FigureCanvasTkAgg(fig, master=canvas_frame)
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=1)
    NavigationToolbar2Tk(canvas, toolbar_frame)

    return frame, fig, ax, canvas

# Compute smart Y limits based only on data within the visible X range
def compute_ylim(freqs_khz, datasets, margin_pct=0.05):
    idx_xlim    = np.searchsorted(freqs_khz, FREQ_XLIM)
    visible     = [d[:idx_xlim] for d in datasets if d is not None]
    if not visible:
        return None, None
    data_min    = min(np.min(v) for v in visible)
    data_max    = max(np.max(v) for v in visible)
    margin      = (data_max - data_min) * margin_pct
    return data_min - margin, data_max + margin

#%% Main Application

class EmiAnalyzer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("EMI Max-Hold Analyzer")
        self.geometry("1000x650")

        # Internal state
        self.filename       = None
        self.last_freqs     = None
        self.last_ch1       = None
        self.last_ch2       = None
        self.last_ylabel    = None
        self.recorded_spectra = []

        self.build_controls()
        self.build_tabs()

    # ------------------------------------------------------------------ #
    # Control panels                                                       #
    # ------------------------------------------------------------------ #

    def build_controls(self):
        # Row 1: file and display controls
        frm1 = tk.Frame(self)
        frm1.pack(fill=tk.X, padx=8, pady=(6, 2))

        tk.Button(frm1, text="Open file...", command=self.open_file).pack(side=tk.LEFT)

        self._combo(frm1, "Unit:",    "unit_var",    "Volts", ["Volts", "dB"],                    width=6)
        self._combo(frm1, "Channel:", "channel_var", "Both",  ["Both", "Channel 1", "Channel 2"], width=10)

        self._entry(frm1, "Label:",   "label_size_var",  "10", width=3)
        self._entry(frm1, "Legend:",  "legend_size_var", "8",  width=3)
        self._entry(frm1, "Ticks:",   "tick_size_var",   "8",  width=3)

        self._entry(frm1, "Ymin:",    "ymin_var",        "",   width=6)
        self._entry(frm1, "Ymax:",    "ymax_var",        "",   width=6)

        self.gain_freq_var = tk.BooleanVar(value=False)
        tk.Checkbutton(frm1, text="Freq normalization gain", variable=self.gain_freq_var).pack(side=tk.LEFT, padx=6)
        self._entry(frm1, "Tp (s):", "tp_var", "0.92e-6", width=8)

        # Row 2: action buttons
        frm2 = tk.Frame(self)
        frm2.pack(fill=tk.X, padx=8, pady=(0, 6))

        self.plot_btn   = tk.Button(frm2, text="Plot",                 command=self.plot,             state=tk.DISABLED,  bg="lightblue")
        self.record_btn = tk.Button(frm2, text="Record",               command=self.record_spectrum,  state=tk.DISABLED,  bg="lightgreen")
        self.stats_btn  = tk.Button(frm2, text="Calculate Statistics", command=self.calculate_stats,  state=tk.DISABLED,  bg="lightyellow")
        self.clear_btn  = tk.Button(frm2, text="Clear",                command=self.clear_recorded,   state=tk.NORMAL,    bg="lightcoral")
        for btn in [self.plot_btn, self.record_btn, self.stats_btn, self.clear_btn]:
            btn.pack(side=tk.LEFT, padx=4)

        # Info row
        info_frame = tk.Frame(self)
        info_frame.pack(fill=tk.X, padx=8)
        self.info_lbl = tk.Label(info_frame, text="No file opened.")
        self.info_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)
        tk.Label(info_frame, text="Save label:").pack(side=tk.LEFT, padx=(6, 2))
        self.save_label_var = tk.StringVar(value="")
        tk.Entry(info_frame, width=20, textvariable=self.save_label_var).pack(side=tk.LEFT)

    def _combo(self, parent, label, attr, default, values, width=10):
        tk.Label(parent, text=label).pack(side=tk.LEFT, padx=(6, 2))
        var = tk.StringVar(value=default)
        setattr(self, attr, var)
        ttk.Combobox(parent, textvariable=var, values=values, width=width, state='readonly').pack(side=tk.LEFT, padx=2)

    def _entry(self, parent, label, attr, default, width=6):
        if label:
            tk.Label(parent, text=label).pack(side=tk.LEFT, padx=(6, 2))
        var = tk.StringVar(value=default)
        setattr(self, attr, var)
        tk.Entry(parent, textvariable=var, width=width).pack(side=tk.LEFT, padx=2)

    # ------------------------------------------------------------------ #
    # Tabs                                                                 #
    # ------------------------------------------------------------------ #

    def build_tabs(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=1, padx=8, pady=8)

        _, self.fig3, self.ax3_1, self.canvas3 = build_plot_tab(self.notebook, "1. Max-Hold Spectrum")
        _, self.fig4, self.ax4_1, self.canvas4 = build_plot_tab(self.notebook, "2. Recordings")

    # ------------------------------------------------------------------ #
    # File handling                                                        #
    # ------------------------------------------------------------------ #

    def open_file(self):
        fn = filedialog.askopenfilename(title="Select Max-Hold binary file", filetypes=[("Bin files", "*.bin;*.*")])
        if not fn:
            return
        try:
            freqs, ch1, ch2 = load_max_hold(fn)
            self.filename   = fn
            self.last_freqs = freqs
            self.last_ch1   = ch1
            self.last_ch2   = ch2
            self.info_lbl.config(text=f"Opened: {fn} — {len(freqs)} bins")
            self.plot_btn.config(state=tk.NORMAL)
        except Exception as e:
            messagebox.showerror("Error opening file", str(e))

    # ------------------------------------------------------------------ #
    # Plotting                                                             #
    # ------------------------------------------------------------------ #

    def plot(self):
        if self.last_freqs is None:
            messagebox.showwarning("Warning", "No file opened.")
            return

        try:
            label_size  = int(self.label_size_var.get())
            legend_size = int(self.legend_size_var.get())
            tick_size   = int(self.tick_size_var.get())
            tp_val      = float(self.tp_var.get())
        except ValueError:
            messagebox.showerror("Error", "Enter valid numeric values in all fields.")
            return

        # Parse custom Y limits
        try:
            ymin_custom = float(self.ymin_var.get()) if self.ymin_var.get().strip() else None
            ymax_custom = float(self.ymax_var.get()) if self.ymax_var.get().strip() else None
        except ValueError:
            ymin_custom = ymax_custom = None

        freqs       = self.last_freqs
        freqs_khz   = freqs / 1000
        ch1         = self.last_ch1.copy()
        ch2         = self.last_ch2.copy()
        use_db      = self.unit_var.get() == 'dB'
        channel     = self.channel_var.get()

        # Convert to dB if selected
        if use_db:
            ch1     = 20 * np.log10(ch1 + 1e-12)
            ch2     = 20 * np.log10(ch2 + 1e-12)
            ylabel  = "Magnitude (dB)"
        else:
            ylabel  = "Magnitude (mV)"

        # Apply frequency normalization gain if enabled
        if self.gain_freq_var.get():
            Gf  = (np.pi * freqs * tp_val) / np.sin(np.pi * freqs * tp_val)
            ch1 = ch1 * Gf
            ch2 = ch2 * Gf

        # Plot Max-Hold spectrum
        self.ax3_1.clear()
        if channel in ["Both", "Channel 1"]:
            self.ax3_1.plot(freqs_khz, ch1, label='Channel 1 (Quasi-Peak)', color='red',  alpha=0.8)
        if channel in ["Both", "Channel 2"]:
            self.ax3_1.plot(freqs_khz, ch2, label='Channel 2 (Quasi-Peak)', color='blue', alpha=0.8)

        self.ax3_1.set_xlabel('Frequency (kHz)', fontsize=label_size)
        self.ax3_1.set_ylabel(ylabel, fontsize=label_size)
        self.ax3_1.set_xlim(0, FREQ_XLIM)

        # Apply Y limits: use custom values if provided, otherwise autoscale within X range
        if ymin_custom is not None and ymax_custom is not None and ymin_custom < ymax_custom:
            self.ax3_1.set_ylim(ymin_custom, ymax_custom)
        else:
            datasets    = [ch1 if channel in ["Both", "Channel 1"] else None,
                           ch2 if channel in ["Both", "Channel 2"] else None]
            ymin, ymax  = compute_ylim(freqs_khz, datasets)
            if ymin is not None:
                self.ax3_1.set_ylim(ymin, ymax)

        self.ax3_1.legend(fontsize=legend_size)
        self.ax3_1.tick_params(axis='both', labelsize=tick_size)
        self.ax3_1.grid(True)
        self.fig3.tight_layout()
        self.canvas3.draw_idle()

        # Save for recording
        self.last_ylabel = ylabel
        self.record_btn.config(state=tk.NORMAL)
        self.stats_btn.config(state=tk.NORMAL)

    # ------------------------------------------------------------------ #
    # Recording and statistics                                             #
    # ------------------------------------------------------------------ #

    def record_spectrum(self):
        if self.last_freqs is None:
            messagebox.showwarning("Warning", "No data to record. Open and plot a file first.")
            return
        label = self.save_label_var.get().strip()
        if not label:
            label = f"Recording {len(self.recorded_spectra) + 1} ({datetime.datetime.now().strftime('%H:%M:%S')})"
        self.recorded_spectra.append({
            'freqs':  self.last_freqs,
            'ch1':    self.last_ch1.copy(),
            'ch2':    self.last_ch2.copy(),
            'label':  label,
            'ylabel': self.last_ylabel
        })
        self.redraw_recordings()
        messagebox.showinfo("Success", f"Spectrum recorded: {label}")

    def redraw_recordings(self):
        label_size  = int(self.label_size_var.get())
        legend_size = int(self.legend_size_var.get())
        tick_size   = int(self.tick_size_var.get())

        self.ax4_1.clear()
        if not self.recorded_spectra:
            self.ax4_1.text(0.5, 0.5, 'No recordings', ha='center', va='center', transform=self.ax4_1.transAxes)
            self.fig4.tight_layout()
            self.canvas4.draw_idle()
            return

        all_ch1 = []
        all_ch2 = []
        for idx, data in enumerate(self.recorded_spectra):
            color       = COLORS[idx % len(COLORS)]
            freqs_khz   = data['freqs'] / 1000
            if data['ch1'] is not None:
                self.ax4_1.plot(freqs_khz, data['ch1'], label=data['label'],          color=color, linestyle='-',  alpha=0.7, linewidth=1.5)
                all_ch1.append(data['ch1'])
            if data['ch2'] is not None:
                self.ax4_1.plot(freqs_khz, data['ch2'], label=data['label'] + ' Ch2', color=color, linestyle='--', alpha=0.7, linewidth=1.5)
                all_ch2.append(data['ch2'])

        self.ax4_1.set_xlabel('Frequency (kHz)', fontsize=label_size)
        self.ax4_1.set_ylabel(self.recorded_spectra[0]['ylabel'], fontsize=label_size)
        self.ax4_1.set_xlim(0, FREQ_XLIM)

        # Autoscale Y within visible X range
        freqs_khz   = self.recorded_spectra[0]['freqs'] / 1000
        ymin, ymax  = compute_ylim(freqs_khz, all_ch1 + all_ch2)
        if ymin is not None:
            self.ax4_1.set_ylim(ymin, ymax)

        self.ax4_1.legend(loc='upper right', fontsize=legend_size)
        self.ax4_1.tick_params(axis='both', labelsize=tick_size)
        self.ax4_1.grid(True)
        self.fig4.tight_layout()
        self.canvas4.draw_idle()

    def calculate_stats(self):
        if self.last_ch1 is None and self.last_ch2 is None:
            messagebox.showwarning("Warning", "No data to calculate statistics. Open and plot a file first.")
            return
        if self.last_ch1 is not None:
            print(f"Channel 1 — Mean: {np.mean(self.last_ch1):.4f}, Std: {np.std(self.last_ch1):.4f}")
        if self.last_ch2 is not None:
            print(f"Channel 2 — Mean: {np.mean(self.last_ch2):.4f}, Std: {np.std(self.last_ch2):.4f}")

    def clear_recorded(self):
        if not self.recorded_spectra:
            messagebox.showinfo("Info", "No recordings to clear.")
            return
        if messagebox.askyesno("Confirm", "Clear all recordings?"):
            self.recorded_spectra.clear()
            self.ax4_1.clear()
            self.ax4_1.text(0.5, 0.5, 'No recordings', ha='center', va='center', transform=self.ax4_1.transAxes)
            self.fig4.tight_layout()
            self.canvas4.draw_idle()
            messagebox.showinfo("Success", "All recordings cleared.")

#%% Main Code

app = EmiAnalyzer()
app.mainloop()