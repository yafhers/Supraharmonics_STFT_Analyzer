import numpy as np
import matplotlib.pyplot as plt

# =====================================================================
# 1. PARÁMETROS
# =====================================================================
Fs = 409836              # Frecuencia de muestreo ajustada
T_DFT = 19.990e-3        # Tiempo de ventana ajustado
N = int(Fs * T_DFT) 
print(f"N muestras en la ventana: {N}")     
t = np.linspace(0, T_DFT, N, endpoint=False) 

w0 = 2 * np.pi * 70    

# =====================================================================
# 2. GENERACIÓN DE LA VENTANA 
# =====================================================================
A_filter = np.exp(-w0 * t) * (np.sin(w0 * t) - (w0 * t) * np.cos(w0 * t))

# Valor exacto de la tabla de la norma
t_Z_max = 17.387926e-3  

S = np.zeros(N)
for i, ti in enumerate(t):
    if ti <= t_Z_max:
        S[i] = 1.0  
    elif t_Z_max < ti < T_DFT:
        S[i] = 0.5 * (1.0 + np.cos(np.pi * (ti - t_Z_max) / (T_DFT - t_Z_max)))
    else:
        S[i] = 0.0

A_S = A_filter * S
W = A_S[::-1] # Inversión temporal

# =====================================================================
# 3. CONVERSIÓN A PUNTO FIJO Q15 Y EXPORTACIÓN A .COE PARA VIVADO
# =====================================================================
# A. Normalizar para que el valor máximo absoluto sea 1.0 (Rango máximo Q15)
W_max = np.max(np.abs(W))
W_NORM_Q15 = W / W_max 

# B. Convertir a enteros de 16-bits (Rango: -32768 a 32767)
# Se multiplica por 32767 (el máximo positivo en 16 bits con signo)
W_INT16 = np.round(W_NORM_Q15 * 32767).astype(int)

# C. Clipping por seguridad (evitar desbordamientos por redondeo)
W_INT16 = np.clip(W_INT16, -32768, 32767)

# D. Crear el archivo .coe
filename = "ventana_cispr_q15.coe"
with open(filename, "w") as f:
    f.write("memory_initialization_radix=16;\n")
    f.write("memory_initialization_vector=\n")
    
    for i, val in enumerate(W_INT16):
        # Convertir a Hexadecimal asegurando el Complemento a 2 para negativos
        # val & 0xFFFF enmascara el valor a 16 bits exactos
        hex_str = f"{val & 0xFFFF:04X}"
        
        # El último valor debe terminar con ';' en lugar de ','
        if i < len(W_INT16) - 1:
            f.write(f"{hex_str},\n")
        else:
            f.write(f"{hex_str};\n")

print(f"¡Archivo '{filename}' generado exitosamente!")
print(f"Factor de escala eliminado (deberás compensarlo en hardware): {W_max / np.mean(W):.4f}")

# =====================================================================
# 4. GRÁFICA DE VERIFICACIÓN
# =====================================================================
plt.figure(figsize=(10, 4))
# Graficamos la versión entera para verificar que está en el rango +-32767
plt.plot(t * 1000, W_INT16, label="Ventana Q15 (Enteros 16-bit)", color='red')
plt.axvline(t_Z_max * 1000, color='black', linestyle=':', label=f"Inicio transición ({t_Z_max*1000:.3f} ms)")
plt.title("Ventana Formato Q15 para ROM en FPGA")
plt.xlabel("Tiempo (ms)")
plt.ylabel("Amplitud (Unidades de Cuantización)")
plt.legend(loc="lower left")
plt.grid(True)
plt.tight_layout()
plt.show()