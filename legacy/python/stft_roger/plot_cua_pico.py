import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import ttk
import numpy as np
import datetime
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

class PlotApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("EMI STFT + Quasi-Peak Analyzer - Channel 1 and 2")
        self.geometry("1000x750")

        # ==================== TOP CONTROLS ====================
        frm1 = tk.Frame(self)
        frm1.pack(fill=tk.X, padx=8, pady=(6,2))

        self.open_btn = tk.Button(frm1, text="Open file...", command=self.open_file)
        self.open_btn.pack(side=tk.LEFT)

        self.endian_var = tk.BooleanVar(value=True)
        tk.Checkbutton(frm1, text="Little-endian", variable=self.endian_var).pack(side=tk.LEFT, padx=6)

        self.gain_freq_var = tk.BooleanVar(value=False)

        tk.Label(frm1, text="Colormap:").pack(side=tk.LEFT, padx=(6,2))
        self.colormap_var = tk.StringVar(value="viridis")
        colormaps = ['viridis', 'plasma', 'inferno', 'magma', 'cividis', 'twilight', 
                     'RdYlBu', 'coolwarm', 'hot', 'cool', 'spring', 'summer']
        colormap_combo = ttk.Combobox(frm1, textvariable=self.colormap_var, values=colormaps, width=10, state='readonly')
        colormap_combo.pack(side=tk.LEFT, padx=2)

        # plot unit
        tk.Label(frm1, text="Unit:").pack(side=tk.LEFT, padx=(6,2))
        self.unit_var = tk.StringVar(value="Volts")
        unit_combo = ttk.Combobox(frm1, textvariable=self.unit_var, values=["Volts","dB"], width=6, state='readonly')
        unit_combo.pack(side=tk.LEFT, padx=2)

        # channel selection
        tk.Label(frm1, text="Channel:").pack(side=tk.LEFT, padx=(6,2))
        self.channel_var = tk.StringVar(value="Both")
        channel_combo = ttk.Combobox(frm1, textvariable=self.channel_var, values=["Both", "Channel 1", "Channel 2"], width=10, state='readonly')
        channel_combo.pack(side=tk.LEFT, padx=2)

        # tamaños de fuente
        tk.Label(frm1, text="Label:").pack(side=tk.LEFT, padx=(6,2))
        self.label_size_var = tk.StringVar(value="10")
        label_size_entry = tk.Entry(frm1, width=3, textvariable=self.label_size_var)
        label_size_entry.pack(side=tk.LEFT, padx=2)

        tk.Label(frm1, text="Legend:").pack(side=tk.LEFT, padx=(6,2))
        self.legend_size_var = tk.StringVar(value="8")
        legend_size_entry = tk.Entry(frm1, width=3, textvariable=self.legend_size_var)
        legend_size_entry.pack(side=tk.LEFT, padx=2)

        tk.Label(frm1, text="Title:").pack(side=tk.LEFT, padx=(6,2))
        self.title_size_var = tk.StringVar(value="12")
        title_size_entry = tk.Entry(frm1, width=3, textvariable=self.title_size_var)
        title_size_entry.pack(side=tk.LEFT, padx=2)

        tk.Label(frm1, text="Ticks:").pack(side=tk.LEFT, padx=(6,2))
        self.tick_size_var = tk.StringVar(value="8")
        tick_size_entry = tk.Entry(frm1, width=3, textvariable=self.tick_size_var)
        tick_size_entry.pack(side=tk.LEFT, padx=2)

        tk.Label(frm1, text="Vmin:").pack(side=tk.LEFT, padx=(6,2))
        self.vmin_var = tk.StringVar(value="")
        vmin_entry = tk.Entry(frm1, width=6, textvariable=self.vmin_var)
        vmin_entry.pack(side=tk.LEFT, padx=2)

        tk.Label(frm1, text="Vmax:").pack(side=tk.LEFT, padx=(6,2))
        self.vmax_var = tk.StringVar(value="")
        vmax_entry = tk.Entry(frm1, width=6, textvariable=self.vmax_var)
        vmax_entry.pack(side=tk.LEFT, padx=2)

        self.ffts_entry = tk.Entry(frm1, width=6)
        self.ffts_entry.insert(0, "0")
        self.ffts_entry.pack(side=tk.LEFT)
        
        # NEW: Frequency to inspect for the detector
        tk.Label(frm1, text="Frequency (Hz):").pack(side=tk.LEFT, padx=(6,2))
        self.freq_entry = tk.Entry(frm1, width=8)
        self.freq_entry.insert(0, "50000")
        self.freq_entry.pack(side=tk.LEFT)

        # rango de bandas de frecuencia a procesar
        tk.Label(frm1, text="Rango freq (Hz):").pack(side=tk.LEFT, padx=(6,2))
        self.start_freq_entry = tk.Entry(frm1, width=8)
        self.start_freq_entry.insert(0, "9000")
        self.start_freq_entry.pack(side=tk.LEFT)
        tk.Label(frm1, text="a").pack(side=tk.LEFT, padx=(2,2))
        self.end_freq_entry = tk.Entry(frm1, width=8)
        self.end_freq_entry.insert(0, "150000")
        self.end_freq_entry.pack(side=tk.LEFT)

        # segunda fila de controles para constantes y acciones
        frm2 = tk.Frame(self)
        frm2.pack(fill=tk.X, padx=8, pady=(0,6))

        # constantes del detector cuasi-pico
        tk.Label(frm2, text="tau_c (s):").pack(side=tk.LEFT, padx=(6,2))
        self.tau_c_entry = tk.Entry(frm2, width=6)
        self.tau_c_entry.insert(0, "14.461e-3")
        self.tau_c_entry.pack(side=tk.LEFT)
        tk.Label(frm2, text="tau_d (s):").pack(side=tk.LEFT, padx=(6,2))
        self.tau_d_entry = tk.Entry(frm2, width=6)
        self.tau_d_entry.insert(0, "508.16e-3")
        self.tau_d_entry.pack(side=tk.LEFT)
        tk.Label(frm2, text="tau_m (s):").pack(side=tk.LEFT, padx=(6,2))
        self.tau_m_entry = tk.Entry(frm2, width=6)
        self.tau_m_entry.insert(0, "192e-3")
        self.tau_m_entry.pack(side=tk.LEFT)
        tk.Label(frm2, text="Gain:").pack(side=tk.LEFT, padx=(6,2))
        self.gain_entry = tk.Entry(frm2, width=6)
        self.gain_entry.insert(0, "1.3717")
        self.gain_entry.pack(side=tk.LEFT)
        tk.Label(frm2, text="G_Tr1:").pack(side=tk.LEFT, padx=(6,2))
        self.gtr1_entry = tk.Entry(frm2, width=6)
        self.gtr1_entry.insert(0, "1.0")
        self.gtr1_entry.pack(side=tk.LEFT)
        tk.Label(frm2, text="G_Tr2:").pack(side=tk.LEFT, padx=(6,2))
        self.gtr2_entry = tk.Entry(frm2, width=6)
        self.gtr2_entry.insert(0, "1.0")
        self.gtr2_entry.pack(side=tk.LEFT)
        tk.Label(frm2, text="Tp (s):").pack(side=tk.LEFT, padx=(6,2))
        self.tp_entry = tk.Entry(frm2, width=8)
        self.tp_entry.insert(0, "0.92e-6")
        self.tp_entry.pack(side=tk.LEFT)

        tk.Checkbutton(frm2, text="Ganancia freq normalización", variable=self.gain_freq_var).pack(side=tk.LEFT, padx=6)

        self.plot_btn = tk.Button(frm2, text="Procesar y Graficar", command=self.plot, state=tk.DISABLED, bg="lightblue")
        self.plot_btn.pack(side=tk.LEFT, padx=8)

        self.record_btn = tk.Button(frm2, text="Record", command=self.record_spectrum, state=tk.DISABLED, bg="lightgreen")
        self.record_btn.pack(side=tk.LEFT, padx=2)

        self.stats_btn = tk.Button(frm2, text="Calcular Estadísticas", command=self.calculate_stats, state=tk.DISABLED, bg="lightyellow")
        self.stats_btn.pack(side=tk.LEFT, padx=2)        

        self.clear_btn = tk.Button(frm2, text="Clear", command=self.clear_recorded, state=tk.NORMAL, bg="lightcoral")
        self.clear_btn.pack(side=tk.LEFT, padx=2)

        info_frame = tk.Frame(self)
        info_frame.pack(fill=tk.X, padx=8)

        self.info_lbl = tk.Label(info_frame, text="No file opened.")
        self.info_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(info_frame, text="Saved label:").pack(side=tk.LEFT, padx=(6,2))
        self.save_label_var = tk.StringVar(value="")
        self.save_label_entry = tk.Entry(info_frame, width=20, textvariable=self.save_label_var)
        self.save_label_entry.pack(side=tk.LEFT)

        # ==================== PESTAÑAS (TABS) ====================
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=1, padx=8, pady=8)

        self.tab1 = ttk.Frame(self.notebook)
        self.tab2 = ttk.Frame(self.notebook)
        self.tab3 = ttk.Frame(self.notebook)

        self.notebook.add(self.tab1, text="1. STFT Spectrograms")
        self.notebook.add(self.tab2, text="2. Quasi-Peak Evolution")
        self.notebook.add(self.tab3, text="3. Max-Hold Spectrum")

        self.tab4 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab4, text="4. Recordings")

        self.tab5 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab5, text="5. Pre-Detector Spectrum")

        self.tab6 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab6, text="6. CISPR Average Spectrum")

        self.tab7 = ttk.Frame(self.notebook)
        self.notebook.add(self.tab7, text="7. RMS-Average Spectrum")

        # --- Pestaña 1: Espectrogramas ---
        self.fig1 = Figure(figsize=(8,6))
        self.ax1_1 = self.fig1.add_subplot(211)
        self.ax1_2 = self.fig1.add_subplot(212, sharex=self.ax1_1)
        
        toolbar_frame1 = tk.Frame(self.tab1)
        toolbar_frame1.pack(side=tk.TOP, fill=tk.X)
        
        canvas_frame1 = tk.Frame(self.tab1)
        canvas_frame1.pack(side=tk.TOP, fill=tk.BOTH, expand=1)
        
        self.canvas1 = FigureCanvasTkAgg(self.fig1, master=canvas_frame1)
        self.canvas1.get_tk_widget().pack(fill=tk.BOTH, expand=1)
        NavigationToolbar2Tk(self.canvas1, toolbar_frame1)
        self.cbar1 = None
        self.cbar2 = None
        self.cbar3 = None
        self.cbar4 = None

        # --- Pestaña 2: Evolución Temporal ---
        self.fig2 = Figure(figsize=(8,6))
        self.ax2_1 = self.fig2.add_subplot(211)
        self.ax2_2 = self.fig2.add_subplot(212, sharex=self.ax2_1)
        
        toolbar_frame2 = tk.Frame(self.tab2)
        toolbar_frame2.pack(side=tk.TOP, fill=tk.X)
        
        canvas_frame2 = tk.Frame(self.tab2)
        canvas_frame2.pack(side=tk.TOP, fill=tk.BOTH, expand=1)
        
        self.canvas2 = FigureCanvasTkAgg(self.fig2, master=canvas_frame2)
        self.canvas2.get_tk_widget().pack(fill=tk.BOTH, expand=1)
        NavigationToolbar2Tk(self.canvas2, toolbar_frame2)

        # --- Pestaña 3: Espectro Max Hold ---
        self.fig3 = Figure(figsize=(8,4))
        self.ax3_1 = self.fig3.add_subplot(111)
        
        toolbar_frame3 = tk.Frame(self.tab3)
        toolbar_frame3.pack(side=tk.TOP, fill=tk.X)
        
        canvas_frame3 = tk.Frame(self.tab3)
        canvas_frame3.pack(side=tk.TOP, fill=tk.BOTH, expand=1)
        
        self.canvas3 = FigureCanvasTkAgg(self.fig3, master=canvas_frame3)
        self.canvas3.get_tk_widget().pack(fill=tk.BOTH, expand=1)
        NavigationToolbar2Tk(self.canvas3, toolbar_frame3)

        # --- Pestaña 4: Grabaciones (comparación) ---
        self.fig4 = Figure(figsize=(8,4))
        self.ax4_1 = self.fig4.add_subplot(111)
        
        toolbar_frame4 = tk.Frame(self.tab4)
        toolbar_frame4.pack(side=tk.TOP, fill=tk.X)
        
        canvas_frame4 = tk.Frame(self.tab4)
        canvas_frame4.pack(side=tk.TOP, fill=tk.BOTH, expand=1)
        
        self.canvas4 = FigureCanvasTkAgg(self.fig4, master=canvas_frame4)
        self.canvas4.get_tk_widget().pack(fill=tk.BOTH, expand=1)
        NavigationToolbar2Tk(self.canvas4, toolbar_frame4)
        
        # --- Pestaña 5: Pre-Detector Spectrum ---
        self.fig5 = Figure(figsize=(8,4))
        self.ax5_1 = self.fig5.add_subplot(111)
        
        toolbar_frame5 = tk.Frame(self.tab5)
        toolbar_frame5.pack(side=tk.TOP, fill=tk.X)
        
        canvas_frame5 = tk.Frame(self.tab5)
        canvas_frame5.pack(side=tk.TOP, fill=tk.BOTH, expand=1)
        
        self.canvas5 = FigureCanvasTkAgg(self.fig5, master=canvas_frame5)
        self.canvas5.get_tk_widget().pack(fill=tk.BOTH, expand=1)
        NavigationToolbar2Tk(self.canvas5, toolbar_frame5)
        
        # --- Pestaña 6: CISPR Average Spectrum ---
        self.fig6 = Figure(figsize=(8,4))
        self.ax6_1 = self.fig6.add_subplot(111)
        
        toolbar_frame6 = tk.Frame(self.tab6)
        toolbar_frame6.pack(side=tk.TOP, fill=tk.X)
        
        canvas_frame6 = tk.Frame(self.tab6)
        canvas_frame6.pack(side=tk.TOP, fill=tk.BOTH, expand=1)
        
        self.canvas6 = FigureCanvasTkAgg(self.fig6, master=canvas_frame6)
        self.canvas6.get_tk_widget().pack(fill=tk.BOTH, expand=1)
        NavigationToolbar2Tk(self.canvas6, toolbar_frame6)
        
        # --- Pestaña 7: RMS-Average Spectrum ---
        self.fig7 = Figure(figsize=(8,4))
        self.ax7_1 = self.fig7.add_subplot(111)
        
        toolbar_frame7 = tk.Frame(self.tab7)
        toolbar_frame7.pack(side=tk.TOP, fill=tk.X)
        
        canvas_frame7 = tk.Frame(self.tab7)
        canvas_frame7.pack(side=tk.TOP, fill=tk.BOTH, expand=1)
        
        self.canvas7 = FigureCanvasTkAgg(self.fig7, master=canvas_frame7)
        self.canvas7.get_tk_widget().pack(fill=tk.BOTH, expand=1)
        NavigationToolbar2Tk(self.canvas7, toolbar_frame7)
        
        # Datos acumulados para la ventana 4
        self.recorded_spectra = []  # lista de tuplas (freqs, plot_data, label)

        self.filename = None
        self.data_words = None
        self.last_freqs = None
        self.last_plot_ch1 = None
        self.last_plot_ch2 = None
        self.last_ylabel = None

    def open_file(self):
        fn = filedialog.askopenfilename(title="Seleccionar archivo binario", filetypes=[("Bin files","*.bin;*.raw;*.*")])
        if not fn:
            return
        try:
            dtype = "<u4" if self.endian_var.get() else ">u4"
            words = np.fromfile(fn, dtype=dtype)
            if words.size == 0:
                messagebox.showerror("Error","Archivo vacío o no pudo leerse como 32-bit words.")
                return
            self.filename = fn
            self.data_words = words.astype(np.uint32)
            self.info_lbl.config(text=f"Abierto: {fn} — {words.size} palabras de 32-bit")
            self.plot_btn.config(state=tk.NORMAL)
        except Exception as e:
            messagebox.showerror("Error al abrir", str(e))

    # =================================================================
    # MOTOR DEL DETECTOR CUASI-PICO (Implementación CISPR 16-1-1 Banda A)
    # =================================================================
    def aplicar_indicador_mecanico(self, input_spectrum, T_sbb, tau_m):
        """Aplica solo el indicador mecánico (sin circuito RCD) a un espectrograma.
        Usado para CISPR Average.
        """
        num_bines, num_ventanas = input_spectrum.shape
        y1 = np.zeros_like(input_spectrum)
        M = np.zeros_like(input_spectrum)
        alpha_m = T_sbb / tau_m

        for k in range(1, num_ventanas):
            U_ganancia = input_spectrum[:, k]
            y1[:, k] = y1[:, k-1] + alpha_m * (U_ganancia - y1[:, k-1])
            M[:, k] = M[:, k-1] + alpha_m * (y1[:, k] - M[:, k-1])

        return M

    def calcular_rms_deslizante(self, espectrograma, window_size=84):
        """Calcula RMS deslizante cada window_size muestras.
        Entrada: espectrograma (num_bines, num_ventanas)
        Salida: espectrograma RMS (num_bines, num_ventanas_rms)
        """
        num_bines, num_ventanas = espectrograma.shape
        num_ventanas_rms = num_ventanas // window_size
        
        rms_spectrum = np.zeros((num_bines, num_ventanas_rms))
        
        for i in range(num_ventanas_rms):
            start_idx = i * window_size
            end_idx = start_idx + window_size
            rms_spectrum[:, i] = np.sqrt(np.mean(espectrograma[:, start_idx:end_idx]**2, axis=1))
        
        return rms_spectrum

    def aplicar_detector_cuasi_pico(self, espectrograma, T_sbb, tau_c, tau_d, tau_m, gain):
        num_bines, num_ventanas = espectrograma.shape
        U_b = np.zeros_like(espectrograma)
        y1 = np.zeros_like(espectrograma)
        M = np.zeros_like(espectrograma)
        alpha_m = T_sbb / tau_m

        for k in range(1, num_ventanas):
            A_k = espectrograma[:, k]
            U_prev = U_b[:, k-1]

            theta = np.zeros(num_bines)
            mask_conduccion = A_k > U_prev
            
            # Protección contra advertencias matemáticas por división o ruido del FPGA
            with np.errstate(invalid='ignore', divide='ignore'):
                ratio = U_prev[mask_conduccion] / A_k[mask_conduccion]
                ratio = np.clip(ratio, -1.0, 1.0) # Saturation safe
                theta[mask_conduccion] = np.arccos(ratio)
            ## Circuito RCD con carga proporcional a la señal de entrada (A_k) y descarga proporcional a la tensión del capacitor (U_prev)
            termino_trig = (np.sin(theta) - theta * np.cos(theta)) / np.pi
            carga = (T_sbb / tau_c) * A_k * termino_trig
            descarga = (T_sbb / tau_d) * U_prev

            U_b[:, k] = U_prev + carga - descarga
            
            U_ganancia = U_b[:, k] * gain
            ##Indicador mecanico: la aguja no puede bajar más rápido que el capacitor, pero sí subir más rápido si la señal es fuerte
            y1[:, k] = y1[:, k-1] + alpha_m * (U_ganancia - y1[:, k-1])
            M[:, k] = M[:, k-1] + alpha_m * (y1[:, k] - M[:, k-1])

        return U_b, M

    def plot(self):
        if self.data_words is None:
            messagebox.showwarning("Aviso","No hay archivo abierto.")
            return
        try:
            nshow = int(self.ffts_entry.get()) if self.ffts_entry.get().strip() != "" else 0
            target_freq = float(self.freq_entry.get())
            start_band = float(self.start_freq_entry.get())
            end_band = float(self.end_freq_entry.get())
            tau_c = float(self.tau_c_entry.get())
            tau_d = float(self.tau_d_entry.get())
            tau_m = float(self.tau_m_entry.get())
            gain = float(self.gain_entry.get())
            g_tr1 = float(self.gtr1_entry.get())
            g_tr2 = float(self.gtr2_entry.get())
            tp_val = float(self.tp_entry.get())
            label_size = int(self.label_size_var.get())
            legend_size = int(self.legend_size_var.get())
            title_size = int(self.title_size_var.get())
            tick_size = int(self.tick_size_var.get())
        except ValueError:
            messagebox.showerror("Error","Ingrese valores numéricos válidos en los campos.")
            return
        try:
            vmin_custom = float(self.vmin_var.get()) if self.vmin_var.get().strip() else None
            vmax_custom = float(self.vmax_var.get()) if self.vmax_var.get().strip() else None
        except ValueError:
            vmin_custom = None
            vmax_custom = None
        channel = self.channel_var.get()
        if start_band >= end_band:
            messagebox.showerror("Error","El valor inicial del rango debe ser menor que el final.")
            return
        if tau_c <= 0 or tau_d <= 0 or tau_m <= 0 or gain <= 0:
            messagebox.showerror("Error","Las constantes deben ser mayores que cero.")
            return

        words = self.data_words
        fft_size = 3592
        step_ms = 1.2e-3  # 1.2 ms
        freq_res = 50     # 50 Hz por bin

        ch1_raw = (words & 0xFFFF).astype(np.float32)
        ch2_raw = ((words >> 16) & 0xFFFF).astype(np.float32)

        total_ffts = len(words) // fft_size
        if total_ffts == 0:
            messagebox.showerror("Error", "Datos insuficientes para al menos una FFT.")
            return

        if 0 < nshow < total_ffts:
            total_ffts = nshow

        # Reorganizar en matrices 2D
        ch1_data = ch1_raw[:total_ffts * fft_size].reshape((total_ffts, fft_size)) * g_tr1
        ch2_data = ch2_raw[:total_ffts * fft_size].reshape((total_ffts, fft_size)) * g_tr2

        times = np.arange(total_ffts) * step_ms
        freqs = np.arange(fft_size) * freq_res

        # recortar rango de frecuencias según selección del usuario
        idx_start = np.searchsorted(freqs, start_band, side='left')
        idx_end = np.searchsorted(freqs, end_band, side='right')
        # asegurar límites
        idx_start = max(0, min(idx_start, len(freqs)))
        idx_end = max(idx_start+1, min(idx_end, len(freqs)))
        if idx_start >= idx_end:
            messagebox.showerror("Error", "El rango de frecuencia elegido no contiene ninguna banda. Ajuste los valores.")
            return

        # =============================================================
        # CÁLCULO CUASI-PICO
        # Transponemos para que las frecuencias sean las filas (como lo espera el detector)
        # =============================================================
        spec1 = ch1_data.T
        spec2 = ch2_data.T

        # recortar las matrices a las frecuencias en el rango pedido
        spec1 = spec1[idx_start:idx_end, :]
        spec2 = spec2[idx_start:idx_end, :]
        freqs = freqs[idx_start:idx_end]
        freqs_khz = freqs / 1000

        # Compute pre-detector max spectra
        max_pre_ch1 = np.max(spec1, axis=1) if channel in ["Both", "Channel 1"] else None
        max_pre_ch2 = np.max(spec2, axis=1) if channel in ["Both", "Channel 2"] else None

        # Compute pre-detector mean spectra
        mean_pre_ch1 = np.mean(spec1, axis=1) if channel in ["Both", "Channel 1"] else None
        mean_pre_ch2 = np.mean(spec2, axis=1) if channel in ["Both", "Channel 2"] else None

        # Compute pre-detector RMS spectra
        rms_pre_ch1 = np.sqrt(np.mean(spec1**2, axis=1)) if channel in ["Both", "Channel 1"] else None
        rms_pre_ch2 = np.sqrt(np.mean(spec2**2, axis=1)) if channel in ["Both", "Channel 2"] else None

        # Compute CISPR average spectra (apply mechanical indicator only, then max)
        if channel in ["Both", "Channel 1"]:
            M_cispr_ch1 = self.aplicar_indicador_mecanico(spec1, step_ms, tau_m)
            max_cispr_ch1 = np.max(M_cispr_ch1, axis=1)
        else:
            max_cispr_ch1 = None
        if channel in ["Both", "Channel 2"]:
            M_cispr_ch2 = self.aplicar_indicador_mecanico(spec2, step_ms, tau_m)
            max_cispr_ch2 = np.max(M_cispr_ch2, axis=1)
        else:
            max_cispr_ch2 = None

        # Compute RMS-Average spectra (RMS sliding window 84 samples, then mechanical indicator, then max)
        if channel in ["Both", "Channel 1"]:
            rms_spec1 = self.calcular_rms_deslizante(spec1, window_size=84)
            M_rms_ch1 = self.aplicar_indicador_mecanico(rms_spec1, step_ms, tau_m)
            max_rms_ch1 = np.max(M_rms_ch1, axis=1)
        else:
            max_rms_ch1 = None
        if channel in ["Both", "Channel 2"]:
            rms_spec2 = self.calcular_rms_deslizante(spec2, window_size=84)
            M_rms_ch2 = self.aplicar_indicador_mecanico(rms_spec2, step_ms, tau_m)
            max_rms_ch2 = np.max(M_rms_ch2, axis=1)
        else:
            max_rms_ch2 = None

        # Apply quasi-peak detector according to selected channel
        if channel == "Both" or channel == "Channel 1":
            Ub1, M1 = self.aplicar_detector_cuasi_pico(spec1, step_ms, tau_c, tau_d, tau_m, gain)
        else:
            Ub1, M1 = None, None
        if channel == "Both" or channel == "Channel 2":
            Ub2, M2 = self.aplicar_detector_cuasi_pico(spec2, step_ms, tau_c, tau_d, tau_m, gain)
        else:
            Ub2, M2 = None, None

        # Buscar el índice de la frecuencia más cercana solicitada por el usuario
        # recalcular índice de frecuencia objetivo dentro del rango recortado
        if target_freq < freqs[0] or target_freq > freqs[-1]:
            idx_freq = len(freqs)//2  # valor por defecto en el medio si está fuera de rango
        else:
            idx_freq = np.argmin(np.abs(freqs - target_freq))
        actual_freq = freqs[idx_freq]
        actual_freq_khz = actual_freq / 1000

        # =============================================================
        # PESTAÑA 1: ESPECTROGRAMAS
        # =============================================================
        self.fig1.clear()
        self.cbar1 = None
        self.cbar2 = None

        cmap_name = self.colormap_var.get()

        if channel == "Both":
            self.ax1_1 = self.fig1.add_subplot(211)
            self.ax1_2 = self.fig1.add_subplot(212, sharex=self.ax1_1)

            if self.unit_var.get() == 'dB':
                spec_plot1 = 20 * np.log10(np.abs(spec1) + 1e-12)
                spec_plot2 = 20 * np.log10(np.abs(spec2) + 1e-12)
                y_label1 = 'Frequency (kHz)'
            else:
                spec_plot1 = spec1
                spec_plot2 = spec2
                y_label1 = 'Frequency (kHz)'

            if vmin_custom is not None and vmax_custom is not None and vmin_custom < vmax_custom:
                vmin = vmin_custom
                vmax = vmax_custom
            else:
                vmin = min(np.min(spec_plot1), np.min(spec_plot2))
                vmax = max(np.max(spec_plot1), np.max(spec_plot2))

            im1 = self.ax1_1.pcolormesh(times, freqs_khz, spec_plot1, shading='auto', vmin=vmin, vmax=vmax, cmap=cmap_name)
            self.ax1_1.set_ylabel(y_label1, fontsize=label_size)
            #self.ax1_1.set_title('Spectrogram Channel 1 (LSB)', fontsize=title_size)
            self.ax1_1.tick_params(axis='both', labelsize=tick_size)
            self.cbar1 = self.fig1.colorbar(im1, ax=self.ax1_1)

            im2 = self.ax1_2.pcolormesh(times, freqs_khz, spec_plot2, shading='auto', vmin=vmin, vmax=vmax, cmap=cmap_name)
            self.ax1_2.set_ylabel('Frequency (kHz)', fontsize=label_size)
            self.ax1_2.set_xlabel('Time (s)', fontsize=label_size)
            #self.ax1_2.set_title('Spectrogram Channel 2 (MSB)', fontsize=title_size)
            self.ax1_2.tick_params(axis='both', labelsize=tick_size)
            self.cbar2 = self.fig1.colorbar(im2, ax=self.ax1_2)

        elif channel == "Channel 1":
            self.ax1_1 = self.fig1.add_subplot(111)
            self.ax1_2 = None

            if self.unit_var.get() == 'dB':
                spec_plot1 = 20 * np.log10(np.abs(spec1) + 1e-12)
                y_label1 = 'Frequency (kHz)'
            else:
                spec_plot1 = spec1
                y_label1 = 'Frequency (kHz)'

            if vmin_custom is not None and vmax_custom is not None and vmin_custom < vmax_custom:
                vmin = vmin_custom
                vmax = vmax_custom
            else:
                vmin = np.min(spec_plot1)
                vmax = np.max(spec_plot1)

            im1 = self.ax1_1.pcolormesh(times, freqs_khz, spec_plot1, shading='auto', vmin=vmin, vmax=vmax, cmap=cmap_name)
            self.ax1_1.set_ylabel(y_label1, fontsize=label_size)
            self.ax1_1.set_xlabel('Time (s)', fontsize=label_size)
            #self.ax1_1.set_title('Spectrogram Channel 1 (LSB)', fontsize=title_size)
            self.ax1_1.tick_params(axis='both', labelsize=tick_size)
            self.cbar1 = self.fig1.colorbar(im1, ax=self.ax1_1)

        elif channel == "Channel 2":
            self.ax1_1 = self.fig1.add_subplot(111)
            self.ax1_2 = None

            if self.unit_var.get() == 'dB':
                spec_plot2 = 20 * np.log10(np.abs(spec2) + 1e-12)
                y_label1 = 'Frequency (kHz)'
            else:
                spec_plot2 = spec2
                y_label1 = 'Frequency (kHz)'

            if vmin_custom is not None and vmax_custom is not None and vmin_custom < vmax_custom:
                vmin = vmin_custom
                vmax = vmax_custom
            else:
                vmin = np.min(spec_plot2)
                vmax = np.max(spec_plot2)

            im1 = self.ax1_1.pcolormesh(times, freqs_khz, spec_plot2, shading='auto', vmin=vmin, vmax=vmax, cmap=cmap_name)
            self.ax1_1.set_ylabel(y_label1, fontsize=label_size)
            self.ax1_1.set_xlabel('Time (s)', fontsize=label_size)
            #self.ax1_1.set_title('Spectrogram Channel 2 (MSB)', fontsize=title_size)
            self.ax1_1.tick_params(axis='both', labelsize=tick_size)
            self.cbar1 = self.fig1.colorbar(im1, ax=self.ax1_1)

        # Ajustar tamaño de fuente de los ticks también en las barras de colores
        if self.cbar1 is not None:
            self.cbar1.ax.tick_params(labelsize=tick_size)
        if self.cbar2 is not None:
            self.cbar2.ax.tick_params(labelsize=tick_size)

        self.fig1.tight_layout()
        self.canvas1.draw_idle()

        # =============================================================
        # PESTAÑA 2: EVOLUCIÓN TEMPORAL (CUASI-PICO)
        # =============================================================
        self.fig2.clear()

        if channel == "Both":
            self.ax2_1 = self.fig2.add_subplot(211)
            self.ax2_2 = self.fig2.add_subplot(212, sharex=self.ax2_1)

            # Channel 1
            v1 = spec1[idx_freq, :].copy()
            u1 = Ub1[idx_freq, :].copy()
            m1 = M1[idx_freq, :].copy()
            if self.unit_var.get() == 'dB':
                eps = 1e-12
                v1 = 20 * np.log10(np.abs(v1) + eps)
                u1 = 20 * np.log10(np.abs(u1) + eps)
                m1 = 20 * np.log10(np.abs(m1) + eps)
                ylab2 = 'Amplitude (dB)'
            else:
                ylab2 = 'Amplitude (mV)'
            self.ax2_1.plot(times, v1, label='STFT CISPR', color='gray', linestyle='--', alpha=0.6)
            self.ax2_1.plot(times, u1, label='QP Detector', color='blue')
            self.ax2_1.plot(times, m1, label='Mecanical Meter', color='red', linewidth=2)
            #self.ax2_1.set_title(f'Detector Channel 1 - Analyzing Band: {actual_freq_khz:.1f} kHz', fontsize=title_size)
            self.ax2_1.set_ylabel(ylab2, fontsize=label_size)
            self.ax2_1.legend(loc='upper right', fontsize=legend_size)
            self.ax2_1.tick_params(axis='both', labelsize=tick_size)
            self.ax2_1.grid(True)

            # Channel 2
            v2 = spec2[idx_freq, :].copy()
            u2 = Ub2[idx_freq, :].copy()
            m2 = M2[idx_freq, :].copy()
            if self.unit_var.get() == 'dB':
                eps = 1e-12
                v2 = 20 * np.log10(np.abs(v2) + eps)
                u2 = 20 * np.log10(np.abs(u2) + eps)
                m2 = 20 * np.log10(np.abs(m2) + eps)
                ylab2 = 'Amplitude (dB)'
            else:
                ylab2 = 'Amplitude (mV)'
            self.ax2_2.plot(times, v2, label='STFT CISPR', color='gray', linestyle='--', alpha=0.6)
            self.ax2_2.plot(times, u2, label='QP Detector', color='blue')
            self.ax2_2.plot(times, m2, label='Mecanical Meter', color='red', linewidth=2)
            #self.ax2_2.set_title(f'Detector Channel 2 - Analyzing Band: {actual_freq_khz:.1f} kHz', fontsize=title_size)
            self.ax2_2.set_ylabel(ylab2, fontsize=label_size)
            self.ax2_2.set_xlabel('Time (s)', fontsize=label_size)
            self.ax2_2.legend(loc='upper right', fontsize=legend_size)
            self.ax2_2.tick_params(axis='both', labelsize=tick_size)
            self.ax2_2.grid(True)

        elif channel == "Channel 1":
            self.ax2_1 = self.fig2.add_subplot(111)
            self.ax2_2 = None

            v1 = spec1[idx_freq, :].copy()
            u1 = Ub1[idx_freq, :].copy()
            m1 = M1[idx_freq, :].copy()
            if self.unit_var.get() == 'dB':
                eps = 1e-12
                v1 = 20 * np.log10(np.abs(v1) + eps)
                u1 = 20 * np.log10(np.abs(u1) + eps)
                m1 = 20 * np.log10(np.abs(m1) + eps)
                ylab2 = 'Amplitude (dB)'
            else:
                ylab2 = 'Amplitude (mV)'
            self.ax2_1.plot(times, v1, label='STFT CISPR', color='gray', linestyle='--', alpha=0.6)
            self.ax2_1.plot(times, u1, label='QP Detector', color='blue')
            self.ax2_1.plot(times, m1, label='Mecanical Meter', color='red', linewidth=2)
            #self.ax2_1.set_title(f'Detector Channel 1 - Analyzing Band: {actual_freq_khz:.1f} kHz', fontsize=title_size)
            self.ax2_1.set_ylabel(ylab2, fontsize=label_size)
            self.ax2_1.set_xlabel('Time (s)', fontsize=label_size)
            self.ax2_1.legend(loc='upper right', fontsize=legend_size)
            self.ax2_1.tick_params(axis='both', labelsize=tick_size)
            self.ax2_1.grid(True)

        elif channel == "Channel 2":
            self.ax2_1 = self.fig2.add_subplot(111)
            self.ax2_2 = None

            v2 = spec2[idx_freq, :].copy()
            u2 = Ub2[idx_freq, :].copy()
            m2 = M2[idx_freq, :].copy()
            if self.unit_var.get() == 'dB':
                eps = 1e-12
                v2 = 20 * np.log10(np.abs(v2) + eps)
                u2 = 20 * np.log10(np.abs(u2) + eps)
                m2 = 20 * np.log10(np.abs(m2) + eps)
                ylab2 = 'Amplitude (dB)'
            else:
                ylab2 = 'Amplitude'
            self.ax2_1.plot(times, v2, label='Input (STFT)', color='gray', linestyle='--', alpha=0.6)
            self.ax2_1.plot(times, u2, label='Capacitor (Ub)', color='orange')
            self.ax2_1.plot(times, m2, label='Meter Needle (M)', color='blue', linewidth=2)
            #self.ax2_1.set_title(f'Detector Channel 2 - Analyzing Band: {actual_freq_khz:.1f} kHz', fontsize=title_size)
            self.ax2_1.set_ylabel(ylab2, fontsize=label_size)
            self.ax2_1.set_xlabel('Time (s)', fontsize=label_size)
            self.ax2_1.legend(loc='upper right', fontsize=legend_size)
            self.ax2_1.tick_params(axis='both', labelsize=tick_size)
            self.ax2_1.grid(True)

        self.fig2.tight_layout()
        self.canvas2.draw_idle()

        # =============================================================
        # PESTAÑA 3: ESPECTRO MAX HOLD
        # =============================================================
        self.ax3_1.clear()

        # Extraemos el valor máximo de la matriz de la aguja a lo largo del eje del tiempo (axis=1)
        max_hold_ch1 = np.max(M1, axis=1) if M1 is not None else None
        max_hold_ch2 = np.max(M2, axis=1) if M2 is not None else None

        # Convertimos a dB si fue seleccionado
        if self.unit_var.get() == 'dB':
            plot_ch1 = 20 * np.log10(max_hold_ch1 + 1e-12) if max_hold_ch1 is not None else None
            plot_ch2 = 20 * np.log10(max_hold_ch2 + 1e-12) if max_hold_ch2 is not None else None
            ylabel3 = 'Magnitude (dB)'
        else:
            plot_ch1 = max_hold_ch1
            plot_ch2 = max_hold_ch2
            ylabel3 = 'Magnitude (mV)'

        # Aplicar ganancia de normalización de frecuencias si está habilitada
        if self.gain_freq_var.get():
            Gf = (np.pi*freqs * tp_val)/np.sin(np.pi*freqs * tp_val) # Ganancia de normalización (sinc)
            if plot_ch1 is not None:
                plot_ch1 *= Gf
            if plot_ch2 is not None:
                plot_ch2 *= Gf

        if channel == "Both":
            if plot_ch1 is not None:
                self.ax3_1.plot(freqs_khz, plot_ch1, label='Channel 1 (Quasi-Peak)', color='red', alpha=0.8)
            if plot_ch2 is not None:
                self.ax3_1.plot(freqs_khz, plot_ch2, label='Channel 2 (Quasi-Peak)', color='blue', alpha=0.8)
        elif channel == "Channel 1":
            self.ax3_1.plot(freqs_khz, plot_ch1, label='Channel 1 (Quasi-Peak)', color='red', alpha=0.8)
        elif channel == "Channel 2":
            self.ax3_1.plot(freqs_khz, plot_ch2, label='Channel 2 (Quasi-Peak)', color='blue', alpha=0.8)
        
        #self.ax3_1.set_title(f"Final EMI Quasi-Peak Spectrum ({total_ffts * step_ms:.2f} seconds analyzed)", fontsize=title_size)
        self.ax3_1.set_xlabel('Frequency (kHz)', fontsize=label_size)
        self.ax3_1.set_ylabel(ylabel3, fontsize=label_size)
        self.ax3_1.set_xlim(0, 150) # Límite normal de la Banda A
        self.ax3_1.legend(fontsize=legend_size)
        self.ax3_1.tick_params(axis='both', labelsize=tick_size)
        self.ax3_1.grid(True)

        self.fig3.tight_layout()
        self.canvas3.draw_idle()

        # =============================================================
        # PESTAÑA 5: PRE-DETECTOR SPECTRUM
        # =============================================================
        self.ax5_1.clear()

        # Convertimos a dB si fue seleccionado
        if self.unit_var.get() == 'dB':
            plot_max_ch1 = 20 * np.log10(max_pre_ch1 + 1e-12) if max_pre_ch1 is not None else None
            plot_mean_ch1 = 20 * np.log10(mean_pre_ch1 + 1e-12) if mean_pre_ch1 is not None else None
            plot_rms_ch1 = 20 * np.log10(rms_pre_ch1 + 1e-12) if rms_pre_ch1 is not None else None
            plot_max_ch2 = 20 * np.log10(max_pre_ch2 + 1e-12) if max_pre_ch2 is not None else None
            plot_mean_ch2 = 20 * np.log10(mean_pre_ch2 + 1e-12) if mean_pre_ch2 is not None else None
            plot_rms_ch2 = 20 * np.log10(rms_pre_ch2 + 1e-12) if rms_pre_ch2 is not None else None
            ylabel5 = 'Magnitude (dB)'
        else:
            plot_max_ch1 = max_pre_ch1
            plot_mean_ch1 = mean_pre_ch1
            plot_rms_ch1 = rms_pre_ch1
            plot_max_ch2 = max_pre_ch2
            plot_mean_ch2 = mean_pre_ch2
            plot_rms_ch2 = rms_pre_ch2
            ylabel5 = 'Magnitude (mV)'

        # Aplicar ganancia de normalización de frecuencias si está habilitada
        if self.gain_freq_var.get():
            Gf = (np.pi*freqs * tp_val)/np.sin(np.pi*freqs * tp_val) # Ganancia de normalización (sinc)
            if plot_max_ch1 is not None:
                plot_max_ch1 *= Gf
            if plot_mean_ch1 is not None:
                plot_mean_ch1 *= Gf
            if plot_rms_ch1 is not None:
                plot_rms_ch1 *= Gf
            if plot_max_ch2 is not None:
                plot_max_ch2 *= Gf
            if plot_mean_ch2 is not None:
                plot_mean_ch2 *= Gf
            if plot_rms_ch2 is not None:
                plot_rms_ch2 *= Gf

        if channel == "Both":
            if plot_max_ch1 is not None:
                self.ax5_1.plot(freqs_khz, plot_max_ch1, label='Ch1 Max Pre-detector', color='red', alpha=0.8)
            if plot_mean_ch1 is not None:
                self.ax5_1.plot(freqs_khz, plot_mean_ch1, label='Ch1 Mean Pre-detector', color='red', linestyle='--', alpha=0.8)
            if plot_rms_ch1 is not None:
                self.ax5_1.plot(freqs_khz, plot_rms_ch1, label='Ch1 RMS Pre-detector', color='red', linestyle=':', alpha=0.8)
            if plot_max_ch2 is not None:
                self.ax5_1.plot(freqs_khz, plot_max_ch2, label='Ch2 Max Pre-detector', color='blue', alpha=0.8)
            if plot_mean_ch2 is not None:
                self.ax5_1.plot(freqs_khz, plot_mean_ch2, label='Ch2 Mean Pre-detector', color='blue', linestyle='--', alpha=0.8)
            if plot_rms_ch2 is not None:
                self.ax5_1.plot(freqs_khz, plot_rms_ch2, label='Ch2 RMS Pre-detector', color='blue', linestyle=':', alpha=0.8)
        elif channel == "Channel 1":
            if plot_max_ch1 is not None:
                self.ax5_1.plot(freqs_khz, plot_max_ch1, label='Ch1 Max Pre-detector', color='red', alpha=0.8)
            if plot_mean_ch1 is not None:
                self.ax5_1.plot(freqs_khz, plot_mean_ch1, label='Ch1 Mean Pre-detector', color='blue', alpha=0.8)
            if plot_rms_ch1 is not None:
                self.ax5_1.plot(freqs_khz, plot_rms_ch1, label='Ch1 RMS Pre-detector', color='green', alpha=0.8)
        elif channel == "Channel 2":
            if plot_max_ch2 is not None:
                self.ax5_1.plot(freqs_khz, plot_max_ch2, label='Ch2 Max Pre-detector', color='red', alpha=0.8)
            if plot_mean_ch2 is not None:
                self.ax5_1.plot(freqs_khz, plot_mean_ch2, label='Ch2 Mean Pre-detector', color='blue', alpha=0.8)
            if plot_rms_ch2 is not None:
                self.ax5_1.plot(freqs_khz, plot_rms_ch2, label='Ch2 RMS Pre-detector', color='green', alpha=0.8)
        
        #self.ax5_1.set_title(f"Pre-Detector Spectra (Max, Mean, RMS) ({total_ffts * step_ms:.2f} seconds analyzed)", fontsize=title_size)
        self.ax5_1.set_xlabel('Frequency (kHz)', fontsize=label_size)
        self.ax5_1.set_ylabel(ylabel5, fontsize=label_size)
        self.ax5_1.set_xlim(0, 150) # Límite normal de la Banda A
        self.ax5_1.legend(fontsize=legend_size)
        self.ax5_1.tick_params(axis='both', labelsize=tick_size)
        self.ax5_1.grid(True)

        self.fig5.tight_layout()
        self.canvas5.draw_idle()

        # =============================================================
        # PESTAÑA 6: CISPR AVERAGE SPECTRUM
        # =============================================================
        self.ax6_1.clear()

        # Convertimos a dB si fue seleccionado
        if self.unit_var.get() == 'dB':
            plot_cispr_ch1 = 20 * np.log10(max_cispr_ch1 + 1e-12) if max_cispr_ch1 is not None else None
            plot_cispr_ch2 = 20 * np.log10(max_cispr_ch2 + 1e-12) if max_cispr_ch2 is not None else None
            ylabel6 = 'Magnitude (dB)'
        else:
            plot_cispr_ch1 = max_cispr_ch1
            plot_cispr_ch2 = max_cispr_ch2
            ylabel6 = 'Magnitude (mV)'

        # Aplicar ganancia de normalización de frecuencias si está habilitada
        if self.gain_freq_var.get():
            Gf = (np.pi*freqs * tp_val)/np.sin(np.pi*freqs * tp_val) # Ganancia de normalización (sinc)
            if plot_cispr_ch1 is not None:
                plot_cispr_ch1 *= Gf
            if plot_cispr_ch2 is not None:
                plot_cispr_ch2 *= Gf

        if channel == "Both":
            if plot_cispr_ch1 is not None:
                self.ax6_1.plot(freqs_khz, plot_cispr_ch1, label='Channel 1 (CISPR Average)', color='red', alpha=0.8)
            if plot_cispr_ch2 is not None:
                self.ax6_1.plot(freqs_khz, plot_cispr_ch2, label='Channel 2 (CISPR Average)', color='blue', alpha=0.8)
        elif channel == "Channel 1":
            self.ax6_1.plot(freqs_khz, plot_cispr_ch1, label='Channel 1 (CISPR Average)', color='red', alpha=0.8)
        elif channel == "Channel 2":
            self.ax6_1.plot(freqs_khz, plot_cispr_ch2, label='Channel 2 (CISPR Average)', color='blue', alpha=0.8)
        
        #self.ax6_1.set_title(f"CISPR Average Spectrum ({total_ffts * step_ms:.2f} seconds analyzed)", fontsize=title_size)
        self.ax6_1.set_xlabel('Frequency (kHz)', fontsize=label_size)
        self.ax6_1.set_ylabel(ylabel6, fontsize=label_size)
        self.ax6_1.set_xlim(0, 150) # Límite normal de la Banda A
        self.ax6_1.legend(fontsize=legend_size)
        self.ax6_1.tick_params(axis='both', labelsize=tick_size)
        self.ax6_1.grid(True)

        self.fig6.tight_layout()
        self.canvas6.draw_idle()

        # =============================================================
        # PESTAÑA 7: RMS-AVERAGE SPECTRUM
        # =============================================================
        self.ax7_1.clear()

        # Convertimos a dB si fue seleccionado
        if self.unit_var.get() == 'dB':
            plot_rms_ch1 = 20 * np.log10(max_rms_ch1 + 1e-12) if max_rms_ch1 is not None else None
            plot_rms_ch2 = 20 * np.log10(max_rms_ch2 + 1e-12) if max_rms_ch2 is not None else None
            ylabel7 = 'Magnitude (dB)'
        else:
            plot_rms_ch1 = max_rms_ch1
            plot_rms_ch2 = max_rms_ch2
            ylabel7 = 'Magnitude (mV)'

        # Aplicar ganancia de normalización de frecuencias si está habilitada
        if self.gain_freq_var.get():
            Gf = (np.pi*freqs * tp_val)/np.sin(np.pi*freqs * tp_val) # Ganancia de normalización (sinc)
            if plot_rms_ch1 is not None:
                plot_rms_ch1 *= Gf
            if plot_rms_ch2 is not None:
                plot_rms_ch2 *= Gf

        if channel == "Both":
            if plot_rms_ch1 is not None:
                self.ax7_1.plot(freqs_khz, plot_rms_ch1, label='Channel 1 (RMS Average)', color='red', alpha=0.8)
            if plot_rms_ch2 is not None:
                self.ax7_1.plot(freqs_khz, plot_rms_ch2, label='Channel 2 (RMS Average)', color='blue', alpha=0.8)
        elif channel == "Channel 1":
            self.ax7_1.plot(freqs_khz, plot_rms_ch1, label='Channel 1 (RMS Average)', color='red', alpha=0.8)
        elif channel == "Channel 2":
            self.ax7_1.plot(freqs_khz, plot_rms_ch2, label='Channel 2 (RMS Average)', color='blue', alpha=0.8)
        
        #self.ax7_1.set_title(f"RMS-Average Spectrum ({total_ffts * step_ms:.2f} seconds analyzed)", fontsize=title_size)
        self.ax7_1.set_xlabel('Frequency (kHz)', fontsize=label_size)
        self.ax7_1.set_ylabel(ylabel7, fontsize=label_size)
        self.ax7_1.set_xlim(0, 150) # Límite normal de la Banda A
        self.ax7_1.legend(fontsize=legend_size)
        self.ax7_1.tick_params(axis='both', labelsize=tick_size)
        self.ax7_1.grid(True)

        self.fig7.tight_layout()
        self.canvas7.draw_idle()

        # Guardar datos actuales para poder grabarlos luego
        self.last_freqs = freqs.copy()
        if channel == "Both":
            self.last_plot_ch1 = plot_ch1.copy()
            self.last_plot_ch2 = plot_ch2.copy()
        elif channel == "Channel 1":
            self.last_plot_ch1 = plot_ch1.copy()
            self.last_plot_ch2 = None
        elif channel == "Channel 2":
            self.last_plot_ch1 = None
            self.last_plot_ch2 = plot_ch2.copy()
        self.last_ylabel = ylabel3
        self.record_btn.config(state=tk.NORMAL)
        self.stats_btn.config(state=tk.NORMAL)

    def calculate_stats(self):
        """Calcula y muestra la media y desviación estándar de los espectros Max-Hold por canal"""
        if self.last_plot_ch1 is None and self.last_plot_ch2 is None:
            messagebox.showwarning("Aviso", "No hay datos para calcular estadísticas. Procese primero un archivo.")
            return
        
        if self.last_plot_ch1 is not None:
            mean_ch1 = np.mean(self.last_plot_ch1)
            std_ch1 = np.std(self.last_plot_ch1)
            print(f"Canal 1 - Media: {mean_ch1:.4f}, Desviación Estándar: {std_ch1:.4f}")
        
        if self.last_plot_ch2 is not None:
            mean_ch2 = np.mean(self.last_plot_ch2)
            std_ch2 = np.std(self.last_plot_ch2)
            print(f"Canal 2 - Media: {mean_ch2:.4f}, Desviación Estándar: {std_ch2:.4f}")
    def record_spectrum(self):
        """Agrega el espectro actual a la lista de grabaciones"""
        if self.last_freqs is None:
            messagebox.showwarning("Aviso", "No hay datos para grabar. Procese primero un archivo.")
            return
        
        # Crear etiqueta usando el texto ingresado por el usuario (o fallback automático)
        label = self.save_label_var.get().strip()
        if not label:
            timestamp = datetime.datetime.now().strftime("%H:%M:%S")
            label = f"Grabación {len(self.recorded_spectra)+1} ({timestamp})"
        
        # Guardar los datos
        self.recorded_spectra.append({
            'freqs': self.last_freqs,
            'ch1': self.last_plot_ch1,
            'ch2': self.last_plot_ch2,
            'label': label,
            'ylabel': self.last_ylabel
        })
        
        # Redibujar pestaña 4
        self.redraw_recorded_spectra()
        messagebox.showinfo("Éxito", f"Espectro grabado: {label}")

    def redraw_recorded_spectra(self):
        """Redibuja la pestaña 4 con todos los espectros grabados"""
        label_size = int(self.label_size_var.get())
        legend_size = int(self.legend_size_var.get())
        title_size = int(self.title_size_var.get())
        tick_size = int(self.tick_size_var.get())
        
        self.ax4_1.clear()
        
        if not self.recorded_spectra:
            self.ax4_1.text(0.5, 0.5, 'No recordings', ha='center', va='center', transform=self.ax4_1.transAxes)
            self.fig4.tight_layout()
            self.canvas4.draw_idle()
            return
        
        # Colores para las líneas (ciclando si hay muchas)
        colors = ['red', 'blue', 'green', 'orange', 'purple', 'brown', 'pink', 'gray']
        
        for idx, data in enumerate(self.recorded_spectra):
            color = colors[idx % len(colors)]
            freqs_khz = data['freqs'] / 1000
            if data['ch1'] is not None:
                self.ax4_1.plot(freqs_khz, data['ch1'], label=data['label'] + ' ', 
                               color=color, linestyle='-', alpha=0.7, linewidth=1.5)
            if data['ch2'] is not None:
                self.ax4_1.plot(freqs_khz, data['ch2'], label=data['label'] + ' (Ch2)', 
                               color=color, linestyle='--', alpha=0.7, linewidth=1.5)
        
        #self.ax4_1.set_title("Recorded Spectra - Comparison", fontsize=title_size)
        self.ax4_1.set_xlabel('Frequency (kHz)', fontsize=label_size)
        self.ax4_1.set_ylabel(self.recorded_spectra[0]['ylabel'], fontsize=label_size)
        self.ax4_1.set_xlim(0, 150)
        self.ax4_1.legend(loc='upper right', fontsize=legend_size)
        self.ax4_1.tick_params(axis='both', labelsize=tick_size)
        self.ax4_1.grid(True)
        
        self.fig4.tight_layout()
        self.canvas4.draw_idle()

    def clear_recorded(self):
        """Borra todos los espectros grabados"""
        if not self.recorded_spectra:
            messagebox.showinfo("Aviso", "No hay grabaciones para borrar.")
            return
        
        if messagebox.askyesno("Confirmar", "¿Borrar todas las grabaciones?"):
            self.recorded_spectra.clear()
            self.ax4_1.clear()
            self.ax4_1.text(0.5, 0.5, 'Sin grabaciones', ha='center', va='center', transform=self.ax4_1.transAxes)
            self.fig4.tight_layout()
            self.canvas4.draw_idle()
            messagebox.showinfo("Éxito", "Grabaciones borradas.")

if __name__ == '__main__':
    app = PlotApp()
    app.mainloop()