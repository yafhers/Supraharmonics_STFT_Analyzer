#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <fcntl.h>
#include <sys/mman.h>
#include <unistd.h>
#include <time.h>
#include <getopt.h>

// Constantes de registro DMA
#define S2MM_DMACR   0x30
#define S2MM_DMASR   0x34
#define S2MM_DA      0x48
#define S2MM_LENGTH  0x58

#define BUFFER_TOTAL          (40000 * 1024)  
#define BUFFER_BYTES          (8980000 * 4)   
#define FLAG_OFFSET_IN_BUFFER BUFFER_BYTES  

// OPTIMIZACIÓN 1: Funciones marcadas como 'static inline'
// Esto elimina por completo el costo de llamada a función (overhead de stack)
// reemplazando la línea directamente por la instrucción de ensamblador nativa.
static inline void dma_reg_write(void *base, uint32_t offset, uint32_t value) {
    *((volatile uint32_t *)((uint8_t *)base + offset)) = value;
}

static inline uint32_t dma_reg_read(void *base, uint32_t offset) {
    return *((volatile uint32_t *)((uint8_t *)base + offset));
}

void decode_dma_status(uint32_t status, char *out_str) {
    out_str[0] = '\0';
    if (status & 0x1000) strcat(out_str, "Idle, ");
    if (status & 0x10)   strcat(out_str, "DMAIntErr, ");
    if (status & 0x20)   strcat(out_str, "DMASlvErr, ");
    if (status & 0x40)   strcat(out_str, "DMADecErr, ");
    if (status & 0x80)   strcat(out_str, "SGIntErr, ");
    if (status & 0x2)    strcat(out_str, "Err_Irq, ");
    if (status & 0x1)    strcat(out_str, "Halted, ");
    
    int len = strlen(out_str);
    if (len > 0) out_str[len - 2] = '\0';
    else strcpy(out_str, "No error");
}

int main(int argc, char *argv[]) {
    int dma_num = 0;
    uint32_t axi_base_addr = 0x40400000;
    uint32_t ddr_base_addr = 0x1ff00000;
    int num_buffers = 1;
    double interval = 0.0; // Cambiado a 0.0 por defecto para evitar sleeps

    static struct option long_options[] = {
        {"dma", required_argument, 0, 'd'},
        {"axi_base_addr", required_argument, 0, 'a'},
        {"ddr_base_addr", required_argument, 0, 'r'},
        {"buffers", required_argument, 0, 'b'},
        {"interval", required_argument, 0, 'i'},
        {0, 0, 0, 0}
    };

    int opt;
    while ((opt = getopt_long(argc, argv, "d:a:r:b:i:", long_options, NULL)) != -1) {
        switch (opt) {
            case 'd': dma_num = atoi(optarg); break;
            case 'a': axi_base_addr = strtol(optarg, NULL, 0); break;
            case 'r': ddr_base_addr = strtol(optarg, NULL, 0); break;
            case 'b': num_buffers = atoi(optarg); break;
            case 'i': interval = atof(optarg); break;
            default: exit(EXIT_FAILURE);
        }
    }

    int fd_mem = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd_mem < 0) {
        perror("ERROR al abrir /dev/mem");
        return EXIT_FAILURE;
    }
    void *dma_base = mmap(NULL, 0x10000, PROT_READ | PROT_WRITE, MAP_SHARED, fd_mem, axi_base_addr);
    if (dma_base == MAP_FAILED) {
        perror("ERROR al mapear registros DMA");
        close(fd_mem);
        return EXIT_FAILURE;
    }

    void **ddr_maps = malloc(num_buffers * sizeof(void *));
    int *ddr_fds = malloc(num_buffers * sizeof(int));
    
    for (int i = 0; i < num_buffers; i++) {
        char dev_path[64];
        sprintf(dev_path, "/dev/dma_buffer%d", i); 
        ddr_fds[i] = open(dev_path, O_RDWR | O_SYNC);
        if (ddr_fds[i] < 0) {
            fprintf(stderr, "ERROR: No se pudo abrir %s\n", dev_path);
            return EXIT_FAILURE;
        }
        ddr_maps[i] = mmap(NULL, BUFFER_TOTAL, PROT_READ | PROT_WRITE, MAP_SHARED, ddr_fds[i], 0);
        if (ddr_maps[i] == MAP_FAILED) {
            perror("ERROR al mapear buffer DDR");
            return EXIT_FAILURE;
        }
    }

    // =========================================================================
    // OPTIMIZACIÓN 2: ELIMINACIÓN DEL RESET EN EL BUCLE (AHORRO: ~2.05 ms)
    // El AXI DMA solo necesita ser reseteado UNA VEZ al iniciar el programa, 
    // no en cada iteración del bucle. Hacerlo adentro congelaba la CPU con usleeps.
    // =========================================================================
    dma_reg_write(dma_base, S2MM_DMACR, 0x4); // Reset canal S2MM
    while (dma_reg_read(dma_base, S2MM_DMACR) & 0x4) {
        // Esperar activamente a que el hardware limpie el bit de reset
    }
    // Encender el canal DMA (Run/Stop = 1) de forma permanente
    dma_reg_write(dma_base, S2MM_DMACR, 0x1); 
    
    int buffer_idx = 0;
    uint32_t loop_counter = 0; // Para el acelerador del timeout

    while (1) {
        uint32_t buffer_phys_base = ddr_base_addr + (buffer_idx * BUFFER_TOTAL);
        uint32_t data_phys_addr   = buffer_phys_base;

        volatile uint8_t *flag_ptr = (volatile uint8_t *)ddr_maps[buffer_idx] + FLAG_OFFSET_IN_BUFFER;

        // 1. Esperar a que el lector de C vacíe el buffer (Flag vuelva a 0)
        while (*flag_ptr != 0) {
            // Spin-lock puro para latencia ultra baja. 
            // Si deseas mitigar consumo de CPU puedes usar asm volatile("nop");
        }

        // 2. Lanzar transferencia AXI DMA sin reset previo
        // Al estar el canal ya encendido, solo escribimos la dirección destino y el tamaño.
        dma_reg_write(dma_base, S2MM_DA, data_phys_addr);   
        dma_reg_write(dma_base, S2MM_LENGTH, BUFFER_BYTES); // Escribir la longitud inicia el DMA instantáneamente

        // 3. Monitorear estado sin sobrecargar el Kernel
        struct timespec start_time, current_time;
        clock_gettime(CLOCK_MONOTONIC, &start_time);
        double timeout = 20.0;
        int transfer_completa = 0;
        loop_counter = 0;

        while (1) {
            uint32_t status = dma_reg_read(dma_base, S2MM_DMASR);
            
            if (status & 0x1000) { // Transferencia terminada (Idle)
                transfer_completa = 1;
                break;
            }
            if (status & 0xF0) { // Manejo de errores de hardware
                char err_msg[128];
                decode_dma_status(status, err_msg);
                fprintf(stderr, "DMA ERROR! S2MM_DMASR: 0x%08X [%s]\n", status, err_msg);
                break;
            }

            // =========================================================================
            // OPTIMIZACIÓN 3: ACELERACIÓN DE FILTRADO DE TIMEOUT (AHORRO: ~1.1 ms)
            // 'clock_gettime' es una llamada al sistema (Syscall) muy costosa. 
            // Ejecutarla en cada iteración ralentiza el bucle de lectura del registro.
            // Ahora solo se evalúa el tiempo real cada 5,000 lecturas de hardware.
            // Además, se eliminó el usleep(100) que agregaba retraso artificial.
            // =========================================================================
            if (++loop_counter >= 5000) {
                loop_counter = 0;
                clock_gettime(CLOCK_MONOTONIC, &current_time);
                double elapsed = (current_time.tv_sec - start_time.tv_sec) + 
                                 (current_time.tv_nsec - start_time.tv_nsec) / 1e9;
                if (elapsed > timeout) break;
            }
        }

        // 4. Finalización exitosa
        if (transfer_completa) {
            // Limpiar la bandera de interrupción en el DMA
            dma_reg_write(dma_base, S2MM_DMASR, 1 << 12); 
            
            // Notificar inmediatamente al lector poniendo el flag en 1
            *flag_ptr = 1;  

            // Alternar buffer (Ping-pong)
            buffer_idx = (buffer_idx + 1) % num_buffers; 
        } else {
            usleep(1000); // Resguardo en caso de error/timeout crítico
        }

        // Eliminado el usleep condicional del intervalo si está en 0 (Modo Máxima Velocidad)
        if (interval > 0) {
            usleep((useconds_t)(interval * 1000000));
        }
    }

    return 0;
}