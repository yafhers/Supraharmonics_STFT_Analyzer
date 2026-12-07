// stft_processor.h
// Migrated from stft_processor.py
// Pure C implementation of the CISPR 16-1-1 quasi-peak detector.
// No external libraries required — only <math.h>.

#ifndef STFT_PROCESSOR_H
#define STFT_PROCESSOR_H

#include <stdint.h>
#include <stddef.h>
#include <math.h>

// ----------------  Signal parameters ----------------
#define FFT_SIZE     3592           // Frequency bins per FFT frame
#define STEP_MS      1.2e-3f        // Time step between FFT frames (s)

// ----------------  Quasi-peak detector constants ----------------
#define TAU_C        14.461e-3f     // Charge time constant (s)
#define TAU_D        508.16e-3f     // Discharge time constant (s)
#define TAU_M        192e-3f        // Mechanical indicator time constant (s)
#define QP_GAIN      1.3717f        // Quasi-peak detector gain

// -----------------------------------------------
// unpack_channels: split 32-bit words into two
// 16-bit float channels.
// Equivalent to Python's unpack_channels().
// ch1 and ch2 must be pre-allocated (n_words floats each).
// -----------------------------------------------
static inline void unpack_channels(const uint32_t *words, size_t n_words,
                                   float g_tr1, float g_tr2,
                                   float *ch1, float *ch2)
{
    for (size_t i = 0; i < n_words; i++) {
        ch1[i] = (float)(words[i] & 0xFFFFu)        * g_tr1;
        ch2[i] = (float)((words[i] >> 16) & 0xFFFFu) * g_tr2;
    }
}

// -----------------------------------------------
// apply_quasi_peak_detector: CISPR 16-1-1 RCD
// circuit + mechanical indicator.
// Equivalent to Python's apply_quasi_peak_detector().
//
// spectrogram: [FFT_SIZE x total_ffts] column-major
//   (freq bin varies fastest, same layout as NumPy
//    after .reshape().T)
// M_out: output max-hold array [FFT_SIZE x total_ffts]
//   — caller must pre-allocate.
// Scratch buffers U_b, y1, M must be [FFT_SIZE x total_ffts].
// -----------------------------------------------
static inline void apply_quasi_peak_detector(
    const float *spectrogram,
    int n_bins,
    int n_frames,
    float *U_b,
    float *y1,
    float *M_out)
{
    const float alpha_m = STEP_MS / TAU_M;

    // Zero initial conditions (k=0)
    for (int b = 0; b < n_bins; b++) {
        U_b[b] = 0.0f;
        y1[b]  = 0.0f;
        M_out[b] = 0.0f;
    }

    // Column-major indexing: index(bin, frame) = frame * n_bins + bin
    for (int k = 1; k < n_frames; k++) {
        for (int b = 0; b < n_bins; b++) {
            float A_k    = spectrogram[k * n_bins + b];
            float U_prev = U_b[(k-1) * n_bins + b];

            float theta = 0.0f;
            if (A_k > U_prev && A_k > 0.0f) {
                float ratio = U_prev / A_k;
                // clamp to [-1, 1] before acos — equivalent to np.clip
                if (ratio >  1.0f) ratio =  1.0f;
                if (ratio < -1.0f) ratio = -1.0f;
                theta = acosf(ratio);
            }

            // RCD circuit
            float trig_term = (sinf(theta) - theta * cosf(theta)) / (float)M_PI;
            float charge     = (STEP_MS / TAU_C) * A_k * trig_term;
            float discharge  = (STEP_MS / TAU_D) * U_prev;
            U_b[k * n_bins + b] = U_prev + charge - discharge;

            // Mechanical indicator
            float U_gain             = U_b[k * n_bins + b] * QP_GAIN;
            y1[k * n_bins + b]       = y1[(k-1) * n_bins + b]
                                       + alpha_m * (U_gain - y1[(k-1) * n_bins + b]);
            M_out[k * n_bins + b]    = M_out[(k-1) * n_bins + b]
                                       + alpha_m * (y1[k * n_bins + b]
                                                    - M_out[(k-1) * n_bins + b]);
        }
    }
}

// -----------------------------------------------
// compute_max_hold: top-level function.
// Equivalent to Python's compute_max_hold().
//
// raw_bytes: pointer to the raw DDR buffer
// n_bytes:   size in bytes
// g_tr1/2:   transducer gains
// max_hold_ch1/2: output arrays [FFT_SIZE] — caller allocates
//
// Returns total_ffts processed, or 0 if insufficient data.
// -----------------------------------------------
static inline int compute_max_hold(
    const uint8_t *raw_bytes,
    size_t n_bytes,
    float g_tr1,
    float g_tr2,
    float *max_hold_ch1,
    float *max_hold_ch2)
{
    size_t n_words   = n_bytes / 4;
    int total_ffts   = (int)(n_words / FFT_SIZE);

    if (total_ffts == 0)
        return 0;

    const uint32_t *words = (const uint32_t *)raw_bytes;
    size_t used_words     = (size_t)total_ffts * FFT_SIZE;

    // Allocate channel arrays
    float *ch1 = (float *)malloc(used_words * sizeof(float));
    float *ch2 = (float *)malloc(used_words * sizeof(float));

    // Spectrogram: [FFT_SIZE x total_ffts] column-major
    // Python: reshape(total_ffts, FFT_SIZE).T → freq varies on axis-0
    // Here we build column-major so index(bin, frame) = frame*FFT_SIZE + bin
    float *spec1 = (float *)malloc((size_t)FFT_SIZE * total_ffts * sizeof(float));
    float *spec2 = (float *)malloc((size_t)FFT_SIZE * total_ffts * sizeof(float));

    // Scratch for QP detector
    float *U_b = (float *)calloc((size_t)FFT_SIZE * total_ffts, sizeof(float));
    float *y1  = (float *)calloc((size_t)FFT_SIZE * total_ffts, sizeof(float));
    float *M1  = (float *)calloc((size_t)FFT_SIZE * total_ffts, sizeof(float));
    float *M2  = (float *)calloc((size_t)FFT_SIZE * total_ffts, sizeof(float));

    if (!ch1 || !ch2 || !spec1 || !spec2 || !U_b || !y1 || !M1 || !M2) {
        fprintf(stderr, "compute_max_hold: malloc failed\n");
        free(ch1); free(ch2); free(spec1); free(spec2);
        free(U_b); free(y1); free(M1); free(M2);
        return 0;
    }

    // Unpack 32-bit words into float channels
    unpack_channels(words, used_words, g_tr1, g_tr2, ch1, ch2);

    // Build column-major spectrogram: [FFT_SIZE x total_ffts]
    // Python: reshape(total_ffts, FFT_SIZE).T
    // Row k, col b in Python → frame k, bin b here → index = k*FFT_SIZE + b
    for (int k = 0; k < total_ffts; k++) {
        for (int b = 0; b < FFT_SIZE; b++) {
            spec1[k * FFT_SIZE + b] = ch1[k * FFT_SIZE + b];
            spec2[k * FFT_SIZE + b] = ch2[k * FFT_SIZE + b];
        }
    }

    // Quasi-peak detector
    apply_quasi_peak_detector(spec1, FFT_SIZE, total_ffts, U_b, y1, M1);

    // Reuse scratch buffers for ch2
    memset(U_b, 0, (size_t)FFT_SIZE * total_ffts * sizeof(float));
    memset(y1,  0, (size_t)FFT_SIZE * total_ffts * sizeof(float));
    apply_quasi_peak_detector(spec2, FFT_SIZE, total_ffts, U_b, y1, M2);

    // Max-hold across time frames for each frequency bin
    // Python: np.max(M, axis=1) — axis=1 is the time axis
    for (int b = 0; b < FFT_SIZE; b++) {
        float mx1 = M1[b]; // k=0
        float mx2 = M2[b];
        for (int k = 1; k < total_ffts; k++) {
            float v1 = M1[k * FFT_SIZE + b];
            float v2 = M2[k * FFT_SIZE + b];
            if (v1 > mx1) mx1 = v1;
            if (v2 > mx2) mx2 = v2;
        }
        max_hold_ch1[b] = mx1;
        max_hold_ch2[b] = mx2;
    }

    free(ch1); free(ch2); free(spec1); free(spec2);
    free(U_b); free(y1); free(M1); free(M2);
    return total_ffts;
}

// -----------------------------------------------
// serialize_max_hold: pack two max-hold vectors
// into a byte buffer for TCP transmission.
// Format: [4 bytes LE: n_bins][n_bins*4: ch1][n_bins*4: ch2]
// Equivalent to Python's serialize_max_hold().
//
// out_buf must be pre-allocated: 4 + FFT_SIZE*4*2 bytes.
// Returns total bytes written.
// -----------------------------------------------
static inline size_t serialize_max_hold(
    const float *max_hold_ch1,
    const float *max_hold_ch2,
    int n_bins,
    uint8_t *out_buf)
{
    // 4-byte little-endian header with n_bins
    uint32_t n = (uint32_t)n_bins;
    memcpy(out_buf, &n, 4);
    memcpy(out_buf + 4,                  max_hold_ch1, (size_t)n_bins * 4);
    memcpy(out_buf + 4 + n_bins * 4,     max_hold_ch2, (size_t)n_bins * 4);
    return (size_t)(4 + n_bins * 4 * 2);
}

#endif // STFT_PROCESSOR_H
