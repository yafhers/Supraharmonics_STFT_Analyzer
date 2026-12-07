#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <getopt.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <signal.h>

#define HOST "192.168.18.46"    // IP de la PC (Servidor Control)
#define PORT_CONTROL 5001       // Puerto de control
#define MAX_DMAS 6              // Escalabilidad máxima de DMAs
#define BUFFER_TOTAL (40000 * 1024) // 40MB por buffer interno

// Configuración física del bloque compartido AXI GPIO para el ADC
#define GPIO_BASE_ADDR        0x41270000
#define GPIO_DATA_OFFSET      0x00
#define GPIO_TRI_OFFSET       0x04
#define BIT0_MASK             0x00000001 // Bit de control del ADC (GPIO 725)

// Estrutura que define la configuración de cada canal DMA
typedef struct {
    int dma_id;
    const char *ddr_base;
    const char *axi_base;
    int port;
} dma_config_t;

// --- CONFIGURACIÓN MATRIZ DE DMAs ---
dma_config_t dma_list[] = {
    {0, "0x1ff00000", "0x40400000", 5002},
 // {1, "0x208c4000", "0x40410000", 5003},
};

int num_active_dmas = sizeof(dma_list) / sizeof(dma_list[0]);

// =========================================================================
// 1. CONTROL QUIRÚRGICO DEL ADC (AXI GPIO)
// =========================================================================
void set_adc_state(int state) {
    int fd_mem = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd_mem < 0) {
        perror("[ERROR ADC] No se pudo abrir /dev/mem");
        return;
    }

    void *gpio_base = mmap(NULL, 0x1000, PROT_READ | PROT_WRITE, MAP_SHARED, fd_mem, GPIO_BASE_ADDR);
    if (gpio_base == MAP_FAILED) {
        perror("[ERROR ADC] Error al mapear AXI GPIO");
        close(fd_mem);
        return;
    }

    volatile uint32_t *gpio_tri_ptr  = (volatile uint32_t *)((uint8_t *)gpio_base + GPIO_TRI_OFFSET);
    volatile uint32_t *gpio_data_ptr = (volatile uint32_t *)((uint8_t *)gpio_base + GPIO_DATA_OFFSET);

    // Configurar Bit 0 como SALIDA (0) sin alterar Bit 1
    *gpio_tri_ptr &= ~BIT0_MASK;

    // Escribir estado quirúrgicamente
    if (state == 1) {
        *gpio_data_ptr |= BIT0_MASK;  // Activar ADC
    } else {
        *gpio_data_ptr &= ~BIT0_MASK; // Desactivar ADC
    }

    munmap(gpio_base, 0x1000);
    close(fd_mem);
}

// =========================================================================
// 2. LIMPIEZA FÍSICA DE LA MEMORIA DDR (Reemplaza a Python)
// =========================================================================
void clear_ddr_buffers(const char *ddr_base_str, int num_buffers) {
    uint32_t ddr_base_addr = strtoul(ddr_base_str, NULL, 0);
    size_t total_mem_bytes = (size_t)num_buffers * BUFFER_TOTAL;

    int fd_mem = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd_mem < 0) {
        perror("[ERROR DDR] No se pudo abrir /dev/mem para limpieza");
        return;
    }

    void *ddr_map = mmap(NULL, total_mem_bytes, PROT_READ | PROT_WRITE, MAP_SHARED, fd_mem, ddr_base_addr);
    if (ddr_map == MAP_FAILED) {
        perror("[ERROR DDR] Fallo en mmap de la DDR");
        close(fd_mem);
        return;
    }

    printf("[DDR] Limpiando región física: 0x%08X - 0x%08X (%zu MB)...\n", 
           ddr_base_addr, ddr_base_addr + (uint32_t)total_mem_bytes - 1, total_mem_bytes / (1024 * 1024));
    
    // Escritura masiva a cero de alta velocidad en memoria física
    memset(ddr_map, 0, total_mem_bytes);

    munmap(ddr_map, total_mem_bytes);
    close(fd_mem);
    printf("[DDR] Región limpiada a cero exitosamente.\n");
}

// =========================================================================
// 3. GESTIÓN DE SUBPROCESOS (Escritores y Lectores)
// =========================================================================
int is_process_running(pid_t pid) {
    if (pid <= 0) return 0;
    int status;
    pid_t res = waitpid(pid, &status, WNOHANG);
    if (res == 0) return 1; 
    return 0;
}

pid_t run_writer(int dma, const char *ddr_base, const char *axi_base) {
    pid_t pid = fork();
    if (pid == 0) { 
        char dma_str[16];
        snprintf(dma_str, sizeof(dma_str), "%d", dma);

        char *args[] = {
            "./dma_ddr_control", 
            "--buffers", "2", 
            "--ddr_base_addr", (char *)ddr_base, 
            "--axi_base_addr", (char *)axi_base, 
            "--dma", dma_str, 
            NULL
        };
        execvp(args[0], args);
        perror("ERROR crítico al arrancar Escritor DMA");
        exit(EXIT_FAILURE);
    }
    return pid;
}

pid_t run_reader(const char *host, int port, const char *ddr_base, const char *bin_name) {
    pid_t pid = fork();
    if (pid == 0) { 
        char port_str[16];
        snprintf(port_str, sizeof(port_str), "%d", port);
        
        char path_bin[128];
        snprintf(path_bin, sizeof(path_bin), "./%s", bin_name);

        char *args[] = {
            path_bin, 
            "--buffers", "2", 
            "--ddr_base_addr", (char *)ddr_base, 
            "--dest_ip", (char *)host, 
            "--dest_port", port_str, 
            NULL
        };
        execvp(args[0], args);
        perror("ERROR crítico al arrancar Lector DMA");
        exit(EXIT_FAILURE);
    }
    return pid;
}

void stop_process(pid_t pid, const char *name) {
    if (pid <= 0) return;
    printf("Enviando SIGTERM a %s (PID %d)...\n", name, pid);
    kill(pid, SIGTERM);

    int timeout = 30;
    int status;
    while (timeout > 0) {
        if (waitpid(pid, &status, WNOHANG) == pid) return;
        usleep(100000); 
        timeout--;
    }
    printf("%s no respondió, forzando SIGKILL...\n", name);
    kill(pid, SIGKILL);
    waitpid(pid, &status, 0);
}

// =========================================================================
// 4. FUNCIÓN PRINCIPAL Y PARSEO
// =========================================================================
int main(int argc, char *argv[]) {
    int value_opt = -1;

    static struct option long_options[] = {
        {"value", required_argument, 0, 'v'},
        {0, 0, 0, 0}
    };

    int opt;
    while ((opt = getopt_long(argc, argv, "v:", long_options, NULL)) != -1) {
        switch (opt) {
            case 'v':
                value_opt = atoi(optarg);
                break;
            default:
                fprintf(stderr, "Uso correcto: %s --value <0|1|2>\n", argv[0]);
                return EXIT_FAILURE;
        }
    }

    if (value_opt < 0 || value_opt > 2) {
        fprintf(stderr, "[ERROR] Debe especificar --value con 0, 1 o 2.\n");
        fprintf(stderr, "  0: dma_socket_sender_QP\n  1: dma_socket_sender_Mecanico\n  2: dma_socket_sender_Window\n");
        return EXIT_FAILURE;
    }

    // Mapeo del binario del lector según la selección del terminal
    const char *reader_binaries[] = {
        "dma_socket_sender_QP",
        "dma_socket_sender_Mecanico",
        "dma_socket_sender_Window"
    };
    const char *selected_reader = reader_binaries[value_opt];
    printf("[ORQUESTADOR] Modo activo. Lector asignado: %s\n", selected_reader);

    pid_t writers[MAX_DMAS] = {0};
    pid_t readers[MAX_DMAS] = {0};

    int sock = socket(AF_INET, SOCK_STREAM, 0);
    if (sock < 0) { perror("ERROR socket control"); return EXIT_FAILURE; }

    struct sockaddr_in server_addr;
    memset(&server_addr, 0, sizeof(server_addr));
    server_addr.sin_family = AF_INET;
    server_addr.sin_port = htons(PORT_CONTROL);
    inet_pton(AF_INET, HOST, &server_addr.sin_addr);

    printf("Conectando a PC de Control (%s:%d)...\n", HOST, PORT_CONTROL);
    if (connect(sock, (struct sockaddr *)&server_addr, sizeof(server_addr)) < 0) {
        perror("ERROR de conexión"); close(sock); return EXIT_FAILURE;
    }
    printf("Conectado con éxito. Esperando comandos de la UI...\n");

    char cmd;
    while (recv(sock, &cmd, 1, 0) > 0) {
        
        if (cmd == '1') {
            printf("\n--- SECUENCIA DE ARRANQUE SEGURO (Comando [1]) ---\n");
            
            // Paso A: Apagar ADC de forma preventiva (Evita escrituras del FPGA en vivo)
            set_adc_state(0);
            printf("[PASO 1/4] ADC Apagado de forma preventiva.\n");

            // Paso B: Limpieza total de los buffers en la DDR compartida
            printf("[PASO 2/4] Iniciando limpieza de memoria física...\n");
            for (int i = 0; i < num_active_dmas; i++) {
                clear_ddr_buffers(dma_list[i].ddr_base, 2); // 2 buffers de 40MB c/u
            }

            // Paso C: Lanzar hilos de infraestructura de datos (Escritores y Lectores)
            printf("[PASO 3/4] Lanzando subprocesos de datos...\n");
            for (int i = 0; i < num_active_dmas; i++) {
                dma_config_t p = dma_list[i];

                if (!is_process_running(writers[i])) {
                    writers[i] = run_writer(p.dma_id, p.ddr_base, p.axi_base);
                    printf("  -> Writer DMA%d en ejecución (PID %d)\n", p.dma_id, writers[i]);
                }
                if (!is_process_running(readers[i])) {
                    readers[i] = run_reader(HOST, p.port, p.ddr_base, selected_reader);
                    printf("  -> Lector [%s] para DMA%d en ejecución (PID %d)\n", selected_reader, p.dma_id, readers[i]);
                }
            }

            // Paso D: Breve estabilización y Encendido del ADC
            usleep(100000); // 100 milisegundos de establecimiento de hilos
            set_adc_state(1);
            printf("[PASO 4/4] ADC ENCENDIDO. FPGA transmitiendo datos de forma segura.\n");
        } 
        
        else if (cmd == '0') {
            printf("\n--- SECUENCIA DE PARADA SEGURA (Comando [0]) ---\n");
            
            // Paso A: Apagar el ADC de inmediato (Detiene el streaming del FPGA de golpe)
            set_adc_state(0);
            printf("[PASO 1/2] ADC Apagado de inmediato. Flujo FPGA congelado.\n");

            // Paso B: Detener procesos hijos
            printf("[PASO 2/2] Terminando procesos de almacenamiento y transmisión...\n");
            for (int i = 0; i < num_active_dmas; i++) {
                char label[128];
                if (is_process_running(writers[i])) {
                    snprintf(label, sizeof(label), "Writer DMA%d", dma_list[i].dma_id);
                    stop_process(writers[i], label); writers[i] = 0;
                }
                if (is_process_running(readers[i])) {
                    snprintf(label, sizeof(label), "Lector %s DMA%d", selected_reader, dma_list[i].dma_id);
                    stop_process(readers[i], label); readers[i] = 0;
                }
            }
            printf("Sistema en estado seguro y en reposo.\n");
        }
    }

    // Limpieza de pánico si la conexión se rompe abruptamente
    set_adc_state(0);
    for (int i = 0; i < num_active_dmas; i++) {
        if (is_process_running(writers[i])) kill(writers[i], SIGKILL);
        if (is_process_running(readers[i])) kill(readers[i], SIGKILL);
    }
    
    close(sock);
    return 0;
}