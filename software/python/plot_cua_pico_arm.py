import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import struct
import numpy as np
import os
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import matplotlib.pyplot as plt

class VisualizadorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Visualizador DSP Multi-Espectro - CISPR Band A")
        self.root.geometry("1400x900")
        self.root.minsize(1100, 700)

        self.style = ttk.Style(self.root)
        self.style.configure("TButton", font=("Arial", 6), padding=(2, 1))
        self.style.configure("TLabel", font=("Arial", 7))
        self.style.configure("TRadiobutton", font=("Arial", 7))
        self.style.configure("TCheckbutton", font=("Arial", 7))
        self.style.configure("TCombobox", font=("Arial", 7))
        self.style.configure("TSpinbox", font=("Arial", 7))
        
        # Datos en bruto acumulados (M, 12, 2820)
        self.raw_data_pool = None 
        self.num_bins = 2820
        
        # Vector de frecuencias: 9 kHz a 150 kHz con pasos de 50 Hz (2820 puntos)
        self.freqs = np.array([8954.3694 + i * 50.0244 for i in range(self.num_bins)]) / 1000.0 # En kHz
        
        # Diccionario para almacenar las curvas de corrección cargadas por cada canal/vista
        self.loaded_corrections = {}
        
        # Variables globales para almacenar los últimos datos graficados (Necesarios para el Click de inspección)
        self.current_y_max = None
        self.current_y_avg = None
        self.current_y_rms = None
        self.current_y_std = None
        self.current_unit = ""
        self.current_unit_base = ""
        self.current_sd_type = ""
        
        self.create_widgets()
        self.init_plots()

    def create_widgets(self):
        # --- Panel de Control Lateral (Izquierda) ---
        sidebar = ttk.Frame(self.root, padding="2", width=270)
        sidebar.pack(side=tk.LEFT, fill=tk.Y, expand=False)
        sidebar.pack_propagate(False)
        
        # Botón de Carga
        btn_load = ttk.Button(sidebar, text="📂 Cargar Archivos (.bin)", command=self.load_files)
        btn_load.pack(fill=tk.X, pady=1)
        
        self.lbl_info = ttk.Label(sidebar, text="Ningún archivo cargado", wraplength=280, font=('Arial', 5, 'italic'))
        self.lbl_info.pack(fill=tk.X, pady=2)
        
        ttk.Separator(sidebar, orient='horizontal').pack(fill=tk.X, pady=5)
        
        # --- Selector de Vista Individual ---
        ttk.Label(sidebar, text="📋 Seleccionar Gráfica a Mostrar:", font=('Arial', 5, 'bold')).pack(anchor=tk.W)
        self.combo_view = ttk.Combobox(sidebar, values=[
            "Ch1 Pre-detector (Voltaje)",
            "Ch2 Pre-detector (Corriente)",
            "Ch1 Quasi-Peak (Voltaje)",
            "Ch2 Quasi-Peak (Corriente)"
        ], state="readonly")
        self.combo_view.set("Ch1 Pre-detector (Voltaje)")
        self.combo_view.pack(fill=tk.X, pady=2)
        self.combo_view.bind("<<ComboboxSelected>>", lambda e: self.update_plots())
        
        ttk.Separator(sidebar, orient='horizontal').pack(fill=tk.X, pady=5)
        
        # --- Configuración de Recta Lineal (y = mx + b) ---
        ttk.Label(sidebar, text="Ajuste Lineal Canal 1 (Voltaje):", font=('Arial', 5, 'bold')).pack(anchor=tk.W)
        frame_ch1_line = ttk.Frame(sidebar)
        frame_ch1_line.pack(fill=tk.X, pady=2)
        
        ttk.Label(frame_ch1_line, text="m (Pendiente):").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.entry_m1 = ttk.Entry(frame_ch1_line, width=12)
        self.entry_m1.insert(0, "1.0")
        self.entry_m1.grid(row=0, column=1, padx=5, pady=2)
        
        ttk.Label(frame_ch1_line, text="b (Intercepto):").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.entry_b1 = ttk.Entry(frame_ch1_line, width=12)
        self.entry_b1.insert(0, "0.0")
        self.entry_b1.grid(row=1, column=1, padx=5, pady=2)
        
        ttk.Label(sidebar, text="Ajuste Lineal Canal 2 (Corriente):", font=('Arial', 5, 'bold')).pack(anchor=tk.W, pady=(10,0))
        frame_ch2_line = ttk.Frame(sidebar)
        frame_ch2_line.pack(fill=tk.X, pady=2)
        
        ttk.Label(frame_ch2_line, text="m (Pendiente):").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.entry_m2 = ttk.Entry(frame_ch2_line, width=12)
        self.entry_m2.insert(0, "1.0")
        self.entry_m2.grid(row=0, column=1, padx=5, pady=2)
        
        ttk.Label(frame_ch2_line, text="b (Intercepto):").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.entry_b2 = ttk.Entry(frame_ch2_line, width=12)
        self.entry_b2.insert(0, "0.0")
        self.entry_b2.grid(row=1, column=1, padx=5, pady=2)
        
        ttk.Separator(sidebar, orient='horizontal').pack(fill=tk.X, pady=2)

        # --- Ganancias Ajustables Adicionales para Quasi-Peak ---
        ttk.Label(sidebar, text="🚀 Ganancias Adicionales Quasi-Peak:", font=('Arial', 5, 'bold')).pack(anchor=tk.W)
        frame_qp_gains = ttk.Frame(sidebar)
        frame_qp_gains.pack(fill=tk.X, pady=2)

        # ... (Tus entradas de ganancia QP existentes) ...
        ttk.Label(frame_qp_gains, text="Gain QP Ch1:").grid(row=0, column=0, sticky=tk.W, pady=2)
        self.entry_g_qp1 = ttk.Entry(frame_qp_gains, width=12)
        self.entry_g_qp1.insert(0, "1.0")
        self.entry_g_qp1.grid(row=0, column=1, padx=5, pady=2)

        # ... (Tus entradas de ganancia QP existentes) ...
        ttk.Label(frame_qp_gains, text="Gain QP Ch2:").grid(row=1, column=0, sticky=tk.W, pady=2)
        self.entry_g_qp2 = ttk.Entry(frame_qp_gains, width=12)
        self.entry_g_qp2.insert(0, "1.0")
        self.entry_g_qp2.grid(row=1, column=1, padx=5, pady=2)

        ttk.Separator(sidebar, orient='horizontal').pack(fill=tk.X, pady=2)
        
        # --- Configuración de Unidades ---
        ttk.Label(sidebar, text="Unidades Canal 1 (Ch1):", font=('Arial', 5, 'bold')).pack(anchor=tk.W)
        self.unit_ch1 = tk.StringVar(value="mV")
        ttk.Radiobutton(sidebar, text="Lineal (mV)", variable=self.unit_ch1, value="mV", command=self.update_plots).pack(anchor=tk.W)
        ttk.Radiobutton(sidebar, text="Logarítmico (dBµV)", variable=self.unit_ch1, value="dBuV", command=self.update_plots).pack(anchor=tk.W)
        
        ttk.Label(sidebar, text="Unidades Canal 2 (Ch2):", font=('Arial', 5, 'bold')).pack(anchor=tk.W, pady=(10,0))
        self.unit_ch2 = tk.StringVar(value="mA")
        ttk.Radiobutton(sidebar, text="Lineal (mA)", variable=self.unit_ch2, value="mA", command=self.update_plots).pack(anchor=tk.W)
        ttk.Radiobutton(sidebar, text="Logarítmico (dBµA)", variable=self.unit_ch2, value="dBuA", command=self.update_plots).pack(anchor=tk.W)
        
        ttk.Separator(sidebar, orient='horizontal').pack(fill=tk.X, pady=2)

        # --- Configuración e Integración de Desviación Estándar ---
        ttk.Label(sidebar, text="📊 Desviación Estándar (Eje Derecho):", font=('Arial', 5  , 'bold')).pack(anchor=tk.W)
        
        self.show_sd = tk.BooleanVar(value=True)
        ttk.Checkbutton(sidebar, text="Mostrar STD en Gráfica", variable=self.show_sd, command=self.update_plots).pack(anchor=tk.W, pady=2)
        
        self.sd_type = tk.StringVar(value="Absoluta")
        ttk.Radiobutton(sidebar, text="Absoluta (Lineal)", variable=self.sd_type, value="Absoluta", command=self.update_plots).pack(anchor=tk.W)
        ttk.Radiobutton(sidebar, text="Porcentual (%)", variable=self.sd_type, value="Porcentual", command=self.update_plots).pack(anchor=tk.W)
        
        ttk.Separator(sidebar, orient='horizontal').pack(fill=tk.X, pady=2)

        # --- Configuración de Rangos / Límites de los Ejes Y ---
        ttk.Label(sidebar, text="🎛️ Rangos Visualización Ejes Y:", font=('Arial', 5, 'bold')).pack(anchor=tk.W)
        frame_lims = ttk.Frame(sidebar)
        frame_lims.pack(fill=tk.X, pady=2)

        # Eje Izquierdo (Amplitud)
        self.limit_left_enable = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame_lims, text="Fijar Amplitud (Eje Izq.)", variable=self.limit_left_enable, command=self.update_plots).grid(row=0, column=0, columnspan=4, sticky=tk.W, pady=2)
        
        ttk.Label(frame_lims, text="Min:").grid(row=1, column=0, sticky=tk.W)
        self.entry_lim_left_min = ttk.Entry(frame_lims, width=8)
        self.entry_lim_left_min.insert(0, "0.0")
        self.entry_lim_left_min.grid(row=1, column=1, padx=2)
        
        ttk.Label(frame_lims, text="Max:").grid(row=1, column=2, sticky=tk.W)
        self.entry_lim_left_max = ttk.Entry(frame_lims, width=8)
        self.entry_lim_left_max.insert(0, "100.0")
        self.entry_lim_left_max.grid(row=1, column=3, padx=2)

        # Eje Derecho (STD)
        self.limit_right_enable = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame_lims, text="Fijar STD (Eje Der.)", variable=self.limit_right_enable, command=self.update_plots).grid(row=2, column=0, columnspan=4, sticky=tk.W, pady=(6,2))
        
        ttk.Label(frame_lims, text="Min:").grid(row=3, column=0, sticky=tk.W)
        self.entry_lim_right_min = ttk.Entry(frame_lims, width=8)
        self.entry_lim_right_min.insert(0, "0.0")
        self.entry_lim_right_min.grid(row=3, column=1, padx=2)
        
        ttk.Label(frame_lims, text="Max:").grid(row=3, column=2, sticky=tk.W)
        self.entry_lim_right_max = ttk.Entry(frame_lims, width=8)
        self.entry_lim_right_max.insert(0, "20.0")
        self.entry_lim_right_max.grid(row=3, column=3, padx=2)

        # Instrucciones de uso dinámico
        ttk.Separator(sidebar, orient='horizontal').pack(fill=tk.X, pady=2)
        ttk.Label(sidebar, text="💡 Tip: Haz click en cualquier parte de la gráfica para inspeccionar los valores en esa frecuencia.", 
                  font=('Arial', 5, 'italic'), foreground="blue", wraplength=280).pack(anchor=tk.W)

        ttk.Separator(sidebar, orient='horizontal').pack(fill=tk.X, pady=2)

        # --- Sección de Corrección Dinámica por Frecuencia ---
        ttk.Label(sidebar, text="🎯 Corrección por Frecuencia:", font=('Arial', 5, 'bold')).pack(anchor=tk.W)
        btn_load_corr = ttk.Button(sidebar, text="📁 Cargar Curva (.txt)", command=self.cargar_curva_correccion)
        btn_load_corr.pack(fill=tk.X, pady=1)
        
        self.lbl_corr_status = ttk.Label(sidebar, text="Corrección Frec.: No aplicada", font=('Arial', 5, 'italic'), wraplength=280)
        self.lbl_corr_status.pack(fill=tk.X, pady=2)
        
        btn_clear_corr = ttk.Button(sidebar, text="❌ Quitar Corrección", command=self.limpiar_curva_correccion)
        btn_clear_corr.pack(fill=tk.X, pady=1)
        
        ttk.Separator(sidebar, orient='horizontal').pack(fill=tk.X, pady=2)
        
        # --- Personalización de Tamaños de Fuente ---
        ttk.Label(sidebar, text="Tamaño Etiquetas / Título:", font=('Arial', 5, 'bold')).pack(anchor=tk.W)
        self.spin_labels = ttk.Spinbox(sidebar, from_=8, to=24, width=5, command=self.update_plots)
        self.spin_labels.set(12)
        self.spin_labels.pack(anchor=tk.W, pady=2)
        
        ttk.Label(sidebar, text="Tamaño Leyendas:", font=('Arial', 5, 'bold')).pack(anchor=tk.W, pady=(5,0))
        self.spin_legends = ttk.Spinbox(sidebar, from_=6, to=18, width=5, command=self.update_plots)
        self.spin_legends.set(10)
        self.spin_legends.pack(anchor=tk.W, pady=2)
        
        ttk.Label(sidebar, text="Tamaño Ticks (Ejes):", font=('Arial', 5, 'bold')).pack(anchor=tk.W, pady=(5,0))
        self.spin_ticks = ttk.Spinbox(sidebar, from_=6, to=18, width=5, command=self.update_plots)
        self.spin_ticks.set(10)
        self.spin_ticks.pack(anchor=tk.W, pady=2)
        
        # Botones de Acción Inferiores
        ttk.Separator(sidebar, orient='horizontal').pack(fill=tk.X, pady=2)
        
        btn_update = ttk.Button(sidebar, text="🔄 Actualizar Gráfica", command=self.update_plots)
        btn_update.pack(fill=tk.X, pady=1)
        
        # --- NUEVO BOTÓN AGREGADO ---
        btn_spectrogram = ttk.Button(sidebar, text="🌌 Ver Espectrograma (Cascada)", command=self.mostrar_espectrograma)
        btn_spectrogram.pack(fill=tk.X, pady=1)
        
        btn_save = ttk.Button(sidebar, text="💾 Guardar Imagen (Alta Res)", command=self.save_high_res)
        btn_save.pack(fill=tk.X, pady=2)

        # --- Área de Gráficas (Derecha) ---
        self.plot_container = ttk.Frame(self.root)
        self.plot_container.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def init_plots(self):
        self.fig, self.ax = plt.subplots(figsize=(10, 7))
        self.ax2 = self.ax.twinx() # Inicialización del eje Y espejo para STD
        
        self.ax.set_title("Cargue datos para visualizar el espectro")
        self.ax.set_xlabel("Frecuencia (kHz)")
        self.ax.set_ylabel("Amplitud")
        self.ax2.set_ylabel("Desviación Estándar (STD)")
        
        self.ax.grid(True, which='both', linestyle='--', linewidth=0.5)
        self.ax2.grid(False) 
        self.ax.set_xlim(9.0, 150.0)
            
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.plot_container)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        self.toolbar = NavigationToolbar2Tk(self.canvas, self.plot_container)
        self.toolbar.update()
        
        # Referencias para los elementos dinámicos del cursor click
        self.cursor_line = None
        self.annotation = None
        
        # Vincular el evento de clic en la gráfica de Matplotlib
        self.canvas.mpl_connect('button_press_event', self.on_plot_click)

    def on_plot_click(self, event):
        if event.inaxes is None or self.raw_data_pool is None:
            return
        if self.toolbar.mode != "":
            return
        if self.current_y_max is None:
            return

        x_click = event.xdata
        idx = np.abs(self.freqs - x_click).argmin()
        freq_val = self.freqs[idx]

        val_max = self.current_y_max[idx]
        val_avg = self.current_y_avg[idx]
        val_rms = self.current_y_rms[idx]

        text_box = f"📍 Freq: {freq_val:.2f} kHz\n"
        text_box += f"🔴 MAX: {val_max:.3f} {self.current_unit}\n"
        text_box += f"🟢 AVG: {val_avg:.3f} {self.current_unit}\n"
        text_box += f"🔵 RMS: {val_rms:.3f} {self.current_unit}"

        if self.current_y_std is not None:
            val_std = self.current_y_std[idx]
            unit_std = "%" if self.current_sd_type == "Porcentual" else self.current_unit_base
            text_box += f"\n🟤 STD: {val_std:.2f} {unit_std}"

        if self.cursor_line:
            try: self.cursor_line.remove()
            except: pass
        self.cursor_line = self.ax.axvline(x=freq_val, color='black', linestyle=':', alpha=0.7, linewidth=1.5)

        if self.annotation:
            try: self.annotation.remove()
            except: pass

        xy_pos = (0.02, 0.95)
        ha_pos = "left"

        bbox_props = dict(boxstyle="round,pad=0.5", fc="#FFFFFF", alpha=0.9, ec="#333333", lw=1.5)
        self.annotation = self.ax.annotate(
            text_box, xy=xy_pos, xycoords='axes fraction',
            va="top", ha=ha_pos, bbox=bbox_props, fontsize=10, family='monospace', fontweight='bold'
        )
        self.canvas.draw_idle()

    def load_files(self):
        files = filedialog.askopenfilenames(filetypes=[("Archivos binarios", "*.bin"), ("Todos", "*.*")])
        if not files: return
        
        all_buffers = []
        total_buffers_parsed = 0
        
        try:
            for filepath in files:
                with open(filepath, 'rb') as f:
                    while True:
                        len_bytes = f.read(4)
                        if not len_bytes: break 
                        
                        n_bytes = struct.unpack('<I', len_bytes)[0]
                        buf = f.read(n_bytes)
                        
                        if len(buf) < n_bytes: break 
                        
                        expected_bytes = 12 * self.num_bins * 4
                        if n_bytes == expected_bytes:
                            data = np.frombuffer(buf, dtype=np.float32).reshape(12, self.num_bins)
                            all_buffers.append(data)
                            total_buffers_parsed += 1
                            
            if not all_buffers:
                raise ValueError("No se encontraron bloques de datos válidos.")
            
            self.raw_data_pool = np.array(all_buffers)
            self.lbl_info.config(text=f"Cargados: {len(files)} archivo(s)\nTotal bloques de 3s: {total_buffers_parsed}")
            self.update_plots()
            
        except Exception as e:
            messagebox.showerror("Error de lectura", f"No se pudo parsear el archivo binario.\nDetalle: {e}")

    def cargar_curva_correccion(self):
        win_id = self.combo_view.current()
        path = filedialog.askopenfilename(filetypes=[("Archivos de Texto", "*.txt")])
        if not path: return
        
        try:
            data = np.loadtxt(path, skiprows=3)
            if data.ndim != 2 or data.shape[1] != 2:
                raise ValueError("Formato incorrecto. Se esperan 2 columnas (Freq y Factor).")
                
            self.loaded_corrections[win_id] = {
                'freqs': data[:, 0],
                'factors': data[:, 1],
                'filename': os.path.basename(path)
            }
            
            self.update_plots() 
            messagebox.showinfo("Éxito", "Curva de calibración de frecuencia acoplada con éxito.")
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo interpretar el archivo de corrección:\n{e}")

    def limpiar_curva_correccion(self):
        win_id = self.combo_view.current()
        if win_id in self.loaded_corrections:
            del self.loaded_corrections[win_id]
            self.update_plots()
            messagebox.showinfo("Limpieza", "Se ha removido la curva de corrección para esta vista.")

    def process_statistical_data(self):
        combined_spectra = np.zeros((12, self.num_bins), dtype=np.float32)
        for idx in range(12):
            if idx in [0, 3, 6, 9]: 
                combined_spectra[idx] = np.max(self.raw_data_pool[:, idx, :], axis=0)
            elif idx in [1, 4, 7, 10]: 
                combined_spectra[idx] = np.mean(self.raw_data_pool[:, idx, :], axis=0)
            elif idx in [2, 5, 8, 11]: 
                combined_spectra[idx] = np.sqrt(np.mean(self.raw_data_pool[:, idx, :]**2, axis=0))
        return combined_spectra

    def apply_final_units(self, v_linear, unit_type):
        if unit_type in ["dBuV", "dBuA"]:
            v_safe = np.clip(v_linear, 1e-12, None)
            return 20 * np.log10(v_safe / 1e-3)
        return v_linear

    def update_plots(self):
            if self.raw_data_pool is None: return 
            
            try:
                m1 = float(self.entry_m1.get())
                b1 = float(self.entry_b1.get())
                m2 = float(self.entry_m2.get())
                b2 = float(self.entry_b2.get())
                gain_qp1 = float(self.entry_g_qp1.get())
                gain_qp2 = float(self.entry_g_qp2.get())
            except ValueError:
                messagebox.showwarning("Atención", "Los parámetros 'm', 'b' y 'Gain QP' deben ser numéricos.")
                return

            f_labels = int(self.spin_labels.get())
            f_legends = int(self.spin_legends.get())
            f_ticks = int(self.spin_ticks.get())
            
            spectra = self.process_statistical_data()
            u_ch1 = self.unit_ch1.get()
            u_ch2 = self.unit_ch2.get()
            
            view_idx = self.combo_view.current()
            
            if view_idx == 0:
                i_max, i_mean, i_rms, m, b, unit, title, unit_base = 0, 1, 2, m1, b1, u_ch1, "Pre-detector Ch1 (Voltaje)", "mV"
            elif view_idx == 1:
                i_max, i_mean, i_rms, m, b, unit, title, unit_base = 3, 4, 5, m2, b2, u_ch2, "Pre-detector Ch2 (Corriente)", "mA"
            elif view_idx == 2:
                i_max, i_mean, i_rms, m, b, unit, title, unit_base = 6, 7, 8, m1, b1, u_ch1, "Quasi-Peak Ch1 (Voltaje)", "mV"
            elif view_idx == 3:
                i_max, i_mean, i_rms, m, b, unit, title, unit_base = 9, 10, 11, m2, b2, u_ch2, "Quasi-Peak Ch2 (Corriente)", "mA"

            self.ax.clear()
            self.ax2.clear()
            
            self.ax2.yaxis.tick_right()
            self.ax2.yaxis.set_label_position('right')
            self.ax2.grid(False) 
            
            self.cursor_line = None
            self.annotation = None
            
            y_max_lin = (spectra[i_max] - b) / m
            y_mean_lin = (spectra[i_mean] - b) / m
            y_rms_lin = (spectra[i_rms] - b) / m
            
            corr_profile = self.loaded_corrections.get(view_idx)
            if corr_profile is not None:
                self.lbl_corr_status.config(text=f"Corrección Frec.: Aplicada ({corr_profile['filename']})", foreground="green")
                factors_vector = np.interp(self.freqs, corr_profile['freqs'], corr_profile['factors'])
                factors_vector = np.where(factors_vector == 0, 1.0, factors_vector)
                y_max_lin /= factors_vector
                y_mean_lin /= factors_vector
                y_rms_lin /= factors_vector
            else:
                self.lbl_corr_status.config(text="Corrección Frec.: No aplicada", foreground="black")
            
            if view_idx == 2:  
                y_max_lin *= gain_qp1
                y_mean_lin *= gain_qp1
                y_rms_lin *= gain_qp1
            elif view_idx == 3:  
                y_max_lin *= gain_qp2
                y_mean_lin *= gain_qp2
                y_rms_lin *= gain_qp2
            
            y_max = self.apply_final_units(y_max_lin, unit)
            y_mean = self.apply_final_units(y_mean_lin, unit)
            y_rms = self.apply_final_units(y_rms_lin, unit)
            
            line_max, = self.ax.plot(self.freqs, y_max, label="MAX", color="red", linewidth=2)
            line_avg, = self.ax.plot(self.freqs, y_mean, label="AVG", color="green", linewidth=2)
            line_rms, = self.ax.plot(self.freqs, y_rms, label="RMS", color="blue", linewidth=2)
            
            lines_pool = [line_max, line_avg, line_rms]

            sd_data = None
            if self.show_sd.get():
                self.ax2.get_yaxis().set_visible(True)
                variance = np.maximum(0, (y_rms_lin ** 2) - (y_mean_lin ** 2))
                sd_absolute = np.sqrt(variance)
                
                tipo_seleccionado = self.sd_type.get()
                if tipo_seleccionado == "Porcentual":
                    mean_safe = np.where(y_mean_lin == 0, 1e-12, y_mean_lin)
                    sd_data = (sd_absolute / np.abs(mean_safe)) * 100
                    y2_label = "STD [%]"
                    plot_color = "gray"
                else:
                    sd_data = sd_absolute
                    y2_label = f"STD [{unit_base}]"
                    plot_color = "chocolate"
                    
                line_sd, = self.ax2.plot(self.freqs, sd_data, label=f"STD", color=plot_color, linewidth=2, linestyle="--")
                lines_pool.append(line_sd)
                
                self.ax2.set_ylabel(y2_label, fontsize=f_labels, color=plot_color)
                self.ax2.tick_params(axis='y', labelsize=f_ticks, labelcolor=plot_color)
                
                if self.limit_right_enable.get():
                    try:
                        r_min = float(self.entry_lim_right_min.get())
                        r_max = float(self.entry_lim_right_max.get())
                        self.ax2.set_ylim(r_min, r_max)
                    except ValueError: pass
            else:
                self.ax2.get_yaxis().set_visible(False)

            self.ax.set_xlabel("Frequency [kHz]", fontsize=f_labels)
            self.ax.set_ylabel(f"Amplitude [{unit}]", fontsize=f_labels)
            self.ax.set_xlim(9.0, 150.0)
            self.ax.grid(True, which='both', linestyle='--', linewidth=0.5)
            self.ax.tick_params(axis='x', labelsize=f_ticks)
            self.ax.tick_params(axis='y', labelsize=f_ticks)
            
            if self.limit_left_enable.get():
                try:
                    l_min = float(self.entry_lim_left_min.get())
                    l_max = float(self.entry_lim_left_max.get())
                    self.ax.set_ylim(l_min, l_max)
                except ValueError: pass

            labels_pool = [l.get_label() for l in lines_pool]
            self.ax.legend(lines_pool, labels_pool, fontsize=f_legends, loc="upper right")
            
            self.current_y_max = y_max
            self.current_y_avg = y_mean
            self.current_y_rms = y_rms
            self.current_y_std = sd_data
            self.current_unit = unit
            self.current_unit_base = unit_base
            self.current_sd_type = self.sd_type.get()
            
            self.fig.tight_layout()
            self.canvas.draw()

    # --- NUEVA FUNCIÓN PARA EL RENDEREADO DEL ESPECTROGRAMA EN OTRA VENTANA ---
    def mostrar_espectrograma(self):
        if self.raw_data_pool is None:
            messagebox.showwarning("Atención", "No hay datos cargados para generar el espectrograma.")
            return
        
        try:
            m1 = float(self.entry_m1.get())
            b1 = float(self.entry_b1.get())
            m2 = float(self.entry_m2.get())
            b2 = float(self.entry_b2.get())
            gain_qp1 = float(self.entry_g_qp1.get())
            gain_qp2 = float(self.entry_g_qp2.get())
        except ValueError:
            messagebox.showwarning("Atención", "Los parámetros numéricos de ajuste lineal o ganancias son inválidos.")
            return

        view_idx = self.combo_view.current()
        
        # Mapear el índice MAX del detector seleccionado para la cascada temporal
        if view_idx == 0:
            idx, m, b, unit, title = 0, m1, b1, self.unit_ch1.get(), "Espectrograma Pre-detector Ch1 (Voltaje)"
        elif view_idx == 1:
            idx, m, b, unit, title = 3, m2, b2, self.unit_ch2.get(), "Espectrograma Pre-detector Ch2 (Corriente)"
        elif view_idx == 2:
            idx, m, b, unit, title = 6, m1, b1, self.unit_ch1.get(), "Espectrograma Quasi-Peak Ch1 (Voltaje)"
        elif view_idx == 3:
            idx, m, b, unit, title = 9, m2, b2, self.unit_ch2.get(), "Espectrograma Quasi-Peak Ch2 (Corriente)"

        # Extraer y procesar la matriz 2D completa en el dominio del tiempo (M, 2820 Bins)
        matrix_lin = (self.raw_data_pool[:, idx, :] - b) / m
        
        corr_profile = self.loaded_corrections.get(view_idx)
        if corr_profile is not None:
            factors_vector = np.interp(self.freqs, corr_profile['freqs'], corr_profile['factors'])
            factors_vector = np.where(factors_vector == 0, 1.0, factors_vector)
            matrix_lin /= factors_vector
        
        if view_idx == 2:
            matrix_lin *= gain_qp1
        elif view_idx == 3:
            matrix_lin *= gain_qp2
            
        matrix_final = self.apply_final_units(matrix_lin, unit)
        
        # Crear la nueva ventana flotante (Toplevel)
        spec_window = tk.Toplevel(self.root)
        spec_window.title(f"Cascada Temporal - {title}")
        spec_window.geometry("900x650")
        
        container = ttk.Frame(spec_window, padding="10")
        container.pack(fill=tk.BOTH, expand=True)
        
        fig, ax = plt.subplots(figsize=(8, 5))
        
        # Calcular límites temporales del eje Y (Cada bloque equivale a 3 segundos)
        num_blocks = matrix_final.shape[0]
        extent = [self.freqs[0], self.freqs[-1], 0, num_blocks * 3]
        
        # Renderizado de la matriz de espectro continuo a lo largo del tiempo
        im = ax.imshow(matrix_final, extent=extent, aspect='auto', origin='lower', cmap='viridis')
        
        ax.set_title(title, fontsize=12, fontweight='bold', pad=10)
        ax.set_xlabel("Frecuencia [kHz]", fontsize=10)
        ax.set_ylabel("Tiempo Acumulado [s]", fontsize=10)
        
        # Agregar la barra de colores que mapea la amplitud
        cbar = fig.colorbar(im, ax=ax)
        cbar.set_label(f"Intensidad de Amplitud [{unit}]", fontsize=10)
        
        fig.tight_layout()
        
        # Embeber la figura en el contenedor Tkinter Toplevel
        canvas = FigureCanvasTkAgg(fig, master=container)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        toolbar = NavigationToolbar2Tk(canvas, container)
        toolbar.update()
        canvas.draw()

    def save_high_res(self):
        if self.raw_data_pool is None:
            return messagebox.showwarning("!", "No hay datos procesados para guardar.")
            
        view_name = self.combo_view.get().replace(" ", "_").replace("(", "").replace(")", "")
        filename = filedialog.asksaveasfilename(
            defaultextension=".png", 
            initialfile=f"Espectro_{view_name}.png",
            filetypes=[("Imagen PNG", "*.png"), ("Todo", "*.*")]
        )
        if filename:
            self.fig.savefig(filename, dpi=300, bbox_inches='tight')
            messagebox.showinfo("Guardado", f"Gráfica exportada con éxito a 300 DPI:\n{filename}")

if __name__ == "__main__":
    root = tk.Tk()
    app = VisualizadorApp(root)
    root.mainloop()