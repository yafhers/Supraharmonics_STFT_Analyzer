#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <fcntl.h>
#include <sys/mman.h>
#include <unistd.h>
#include <getopt.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <arpa/inet.h>
#include <sys/uio.h>
#include <math.h>

// Constantes de tamaño de hardware
#define BUFFER_TOTAL          (40000 * 1024)  // 40MB reservables por buffer
#define RAW_WORDS             8980000         // Palabras de 32 bits del FPGA
#define BUFFER_BYTES          (RAW_WORDS * 4) // Datos útiles (~35.9MB)
#define FLAG_OFFSET_IN_BUFFER BUFFER_BYTES

#define FFT_SIZE              3592
#define BIN_START             180
#define BIN_END               3000
#define NUM_BINS              (BIN_END - BIN_START) // 2820 bines útiles
#define NUM_SPECTRA           12                    // 6 espectros por canal

// Constantes del Indicador Mecánico (Filtro de Seguidor de Aguja)
const float alpha_m   = 1.2e-3f / 192e-3f;

// Ganancias fijas
const float g_tr1     = 1.0f;
const float g_tr2     = 1.0f;

// TABLA DE BÚSQUEDA (LUT) SOLO PARA ESCALAS DE EXPONENTES
float pow2_lut[256];             

void init_dsp_luts() {
    for (int i = 0; i < 256; i++) {
        pow2_lut[i] = powf(2.0f, (float)((int8_t)i));
    }
    printf("[INFO] Tabla LUT de escalas inicializada correctamente.\n");
}

// ==========================================
//   PERSISTENCIA GLOBAL (ESTADOS DEL DSP)
// ==========================================
// 1. Estados del filtro del indicador mecánico
float y1_ch1[NUM_BINS]  = {0.0f};
float M_ch1[NUM_BINS]   = {0.0f};
float y1_ch2[NUM_BINS]  = {0.0f};
float M_ch2[NUM_BINS]   = {0.0f};

// 2. Acumuladores cruzados de ventana RMS (Crucial para evitar retrasos de estabilización)
float window_sum_sq_ch1[NUM_BINS] = {0.0f};
float window_sum_sq_ch2[NUM_BINS] = {0.0f};
int window_frame_count            = 0; // Guarda en qué muestra va de la ventana actual

// Acumuladores estadísticos para el bloque de 3 segundos actual
float max_pre_ch1[NUM_BINS],  mean_pre_ch1[NUM_BINS],  rms_pre_ch1[NUM_BINS];
float max_pre_ch2[NUM_BINS],  mean_pre_ch2[NUM_BINS],  rms_pre_ch2[NUM_BINS];
float max_QP_ch1[NUM_BINS],   mean_QP_ch1[NUM_BINS],   rms_QP_ch1[NUM_BINS];
float max_QP_ch2[NUM_BINS],   mean_QP_ch2[NUM_BINS],   rms_QP_ch2[NUM_BINS];

float processed_output_buffer[NUM_SPECTRA * NUM_BINS];

int open_tx(const char *ip, int port, int sndbuf_bytes, int nodelay) {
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

int send_header_and_payload(int sock, uint32_t length, void *payload) {
    uint32_t header = htonl(length); 
    struct iovec iov[2];
    iov[0].iov_base = &header; iov[0].iov_len = sizeof(header);
    iov[1].iov_base = payload; iov[1].iov_len = length;
    ssize_t ret = writev(sock, iov, 2);
    if (ret < 0) return -1;
    size_t total_sent = ret;
    size_t total_bytes = sizeof(header) + length;
    while (total_sent < total_bytes) {
        if (total_sent < sizeof(header)) {
            size_t rem_header = sizeof(header) - total_sent;
            ssize_t n = send(sock, (char *)&header + total_sent, rem_header, 0);
            if (n <= 0) return -1;
            total_sent += n;
        } else {
            size_t payload_offset = total_sent - sizeof(header);
            size_t rem_payload = length - payload_offset;
            ssize_t n = send(sock, (char *)payload + payload_offset, rem_payload, 0);
            if (n <= 0) return -1;
            total_sent += n;
        }
    }
    return 0;
}

int main(int argc, char *argv[]) {
    uint32_t ddr_base_addr = 0x1ff00000;
    uint32_t gpio_base_addr = 0x41270000; 
    int num_buffers = 40;
    double interval = 0.0;
    char dest_ip[64] = "192.168.1.100"; 
    int dest_port = 5002;             
    int window_size = 10; // Valor por defecto solicitado (Puede ser 25, 2500, etc.)

    static struct option long_options[] = {
        {"ddr_base_addr", required_argument, 0, 'r'},
        {"gpio_base",     required_argument, 0, 'g'}, 
        {"buffers",        required_argument, 0, 'b'},
        {"interval",       required_argument, 0, 'i'},
        {"dest_ip",        required_argument, 0, 'h'},   
        {"dest_port",      required_argument, 0, 'p'}, 
        {"window_size",    required_argument, 0, 'w'}, 
        {0, 0, 0, 0}
    };

    int opt;
    while ((opt = getopt_long(argc, argv, "r:g:b:i:h:p:w:", long_options, NULL)) != -1) {
        switch (opt) {
            case 'r': ddr_base_addr = strtol(optarg, NULL, 0); break;
            case 'g': gpio_base_addr = strtol(optarg, NULL, 0); break;
            case 'b': num_buffers = atoi(optarg); break;
            case 'i': interval = atof(optarg); break;
            case 'h': strncpy(dest_ip, optarg, sizeof(dest_ip) - 1); break;
            case 'p': dest_port = atoi(optarg); break;
            case 'w': window_size = atoi(optarg); break;
            default: exit(EXIT_FAILURE);
        }
    }

    if (window_size <= 0) {
        fprintf(stderr, "[ERROR] El tamaño de ventana debe ser mayor a 0.\n");
        return EXIT_FAILURE;
    }

    init_dsp_luts();

    int fd_mem = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd_mem < 0) { perror("ERROR /dev/mem"); return EXIT_FAILURE; }
    void *gpio_base = mmap(NULL, 0x1000, PROT_READ | PROT_WRITE, MAP_SHARED, fd_mem, gpio_base_addr);
    if (gpio_base == MAP_FAILED) { close(fd_mem); return EXIT_FAILURE; }

    volatile uint32_t *gpio2_tri_ptr  = (volatile uint32_t *)((uint8_t *)gpio_base + 0x0C);
    volatile uint32_t *gpio2_data_ptr = (volatile uint32_t *)((uint8_t *)gpio_base + 0x08);
    *gpio2_tri_ptr &= ~0x00000001; 
    *gpio2_data_ptr &= ~0x00000001; 

    int sock = open_tx(dest_ip, dest_port, 1 << 20, 1);
    if (sock < 0) { munmap(gpio_base, 0x1000); close(fd_mem); return EXIT_FAILURE; }

    void **ddr_maps = malloc(num_buffers * sizeof(void *));
    int *ddr_fds = malloc(num_buffers * sizeof(int));
    for (int i = 0; i < num_buffers; i++) {
        char dev_path[64]; sprintf(dev_path, "/dev/dma_buffer%d", i);
        ddr_fds[i] = open(dev_path, O_RDWR | O_SYNC);
        ddr_maps[i] = mmap(NULL, BUFFER_TOTAL, PROT_READ | PROT_WRITE, MAP_SHARED, ddr_fds[i], 0);
    }

    int buffer_idx = 0;
    float inv_w = 1.0f / (float)window_size;
    printf("DSP Indicador Mecánico con Ventana RMS Deslizante (%d) activo...\n", window_size);

    while (1) {
        volatile uint8_t *flag_ptr = (volatile uint8_t *)ddr_maps[buffer_idx] + FLAG_OFFSET_IN_BUFFER;
        uint32_t *words = (uint32_t *)ddr_maps[buffer_idx];

        while (*flag_ptr != 1) { asm volatile("nop"); }

        // 🚀 --- INICIO DE PULSO EN EL OSCILOSCOPIO ---
        *gpio2_data_ptr |= 0x00000001; 

        for (int b = 0; b < NUM_BINS; b++) {
            max_pre_ch1[b]  = -1.0f; mean_pre_ch1[b]  = 0.0f; rms_pre_ch1[b]  = 0.0f;
            max_pre_ch2[b]  = -1.0f; mean_pre_ch2[b]  = 0.0f; rms_pre_ch2[b]  = 0.0f;
            max_QP_ch1[b]   = -1.0f; mean_QP_ch1[b]   = 0.0f; rms_QP_ch1[b]   = 0.0f;
            max_QP_ch2[b]   = -1.0f; mean_QP_ch2[b]   = 0.0f; rms_QP_ch2[b]   = 0.0f;
        }

        int valid_fft_count = 0;
        int mecanico_sample_count = 0;

        for (int i = FFT_SIZE; i < RAW_WORDS; i++) {
            if (((words[i] >> 16) == 0xEEEE) && ((words[i - 1] >> 16) != 0xEEEE)) {
                uint32_t tusers = words[i] & 0xFFFF;
                
                float scale_ch1 = pow2_lut[(uint8_t)((tusers >> 8) & 0xFF)] * g_tr1;
                float scale_ch2 = pow2_lut[(uint8_t)(tusers & 0xFFFF)] * g_tr2;

                int start_frame_idx = i - FFT_SIZE;

                for (int b = 0; b < NUM_BINS; b++) {
                    uint32_t raw_word = words[start_frame_idx + BIN_START + b];
                    float A_k_ch1 = ((float)(raw_word & 0xFFFF)) * scale_ch1;
                    float A_k_ch2 = ((float)(raw_word >> 16)) * scale_ch2;

                    // 1. Estadísticas del Pre-Detector (Sobre los datos puros sin ventana)
                    if (A_k_ch1 > max_pre_ch1[b]) max_pre_ch1[b] = A_k_ch1;
                    mean_pre_ch1[b] += A_k_ch1; rms_pre_ch1[b] += A_k_ch1 * A_k_ch1;
                    if (A_k_ch2 > max_pre_ch2[b]) max_pre_ch2[b] = A_k_ch2;
                    mean_pre_ch2[b] += A_k_ch2; rms_pre_ch2[b] += A_k_ch2 * A_k_ch2;

                    // 2. Acumulador de Ventana RMS Deslizante
                    window_sum_sq_ch1[b] += A_k_ch1 * A_k_ch1;
                    window_sum_sq_ch2[b] += A_k_ch2 * A_k_ch2;
                }
                
                valid_fft_count++;
                window_frame_count++;

                // ¿Llegamos al límite de tamaño de la ventana asignada?
                if (window_frame_count == window_size) {
                    for (int b = 0; b < NUM_BINS; b++) {
                        // Calcular valor RMS real de este bloque
                        float rms_window_ch1 = sqrtf(window_sum_sq_ch1[b] * inv_w);
                        float rms_window_ch2 = sqrtf(window_sum_sq_ch2[b] * inv_w);

                        // --- FILTRO DEL INDICADOR MECÁNICO ---
                        y1_ch1[b] += alpha_m * (rms_window_ch1 - y1_ch1[b]);
                        M_ch1[b]  += alpha_m * (y1_ch1[b] - M_ch1[b]);

                        y1_ch2[b] += alpha_m * (rms_window_ch2 - y1_ch2[b]);
                        M_ch2[b]  += alpha_m * (y1_ch2[b] - M_ch2[b]);

                        // 3. Estadísticas Post-Detector (Mapeadas idénticamente a las estructuras QP)
                        if (M_ch1[b] > max_QP_ch1[b]) max_QP_ch1[b] = M_ch1[b];
                        mean_QP_ch1[b] += M_ch1[b]; rms_QP_ch1[b] += M_ch1[b] * M_ch1[b];

                        if (M_ch2[b] > max_QP_ch2[b]) max_QP_ch2[b] = M_ch2[b];
                        mean_QP_ch2[b] += M_ch2[b]; rms_QP_ch2[b] += M_ch2[b] * M_ch2[b];
                    }
                    mecanico_sample_count++;
                    
                    // Resetear los acumuladores de ventana de forma limpia
                    window_frame_count = 0;
                    memset(window_sum_sq_ch1, 0, NUM_BINS * sizeof(float));
                    memset(window_sum_sq_ch2, 0, NUM_BINS * sizeof(float));
                }

                i += (FFT_SIZE - 1);
            }
        }

        // Normalización estadística del bloque de 3s
        if (valid_fft_count > 0) {
            float inv_count = 1.0f / (float)valid_fft_count;
            for (int b = 0; b < NUM_BINS; b++) {
                mean_pre_ch1[b] *= inv_count; rms_pre_ch1[b] = sqrtf(rms_pre_ch1[b] * inv_count);
                mean_pre_ch2[b] *= inv_count; rms_pre_ch2[b] = sqrtf(rms_pre_ch2[b] * inv_count);
            }
        }
        
        if (mecanico_sample_count > 0) {
            float inv_m_count = 1.0f / (float)mecanico_sample_count;
            for (int b = 0; b < NUM_BINS; b++) {
                mean_QP_ch1[b] *= inv_m_count; rms_QP_ch1[b] = sqrtf(rms_QP_ch1[b] * inv_m_count);
                mean_QP_ch2[b] *= inv_m_count; rms_QP_ch2[b] = sqrtf(rms_QP_ch2[b] * inv_m_count);
            }
        }

        // Empaquetado binario unificado (Garantiza total compatibilidad con la interfaz Python)
        int offset = 0;
        memcpy(&processed_output_buffer[offset], max_pre_ch1,  NUM_BINS * sizeof(float)); offset += NUM_BINS;
        memcpy(&processed_output_buffer[offset], mean_pre_ch1, NUM_BINS * sizeof(float)); offset += NUM_BINS;
        memcpy(&processed_output_buffer[offset], rms_pre_ch1,  NUM_BINS * sizeof(float)); offset += NUM_BINS;
        memcpy(&processed_output_buffer[offset], max_pre_ch2,  NUM_BINS * sizeof(float)); offset += NUM_BINS;
        memcpy(&processed_output_buffer[offset], mean_pre_ch2, NUM_BINS * sizeof(float)); offset += NUM_BINS;
        memcpy(&processed_output_buffer[offset], rms_pre_ch2,  NUM_BINS * sizeof(float)); offset += NUM_BINS;
        memcpy(&processed_output_buffer[offset], max_QP_ch1,   NUM_BINS * sizeof(float)); offset += NUM_BINS;
        memcpy(&processed_output_buffer[offset], mean_QP_ch1,  NUM_BINS * sizeof(float)); offset += NUM_BINS;
        memcpy(&processed_output_buffer[offset], rms_QP_ch1,   NUM_BINS * sizeof(float)); offset += NUM_BINS;
        memcpy(&processed_output_buffer[offset], max_QP_ch2,   NUM_BINS * sizeof(float)); offset += NUM_BINS;
        memcpy(&processed_output_buffer[offset], mean_QP_ch2,  NUM_BINS * sizeof(float)); offset += NUM_BINS;
        memcpy(&processed_output_buffer[offset], rms_QP_ch2,   NUM_BINS * sizeof(float));

        uint32_t total_payload_bytes = NUM_SPECTRA * NUM_BINS * sizeof(float);
        if (send_header_and_payload(sock, total_payload_bytes, processed_output_buffer) < 0) { break; }

        // 🛑 --- FIN DE PULSO ---
        *gpio2_data_ptr &= ~0x00000001; 

        *flag_ptr = 0;
        buffer_idx = (buffer_idx + 1) % num_buffers;
        if (interval > 0.0) usleep((useconds_t)(interval * 1000000));
    }

    return 0;
}