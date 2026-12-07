#%% Libraries

import numpy as np
import struct

#%% Definitions

# Signal Parameters
FFT_SIZE        = 3592          # Number of frequency bins per FFT frame
STEP_MS         = 1.2e-3        # Time step between FFT frames (1.2 ms)

# Quasi-Peak Detector (CISPR 16-1-1 Band A defaults)
TAU_C           = 14.461e-3     # Charge time constant (s)
TAU_D           = 508.16e-3     # Discharge time constant (s)
TAU_M           = 192e-3        # Mechanical indicator time constant (s)
QP_GAIN         = 1.3717        # Quasi-peak detector gain

#%% Functions

# Separate 32-bit words into two 16-bit channels (LSB = Ch1, MSB = Ch2)
def unpack_channels(words, g_tr1=1.0, g_tr2=1.0):
    ch1 = (words & 0xFFFF).astype(np.float32) * g_tr1
    ch2 = ((words >> 16) & 0xFFFF).astype(np.float32) * g_tr2
    return ch1, ch2

# Reshape flat channel data into a 2D spectrogram matrix (freq_bins x time_frames)
def build_spectrogram(channel_data, total_ffts):
    return channel_data[:total_ffts * FFT_SIZE].reshape((total_ffts, FFT_SIZE)).T

# Apply the full CISPR 16-1-1 quasi-peak detector (RCD circuit + mechanical indicator)
def apply_quasi_peak_detector(spectrogram, tau_c=TAU_C, tau_d=TAU_D, tau_m=TAU_M, gain=QP_GAIN):
    num_bins, num_frames = spectrogram.shape
    U_b     = np.zeros_like(spectrogram)
    y1      = np.zeros_like(spectrogram)
    M       = np.zeros_like(spectrogram)
    alpha_m = STEP_MS / tau_m

    for k in range(1, num_frames):
        A_k     = spectrogram[:, k]
        U_prev  = U_b[:, k-1]
        theta   = np.zeros(num_bins)

        mask = A_k > U_prev
        with np.errstate(invalid='ignore', divide='ignore'):
            ratio           = np.clip(U_prev[mask] / A_k[mask], -1.0, 1.0)
            theta[mask]     = np.arccos(ratio)

        # RCD circuit: charge proportional to input, discharge proportional to capacitor voltage
        trig_term   = (np.sin(theta) - theta * np.cos(theta)) / np.pi
        charge      = (STEP_MS / tau_c) * A_k * trig_term
        discharge   = (STEP_MS / tau_d) * U_prev
        U_b[:, k]   = U_prev + charge - discharge

        # Mechanical indicator
        U_gain      = U_b[:, k] * gain
        y1[:, k]    = y1[:, k-1] + alpha_m * (U_gain   - y1[:, k-1])
        M[:, k]     = M[:, k-1]  + alpha_m * (y1[:, k] - M[:, k-1])

    return U_b, M

# Compute the Max-Hold quasi-peak spectrum from a raw DDR buffer
def compute_max_hold(raw_bytes, g_tr1=1.0, g_tr2=1.0):
    words       = np.frombuffer(raw_bytes, dtype=np.uint32).copy()
    total_ffts  = len(words) // FFT_SIZE

    if total_ffts == 0:
        return None, None

    ch1, ch2    = unpack_channels(words, g_tr1, g_tr2)
    spec1       = build_spectrogram(ch1, total_ffts)
    spec2       = build_spectrogram(ch2, total_ffts)

    _, M1       = apply_quasi_peak_detector(spec1)
    _, M2       = apply_quasi_peak_detector(spec2)

    max_hold_ch1 = np.max(M1, axis=1).astype(np.float32)
    max_hold_ch2 = np.max(M2, axis=1).astype(np.float32)

    return max_hold_ch1, max_hold_ch2

# Serialize two max-hold vectors into bytes for transmission
# Format: [4 bytes: n_bins] [n_bins x 4 bytes: ch1] [n_bins x 4 bytes: ch2]
def serialize_max_hold(max_hold_ch1, max_hold_ch2):
    n_bins  = len(max_hold_ch1)
    header  = struct.pack('<I', n_bins)
    return header + max_hold_ch1.tobytes() + max_hold_ch2.tobytes()