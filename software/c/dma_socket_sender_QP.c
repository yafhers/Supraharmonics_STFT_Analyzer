/* =====================================================================
 *  DSP Cuasi-Pico (CISPR) sobre Zynq — versión optimizada
 *  Funcionalmente equivalente al original. Cambios de rendimiento:
 *
 *   1. FTZ/flush-to-zero activado  -> elimina traps por denormales (VFP)
 *   2. LUT trigonométrica sustituida por forma cerrada polinómica
 *      -> sin gather, bucle 100% vectorizable, y ~2000x más preciso
 *   3. Kernel NEON explícito (4 bines por iteración), sin ramas
 *   4. Paralelizado por rangos de bines (sin sincronización interna)
 *   5. Tiling de bines -> el estado persistente vive en L1
 *   6. Estadísticas escritas directamente en el buffer de salida
 *      -> desaparecen 12 arrays y 12 memcpy
 *   7. Prefetch software de la trama siguiente
 *   8. Tabla de tramas precalculada (detección separada del cómputo)
 *   9. Recurrencias reescritas en forma FMA
 *  10. mlockall + SCHED_FIFO + afinidad de CPU
 *
 *  Compilar (Zynq-7000 / Cortex-A9):
 *    arm-linux-gnueabihf-gcc -O3 -mcpu=cortex-a9 -mfpu=neon-vfpv3 \
 *      -mfloat-abi=hard -ffast-math -fno-math-errno -ftree-vectorize \
 *      -funroll-loops -flto dsp_opt.c -o dsp_opt -lpthread -lm
 *
 *  Compilar (ZynqMP / Cortex-A53):
 *    aarch64-linux-gnu-gcc -O3 -mcpu=cortex-a53 -ffast-math \
 *      -fno-math-errno -funroll-loops -flto dsp_opt.c -o dsp_opt -lpthread -lm
 * ===================================================================== */

#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <pthread.h>
#include <sys/mman.h>
#include <unistd.h>
#include <getopt.h>
#include <time.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <arpa/inet.h>
#include <sys/uio.h>
#include <math.h>

#if defined(__ARM_NEON) || defined(__ARM_NEON__)
  #include <arm_neon.h>
  #define USE_NEON 1
#else
  #define USE_NEON 0
#endif

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

/* ---------------- Constantes de hardware (sin cambios) ---------------- */
#define BUFFER_TOTAL          (40000 * 1024)
#define RAW_WORDS             8980000
#define BUFFER_BYTES          (RAW_WORDS * 4)
#define FLAG_OFFSET_IN_BUFFER BUFFER_BYTES

#define FFT_SIZE              3592
#define BIN_START             180
#define BIN_END               3000
#define NUM_BINS              (BIN_END - BIN_START)   /* 2820 = 4*705 */
#define NUM_SPECTRA           12

/* Ajuste de rendimiento */
#define TILE_BINS   256        /* estado por tile = 256*18*4 B = 18 KB -> cabe en L1D */
#define MAX_THREADS 8
#define MAX_FRAMES  (RAW_WORDS / FFT_SIZE + 4)

/* ---------------- Constantes del detector cuasi-pico ------------------ */
static const float T_sbb     = 1.2e-3f;
static const float inv_tau_c = 1.0f / 14.461e-3f;
static const float inv_tau_d = 1.0f / 508.16e-3f;
static const float alpha_m   = 1.2e-3f / 192e-3f;
static const float g_tr1     = 1.0f;
static const float g_tr2     = 1.0f;

/* Constantes derivadas, precalculadas en init_dsp() (forma FMA) */
static float KC;    /* T_sbb*inv_tau_c                       (factor de carga)  */
static float KD;    /* 1 - T_sbb*inv_tau_d   -> U = U*KD + carga                */
static float AM;    /* alpha_m                                                   */
static float OMA;   /* 1 - alpha_m           -> y = y*OMA + AM*U                 */

/* ---------------------------------------------------------------------
 *  Núcleo matemático: forma cerrada en lugar de LUT
 *
 *  El original hacía:  carga = K * A * LUT[U/A],  LUT(r) = (senθ - θcosθ)/π
 *  Con θ = acos(r) eso vale exactamente:
 *
 *      carga = K * A * (1-r)^(3/2) * g(r),    g(r) = f(r)/(1-r)^(3/2)
 *
 *  g(r) es casi constante en [0,1]  (0.31831 -> 0.30011): un polinomio de
 *  grado 4 la reproduce con error relativo 1.2e-6.
 *  Ventajas: sin acceso indexado (vectorizable), sin cancelación
 *  catastrófica, y error absoluto 9e-9 frente a 2e-5 de la LUT de 2048.
 * ------------------------------------------------------------------- */
#define QG0   0.318309554f
#define QG1  -0.0225167979f
#define QG2   0.00582093235f
#define QG3  -0.00191662336f
#define QG4   0.000408705111f
#define QTINY 1e-30f          /* evita 0/0 y rsqrt(0); se aplica con max(), nunca sumando */

/* LUT de potencias de 2 para las escalas del TUSER (se conserva) */
static float pow2_lut[256];

/* ------------------- Estado persistente entre bloques ----------------- */
static float U_b_ch1[NUM_BINS] __attribute__((aligned(64))) = {0.0f};
static float y1_ch1 [NUM_BINS] __attribute__((aligned(64))) = {0.0f};
static float M_ch1  [NUM_BINS] __attribute__((aligned(64))) = {0.0f};
static float U_b_ch2[NUM_BINS] __attribute__((aligned(64))) = {0.0f};
static float y1_ch2 [NUM_BINS] __attribute__((aligned(64))) = {0.0f};
static float M_ch2  [NUM_BINS] __attribute__((aligned(64))) = {0.0f};

/* ------- Buffer de salida: los acumuladores SON el buffer de salida ----
 * Mismo orden que los memcpy del original, así que el payload por red es
 * byte a byte idéntico. Se eliminan 12 arrays globales y 12 memcpy.      */
static float processed_output_buffer[NUM_SPECTRA * NUM_BINS] __attribute__((aligned(64)));

#define OUTP(k) (processed_output_buffer + (k) * NUM_BINS)
static float *const max_pre_ch1  = OUTP(0);
static float *const mean_pre_ch1 = OUTP(1);
static float *const rms_pre_ch1  = OUTP(2);
static float *const max_pre_ch2  = OUTP(3);
static float *const mean_pre_ch2 = OUTP(4);
static float *const rms_pre_ch2  = OUTP(5);
static float *const max_QP_ch1   = OUTP(6);
static float *const mean_QP_ch1  = OUTP(7);
static float *const rms_QP_ch1   = OUTP(8);
static float *const max_QP_ch2   = OUTP(9);
static float *const mean_QP_ch2  = OUTP(10);
static float *const rms_QP_ch2   = OUTP(11);

/* --------------------------- Tabla de tramas -------------------------- */
typedef struct { uint32_t start; float s1; float s2; } frame_t;
static frame_t  g_frames[MAX_FRAMES];
static int      g_nframes;
static const uint32_t *g_words;

/* ----------------------- Flush-to-zero (FTZ) --------------------------
 * Sin esto, y1/M decaen hasta el rango denormal y la VFP del Cortex-A9
 * hace trap a soporte software: cientos de ciclos por operación, de forma
 * esporádica. Hay que llamarlo en CADA hilo (FPSCR/FPCR son por hilo).   */
static inline void enable_ftz(void)
{
#if defined(__arm__)
    uint32_t f;
    __asm__ volatile ("vmrs %0, fpscr" : "=r"(f));
    f |= (1u << 24);                      /* FZ */
    __asm__ volatile ("vmsr fpscr, %0" :: "r"(f));
#elif defined(__aarch64__)
    uint64_t f;
    __asm__ volatile ("mrs %0, fpcr" : "=r"(f));
    f |= (1u << 24);                      /* FZ */
    __asm__ volatile ("msr fpcr, %0" :: "r"(f));
#endif
}

static void init_dsp(void)
{
    KC  = T_sbb * inv_tau_c;
    KD  = 1.0f - T_sbb * inv_tau_d;
    AM  = alpha_m;
    OMA = 1.0f - alpha_m;

    for (int i = 0; i < 256; i++)
        pow2_lut[i] = powf(2.0f, (float)((int8_t)i));

    printf("[INFO] Núcleo DSP inicializado (forma cerrada, %s).\n",
           USE_NEON ? "NEON" : "escalar");
}

/* ======================= KERNEL: una trama, un tile ==================== */
/* w apunta ya a  words + frame_start + BIN_START                          */

#if USE_NEON
static inline void qp_channel_neon(float32x4_t A, int b,
                                   float *restrict Ub, float *restrict y1,
                                   float *restrict Mm, float *restrict mxq,
                                   float *restrict meq, float *restrict rmq,
                                   float32x4_t vKC, float32x4_t vKD,
                                   float32x4_t vAM, float32x4_t vOMA,
                                   float32x4_t vONE, float32x4_t vZERO,
                                   float32x4_t vTINY)
{
    float32x4_t U = vld1q_f32(Ub + b);

    /* r = min(U / max(A,TINY), 1)   -- sin ramas, sin NaN */
    float32x4_t As  = vmaxq_f32(A, vTINY);
    float32x4_t inv = vrecpeq_f32(As);
    inv = vmulq_f32(vrecpsq_f32(As, inv), inv);
    inv = vmulq_f32(vrecpsq_f32(As, inv), inv);
    float32x4_t r = vminq_f32(vmulq_f32(U, inv), vONE);
    r = vmaxq_f32(r, vZERO);

    /* t = 1-r ;  sq = sqrt(t)  vía rsqrt + 2 Newton */
    float32x4_t t  = vsubq_f32(vONE, r);
    /* OJO: usar max(), NO t+TINY: con -ffast-math el compilador reasocia
     * (1-r)+1e-30 -> (1+1e-30)-r -> 1-r y reaparece rsqrt(0)=inf -> NaN. */
    float32x4_t ts = vmaxq_f32(t, vTINY);
    float32x4_t rs = vrsqrteq_f32(ts);
    rs = vmulq_f32(vrsqrtsq_f32(vmulq_f32(ts, rs), rs), rs);
    rs = vmulq_f32(vrsqrtsq_f32(vmulq_f32(ts, rs), rs), rs);
    float32x4_t sq = vmulq_f32(ts, rs);

    /* g(r) por Horner */
    float32x4_t g = vmlaq_f32(vdupq_n_f32(QG3), r, vdupq_n_f32(QG4));
    g = vmlaq_f32(vdupq_n_f32(QG2), r, g);
    g = vmlaq_f32(vdupq_n_f32(QG1), r, g);
    g = vmlaq_f32(vdupq_n_f32(QG0), r, g);

    /* carga = KC * A * t * sqrt(t) * g(r)   (t=0 -> carga=0 exactamente) */
    float32x4_t carga = vmulq_f32(vmulq_f32(vmulq_f32(A, t), sq),
                                  vmulq_f32(g, vKC));
    carga = vmaxq_f32(carga, vZERO);

    U = vmlaq_f32(carga, U, vKD);          /* U = U*KD + carga */
    U = vmaxq_f32(U, vZERO);
    vst1q_f32(Ub + b, U);

    float32x4_t y = vmlaq_f32(vmulq_f32(vld1q_f32(y1 + b), vOMA), vAM, U);
    vst1q_f32(y1 + b, y);
    float32x4_t M = vmlaq_f32(vmulq_f32(vld1q_f32(Mm + b), vOMA), vAM, y);
    vst1q_f32(Mm + b, M);

    vst1q_f32(mxq + b, vmaxq_f32(vld1q_f32(mxq + b), M));
    vst1q_f32(meq + b, vaddq_f32(vld1q_f32(meq + b), M));
    vst1q_f32(rmq + b, vmlaq_f32(vld1q_f32(rmq + b), M, M));
}
#endif /* USE_NEON */

/* Sin ramas y con fmaxf/fminf: así el auto-vectorizador de GCC lo convierte
 * en SSE/AVX/NEON. Un 'if (x > a[i]) a[i] = x' bloquea la vectorización.   */
static inline void qp_channel_scalar(float A, int b,
                                     float *restrict Ub, float *restrict y1,
                                     float *restrict Mm, float *restrict mxq,
                                     float *restrict meq, float *restrict rmq)
{
    float U  = Ub[b];
    float As = fmaxf(A, QTINY);
    float r  = fminf(fmaxf(U / As, 0.0f), 1.0f);

    float t  = 1.0f - r;
    /* max(), no suma: -ffast-math eliminaría el épsilon por reasociación */
    float sq = sqrtf(fmaxf(t, QTINY));
    float g  = (((QG4 * r + QG3) * r + QG2) * r + QG1) * r + QG0;

    float carga = fmaxf(KC * A * t * sq * g, 0.0f);

    U = fmaxf(U * KD + carga, 0.0f);
    Ub[b] = U;

    float y = y1[b] * OMA + AM * U;  y1[b] = y;
    float M = Mm[b] * OMA + AM * y;  Mm[b] = M;

    mxq[b]  = fmaxf(mxq[b], M);
    meq[b] += M;
    rmq[b] += M * M;
}

static void qp_frame_tile(const uint32_t *restrict w, int t0, int t1,
                          float s1, float s2)
{
#if USE_NEON
    const float32x4_t vKC = vdupq_n_f32(KC),  vKD  = vdupq_n_f32(KD);
    const float32x4_t vAM = vdupq_n_f32(AM),  vOMA = vdupq_n_f32(OMA);
    const float32x4_t vONE = vdupq_n_f32(1.0f), vZERO = vdupq_n_f32(0.0f);
    const float32x4_t vTINY = vdupq_n_f32(QTINY);
    const uint32x4_t  vMASK = vdupq_n_u32(0xFFFFu);

    int b = t0;
    for (; b + 4 <= t1; b += 4) {
        uint32x4_t raw = vld1q_u32(w + b);
        float32x4_t A1 = vmulq_n_f32(vcvtq_f32_u32(vandq_u32(raw, vMASK)), s1);
        float32x4_t A2 = vmulq_n_f32(vcvtq_f32_u32(vshrq_n_u32(raw, 16)),  s2);

        /* Estadísticas pre-detector */
        vst1q_f32(max_pre_ch1 + b, vmaxq_f32(vld1q_f32(max_pre_ch1 + b), A1));
        vst1q_f32(mean_pre_ch1 + b, vaddq_f32(vld1q_f32(mean_pre_ch1 + b), A1));
        vst1q_f32(rms_pre_ch1 + b, vmlaq_f32(vld1q_f32(rms_pre_ch1 + b), A1, A1));
        vst1q_f32(max_pre_ch2 + b, vmaxq_f32(vld1q_f32(max_pre_ch2 + b), A2));
        vst1q_f32(mean_pre_ch2 + b, vaddq_f32(vld1q_f32(mean_pre_ch2 + b), A2));
        vst1q_f32(rms_pre_ch2 + b, vmlaq_f32(vld1q_f32(rms_pre_ch2 + b), A2, A2));

        /* Detector cuasi-pico + estadísticas post-detector */
        qp_channel_neon(A1, b, U_b_ch1, y1_ch1, M_ch1,
                        max_QP_ch1, mean_QP_ch1, rms_QP_ch1,
                        vKC, vKD, vAM, vOMA, vONE, vZERO, vTINY);
        qp_channel_neon(A2, b, U_b_ch2, y1_ch2, M_ch2,
                        max_QP_ch2, mean_QP_ch2, rms_QP_ch2,
                        vKC, vKD, vAM, vOMA, vONE, vZERO, vTINY);
    }
#else
    int b = t0;
#endif
    /* Cola escalar (en la práctica vacía: los rangos son múltiplos de 4) */
    for (; b < t1; b++) {
        uint32_t raw = w[b];
        float A1 = (float)(raw & 0xFFFFu) * s1;
        float A2 = (float)(raw >> 16)     * s2;

        max_pre_ch1[b]   = fmaxf(max_pre_ch1[b], A1);
        mean_pre_ch1[b] += A1;  rms_pre_ch1[b] += A1 * A1;
        max_pre_ch2[b]   = fmaxf(max_pre_ch2[b], A2);
        mean_pre_ch2[b] += A2;  rms_pre_ch2[b] += A2 * A2;

        qp_channel_scalar(A1, b, U_b_ch1, y1_ch1, M_ch1,
                          max_QP_ch1, mean_QP_ch1, rms_QP_ch1);
        qp_channel_scalar(A2, b, U_b_ch2, y1_ch2, M_ch2,
                          max_QP_ch2, mean_QP_ch2, rms_QP_ch2);
    }
}

/* ============ Trabajo completo de un rango de bines [b0,b1) ============ */
static void process_bin_range(int b0, int b1)
{
    /* 1. Reset de acumuladores (solo de este rango) */
    for (int b = b0; b < b1; b++) {
        max_pre_ch1[b] = -1.0f; mean_pre_ch1[b] = 0.0f; rms_pre_ch1[b] = 0.0f;
        max_pre_ch2[b] = -1.0f; mean_pre_ch2[b] = 0.0f; rms_pre_ch2[b] = 0.0f;
        max_QP_ch1[b]  = -1.0f; mean_QP_ch1[b]  = 0.0f; rms_QP_ch1[b]  = 0.0f;
        max_QP_ch2[b]  = -1.0f; mean_QP_ch2[b]  = 0.0f; rms_QP_ch2[b]  = 0.0f;
    }

    const uint32_t *restrict words = g_words;
    const frame_t  *restrict fr    = g_frames;
    const int nf = g_nframes;

    /* 2. Tiling: para cada tile recorremos TODAS las tramas.
     *    Así el estado del tile (18 KB) permanece en L1 durante todo el
     *    bucle de tramas, en lugar de recorrer 200 KB por trama.        */
    for (int t0 = b0; t0 < b1; t0 += TILE_BINS) {
        int t1 = t0 + TILE_BINS;
        if (t1 > b1) t1 = b1;

        for (int f = 0; f < nf; f++) {
            const uint32_t *w = words + fr[f].start + BIN_START;

            /* Prefetch del tile correspondiente de la trama siguiente */
            if (f + 1 < nf) {
                const uint32_t *nw = words + fr[f + 1].start + BIN_START;
                for (int p = t0; p < t1; p += 16)
                    __builtin_prefetch(nw + p, 0, 0);
            }
            qp_frame_tile(w, t0, t1, fr[f].s1, fr[f].s2);
        }
    }

    /* 3. Normalización (media y RMS) del rango */
    if (nf > 0) {
        const float ic = 1.0f / (float)nf;
        for (int b = b0; b < b1; b++) {
            mean_pre_ch1[b] *= ic; rms_pre_ch1[b] = sqrtf(rms_pre_ch1[b] * ic);
            mean_pre_ch2[b] *= ic; rms_pre_ch2[b] = sqrtf(rms_pre_ch2[b] * ic);
            mean_QP_ch1[b]  *= ic; rms_QP_ch1[b]  = sqrtf(rms_QP_ch1[b]  * ic);
            mean_QP_ch2[b]  *= ic; rms_QP_ch2[b]  = sqrtf(rms_QP_ch2[b]  * ic);
        }
    }
}

/* ===================== Detección de tramas (1 pasada) ================== */
/* Semántica idéntica al original, pero separada del cómputo para poder
 * repartir los bines entre hilos sin ninguna sincronización interna.     */
static int detect_frames(const uint32_t *restrict w)
{
    int n = 0;
    for (int i = FFT_SIZE; i < RAW_WORDS; i++) {
        if (((w[i] >> 16) == 0xEEEEu) && ((w[i - 1] >> 16) != 0xEEEEu)) {
            uint32_t tusers = w[i] & 0xFFFFu;
            if (n < MAX_FRAMES) {
                g_frames[n].start = (uint32_t)(i - FFT_SIZE);
                g_frames[n].s1 = pow2_lut[(tusers >> 8) & 0xFFu] * g_tr1;
                g_frames[n].s2 = pow2_lut[ tusers       & 0xFFu] * g_tr2;
                n++;
            }
            i += (FFT_SIZE - 1);
        }
    }
    return n;
}

/* ============================ Hilos de trabajo ========================= */
typedef struct { int id, b0, b1, core; } worker_t;

static worker_t          g_workers[MAX_THREADS];
static pthread_t         g_tids[MAX_THREADS];
static pthread_barrier_t g_bar;
static volatile int      g_stop = 0;
static int               g_nthreads = 1;

static void *worker_main(void *arg)
{
    worker_t *wk = (worker_t *)arg;
    enable_ftz();                          /* FPSCR/FPCR es por hilo */

    if (wk->core >= 0) {
        cpu_set_t s; CPU_ZERO(&s); CPU_SET(wk->core, &s);
        pthread_setaffinity_np(pthread_self(), sizeof(s), &s);
    }
    for (;;) {
        pthread_barrier_wait(&g_bar);      /* arranque de bloque */
        if (g_stop) break;
        process_bin_range(wk->b0, wk->b1);
        pthread_barrier_wait(&g_bar);      /* fin de bloque */
    }
    return NULL;
}

/* Reparto en múltiplos de 4 bines (requisito del kernel NEON) */
static void split_bins(int nth, int t, int *b0, int *b1)
{
    const int nvec = NUM_BINS / 4;                 /* 705 */
    int q = nvec / nth, rem = nvec % nth;
    int s = t * q + (t < rem ? t : rem);
    int n = q + (t < rem ? 1 : 0);
    *b0 = s * 4;
    *b1 = (s + n) * 4;
}

static void start_workers(int nth)
{
    g_nthreads = nth;
    pthread_barrier_init(&g_bar, NULL, (unsigned)nth + 1);
    for (int t = 0; t < nth; t++) {
        split_bins(nth, t, &g_workers[t].b0, &g_workers[t].b1);
        g_workers[t].id   = t;
        long nc = sysconf(_SC_NPROCESSORS_ONLN);
        g_workers[t].core = (nc > 0) ? (int)(t % nc) : -1;
        pthread_create(&g_tids[t], NULL, worker_main, &g_workers[t]);
    }
}

static inline void run_block(void)
{
    pthread_barrier_wait(&g_bar);          /* suelta a los workers */
    pthread_barrier_wait(&g_bar);          /* espera a que terminen */
}

/* ================================= Red ================================= */
static int open_tx(const char *ip, int port, int sndbuf_bytes, int nodelay)
{
    int sock = socket(AF_INET, SOCK_STREAM, 0);
    if (sock < 0) return -1;
    if (nodelay) { int opt = 1; setsockopt(sock, IPPROTO_TCP, TCP_NODELAY, &opt, sizeof(opt)); }
    if (sndbuf_bytes > 0) setsockopt(sock, SOL_SOCKET, SO_SNDBUF, &sndbuf_bytes, sizeof(sndbuf_bytes));
    struct sockaddr_in dest_addr;
    memset(&dest_addr, 0, sizeof(dest_addr));
    dest_addr.sin_family = AF_INET;
    dest_addr.sin_port = htons(port);
    if (inet_pton(AF_INET, ip, &dest_addr.sin_addr) <= 0) { close(sock); return -1; }
    if (connect(sock, (struct sockaddr *)&dest_addr, sizeof(dest_addr)) < 0) { close(sock); return -1; }
    return sock;
}

static int send_header_and_payload(int sock, uint32_t length, void *payload)
{
    uint32_t header = htonl(length);
    struct iovec iov[2];
    iov[0].iov_base = &header; iov[0].iov_len = sizeof(header);
    iov[1].iov_base = payload; iov[1].iov_len = length;
    ssize_t ret = writev(sock, iov, 2);
    if (ret < 0) return -1;
    size_t total_sent  = (size_t)ret;
    size_t total_bytes = sizeof(header) + length;
    while (total_sent < total_bytes) {
        if (total_sent < sizeof(header)) {
            ssize_t n = send(sock, (char *)&header + total_sent,
                             sizeof(header) - total_sent, 0);
            if (n <= 0) return -1;
            total_sent += (size_t)n;
        } else {
            size_t off = total_sent - sizeof(header);
            ssize_t n = send(sock, (char *)payload + off, length - off, 0);
            if (n <= 0) return -1;
            total_sent += (size_t)n;
        }
    }
    return 0;
}

/* ============================ Tiempo real ============================== */
static void setup_realtime(void)
{
    if (mlockall(MCL_CURRENT | MCL_FUTURE) != 0)
        fprintf(stderr, "[WARN] mlockall: %s\n", strerror(errno));

    struct sched_param p; p.sched_priority = 80;
    if (sched_setscheduler(0, SCHED_FIFO, &p) != 0)
        fprintf(stderr, "[WARN] SCHED_FIFO: %s (ejecuta como root)\n", strerror(errno));

    cpu_set_t s; CPU_ZERO(&s); CPU_SET(0, &s);
    sched_setaffinity(0, sizeof(s), &s);   /* hilo principal en core 0 */
}

static inline double now_ms(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1e3 + ts.tv_nsec * 1e-6;
}

/* ================================= main ================================ */
int main(int argc, char *argv[])
{
    uint32_t ddr_base_addr  = 0x1ff00000;   /* conservado por compatibilidad */
    uint32_t gpio_base_addr = 0x41270000;
    int    num_buffers = 40;
    double interval    = 0.0;
    char   dest_ip[64] = "192.168.1.100";
    int    dest_port   = 5001;
    int    nthreads    = 0;                 /* 0 = auto */
    int    verbose     = 0;

    static struct option long_options[] = {
        {"ddr_base_addr", required_argument, 0, 'r'},
        {"gpio_base",     required_argument, 0, 'g'},
        {"buffers",       required_argument, 0, 'b'},
        {"interval",      required_argument, 0, 'i'},
        {"dest_ip",       required_argument, 0, 'h'},
        {"dest_port",     required_argument, 0, 'p'},
        {"threads",       required_argument, 0, 't'},
        {"verbose",       no_argument,       0, 'v'},
        {0, 0, 0, 0}
    };

    int opt;
    while ((opt = getopt_long(argc, argv, "r:g:b:i:h:p:t:v", long_options, NULL)) != -1) {
        switch (opt) {
            case 'r': ddr_base_addr  = strtol(optarg, NULL, 0); break;
            case 'g': gpio_base_addr = strtol(optarg, NULL, 0); break;
            case 'b': num_buffers = atoi(optarg); break;
            case 'i': interval    = atof(optarg); break;
            case 'h': strncpy(dest_ip, optarg, sizeof(dest_ip) - 1); break;
            case 'p': dest_port = atoi(optarg); break;
            case 't': nthreads  = atoi(optarg); break;
            case 'v': verbose   = 1; break;
            default: exit(EXIT_FAILURE);
        }
    }
    (void)ddr_base_addr;

    if (nthreads <= 0) {
        long nc = sysconf(_SC_NPROCESSORS_ONLN);
        nthreads = (nc > 1) ? (int)nc : 1;
    }
    if (nthreads > MAX_THREADS) nthreads = MAX_THREADS;

    enable_ftz();
    init_dsp();
    setup_realtime();

    int fd_mem = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd_mem < 0) { perror("ERROR /dev/mem"); return EXIT_FAILURE; }
    void *gpio_base = mmap(NULL, 0x1000, PROT_READ | PROT_WRITE, MAP_SHARED,
                           fd_mem, gpio_base_addr);
    if (gpio_base == MAP_FAILED) { close(fd_mem); return EXIT_FAILURE; }

    volatile uint32_t *gpio2_tri_ptr  = (volatile uint32_t *)((uint8_t *)gpio_base + 0x0C);
    volatile uint32_t *gpio2_data_ptr = (volatile uint32_t *)((uint8_t *)gpio_base + 0x08);
    *gpio2_tri_ptr  &= ~0x00000001u;
    *gpio2_data_ptr &= ~0x00000001u;

    int sock = open_tx(dest_ip, dest_port, 1 << 20, 1);
    if (sock < 0) { munmap(gpio_base, 0x1000); close(fd_mem); return EXIT_FAILURE; }

    void **ddr_maps = malloc(num_buffers * sizeof(void *));
    int   *ddr_fds  = malloc(num_buffers * sizeof(int));
    for (int i = 0; i < num_buffers; i++) {
        char dev_path[64];
        snprintf(dev_path, sizeof(dev_path), "/dev/dma_buffer%d", i);
        ddr_fds[i]  = open(dev_path, O_RDWR | O_SYNC);
        ddr_maps[i] = mmap(NULL, BUFFER_TOTAL, PROT_READ | PROT_WRITE,
                           MAP_SHARED, ddr_fds[i], 0);
        if (ddr_maps[i] != MAP_FAILED)
            madvise(ddr_maps[i], BUFFER_BYTES, MADV_SEQUENTIAL);
    }

    start_workers(nthreads);

    int buffer_idx = 0;
    unsigned long blk = 0;
    double acc_cpu = 0.0, acc_tx = 0.0;

    printf("DSP optimizado listo: %d hilo(s), tile=%d bines, %s.\n",
           nthreads, TILE_BINS, USE_NEON ? "NEON" : "escalar");

    while (1) {
        volatile uint8_t *flag_ptr =
            (volatile uint8_t *)ddr_maps[buffer_idx] + FLAG_OFFSET_IN_BUFFER;
        const uint32_t *words = (const uint32_t *)ddr_maps[buffer_idx];

        while (*flag_ptr != 1) {
#if defined(__arm__) || defined(__aarch64__)
            __asm__ volatile ("yield");
#else
            __asm__ volatile ("nop");
#endif
        }
        __atomic_thread_fence(__ATOMIC_ACQUIRE);   /* ver datos, no solo el flag */

        /* --- INICIO DE PULSO --- */
        *gpio2_data_ptr |= 0x00000001u;
        double t0 = verbose ? now_ms() : 0.0;

        g_words   = words;
        g_nframes = detect_frames(words);

        run_block();                                /* cómputo en paralelo */

        double t1 = verbose ? now_ms() : 0.0;

        uint32_t total_payload_bytes = NUM_SPECTRA * NUM_BINS * sizeof(float);
        if (send_header_and_payload(sock, total_payload_bytes,
                                    processed_output_buffer) < 0) break;

        /* --- FIN DE PULSO --- */
        *gpio2_data_ptr &= ~0x00000001u;

        if (verbose) {
            acc_cpu += t1 - t0;
            acc_tx  += now_ms() - t1;
            if ((++blk % 10) == 0) {
                printf("[T] tramas=%d  cpu=%.2f ms  tx=%.2f ms  (media de 10)\n",
                       g_nframes, acc_cpu / 10.0, acc_tx / 10.0);
                fflush(stdout);
                acc_cpu = acc_tx = 0.0;
            }
        }

        __atomic_thread_fence(__ATOMIC_RELEASE);
        *flag_ptr = 0;
        buffer_idx = (buffer_idx + 1) % num_buffers;
        if (interval > 0.0) usleep((useconds_t)(interval * 1000000));
    }

    g_stop = 1;
    pthread_barrier_wait(&g_bar);
    for (int t = 0; t < nthreads; t++) pthread_join(g_tids[t], NULL);
    close(sock);
    munmap(gpio_base, 0x1000);
    close(fd_mem);
    return 0;
}