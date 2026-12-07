// dma_writer.c
// Migrated from dma_writer.py
// Continuously writes STFT data from AXI DMA to DDR using circular buffers.
//
// Usage:
//   sudo ./dma_writer [--dma 0] [--axi_base_addr 0x40400000] \
//                     [--ddr_base_addr 0x1ff00000] [--buffers 2] \
//                     [--interval 0]

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <signal.h>
#include <sys/mman.h>
#include <time.h>

// ----------------  AXI DMA register offsets ----------------
#define S2MM_DMACR   0x30
#define S2MM_DMASR   0x34
#define S2MM_DA      0x48
#define S2MM_LENGTH  0x58

// ----------------  Defaults (match Python) ----------------
#define DDR_BASE_ADDR_DEFAULT   0x1ff00000UL
#define BUFFER_TOTAL            (40000UL * 1024UL)  // 40 MB per buffer
#define BUFFER_BYTES            (8980000UL * 4UL)   // useful data bytes
#define FLAG_OFFSET             BUFFER_BYTES        // flag byte right after data
#define AXI_BASE_ADDR_DEFAULT   0x40400000UL
#define DMA_MAP_BYTES           0x10000UL
#define DMA_TIMEOUT_S           20.0

static volatile sig_atomic_t g_stop = 0;
static void on_sigint(int sig) { (void)sig; g_stop = 1; }

// -----------------------------------------------
// MMIO helpers (same pattern as the reference C files)
// -----------------------------------------------
static inline void mmio_barrier(void) { __sync_synchronize(); }

static inline void dma_reg_write(volatile uint32_t *dma, uint32_t off, uint32_t v)
{
    dma[off / 4] = v;
    mmio_barrier();
}

static inline uint32_t dma_reg_read(volatile uint32_t *dma, uint32_t off)
{
    mmio_barrier();
    return dma[off / 4];
}

// -----------------------------------------------
// decode_dma_status: human-readable status flags.
// Equivalent to Python's decode_dma_status().
// -----------------------------------------------
static void decode_dma_status(uint32_t status, char *out, size_t out_len)
{
    out[0] = '\0';
    if (status & 0x1000) strncat(out, "IOC_Irq ",    out_len - strlen(out) - 1);
    if (status & 0x0010) strncat(out, "DMAIntErr ",  out_len - strlen(out) - 1);
    if (status & 0x0020) strncat(out, "DMASlvErr ",  out_len - strlen(out) - 1);
    if (status & 0x0040) strncat(out, "DMADecErr ",  out_len - strlen(out) - 1);
    if (status & 0x0080) strncat(out, "SGIntErr ",   out_len - strlen(out) - 1);
    if (status & 0x0002) strncat(out, "Err_Irq ",    out_len - strlen(out) - 1);
    if (status & 0x0001) strncat(out, "Halted",      out_len - strlen(out) - 1);
    if (out[0] == '\0')  strncpy(out, "No flags", out_len - 1);
}

// -----------------------------------------------
// wait_for_empty: poll flag byte until 0.
// Equivalent to Python's wait_for_empty().
// -----------------------------------------------
static void wait_for_empty(volatile uint8_t *ddr, size_t flag_offset)
{
    while (!g_stop && ddr[flag_offset] != 0)
        usleep(1000); // 1 ms
}

// -----------------------------------------------
// set_flag_ready: write 1 to signal buffer ready.
// Equivalent to Python's set_flag_ready().
// -----------------------------------------------
static void set_flag_ready(volatile uint8_t *ddr, size_t flag_offset)
{
    ddr[flag_offset] = 1;
    mmio_barrier();
}

// -----------------------------------------------
// start_dma_transfer: reset channel, set destination,
// enable, and kick off with LENGTH write.
// Equivalent to Python's start_dma_transfer().
// -----------------------------------------------
static void start_dma_transfer(volatile uint32_t *dma, uint32_t dst_addr)
{
    dma_reg_write(dma, S2MM_DMACR, 0x4);      // Reset channel
    usleep(1000);
    dma_reg_write(dma, S2MM_DMACR, 0x0);      // Clear reset
    usleep(1000);
    dma_reg_write(dma, S2MM_DA,     dst_addr); // Destination address
    dma_reg_write(dma, S2MM_DMACR, 0x1);      // Enable S2MM
    dma_reg_write(dma, S2MM_LENGTH, (uint32_t)BUFFER_BYTES); // Start transfer
}

// -----------------------------------------------
// wait_for_transfer: poll DMASR until done, error,
// or timeout. Equivalent to Python's wait_for_transfer().
// Returns: 0=ok, 1=error, 2=timeout
// -----------------------------------------------
static int wait_for_transfer(volatile uint32_t *dma, int dma_id, int buffer_idx)
{
    struct timespec t_start, t_now;
    clock_gettime(CLOCK_MONOTONIC, &t_start);

    while (!g_stop) {
        uint32_t status = dma_reg_read(dma, S2MM_DMASR);

        if (status & 0x1000) {
            printf("DMA%d buffer %d: transfer complete\n", dma_id, buffer_idx);
            return 0;
        }

        if (status & 0xF0) {
            char flags[128];
            decode_dma_status(status, flags, sizeof(flags));
            printf("DMA%d buffer %d: transfer error — %s\n", dma_id, buffer_idx, flags);
            return 1;
        }

        clock_gettime(CLOCK_MONOTONIC, &t_now);
        double elapsed = (t_now.tv_sec  - t_start.tv_sec) +
                         (t_now.tv_nsec - t_start.tv_nsec) * 1e-9;
        if (elapsed > DMA_TIMEOUT_S) {
            printf("DMA%d buffer %d: transfer timeout\n", dma_id, buffer_idx);
            return 2;
        }

        usleep(1000);
    }
    return 2; // interrupted
}

// -----------------------------------------------
// print_usage
// -----------------------------------------------
static void print_usage(const char *prog)
{
    fprintf(stderr,
        "Usage: %s [options]\n"
        "  --dma N                AXI DMA index (default: 0)\n"
        "  --axi_base_addr ADDR   AXI DMA base address (default: 0x40400000)\n"
        "  --ddr_base_addr ADDR   DDR base address (default: 0x1ff00000)\n"
        "  --buffers N            Number of circular buffers (default: 2)\n"
        "  --interval F           Pause between transfers in seconds (default: 0)\n",
        prog);
}

// -----------------------------------------------
// main
// -----------------------------------------------
int main(int argc, char *argv[])
{
    signal(SIGINT, on_sigint);

    // Defaults
    int           dma_id    = 0;
    unsigned long axi_base  = AXI_BASE_ADDR_DEFAULT;
    unsigned long ddr_base  = DDR_BASE_ADDR_DEFAULT;
    int           num_bufs  = 2;
    float         interval  = 0.0f;

    for (int i = 1; i < argc; i++) {
        if      (strcmp(argv[i], "--dma")           == 0 && i+1 < argc)
            dma_id   = atoi(argv[++i]);
        else if (strcmp(argv[i], "--axi_base_addr") == 0 && i+1 < argc)
            axi_base = strtoul(argv[++i], NULL, 0);
        else if (strcmp(argv[i], "--ddr_base_addr") == 0 && i+1 < argc)
            ddr_base = strtoul(argv[++i], NULL, 0);
        else if (strcmp(argv[i], "--buffers")       == 0 && i+1 < argc)
            num_bufs = atoi(argv[++i]);
        else if (strcmp(argv[i], "--interval")      == 0 && i+1 < argc)
            interval = (float)atof(argv[++i]);
        else if (strcmp(argv[i], "--help") == 0 || strcmp(argv[i], "-h") == 0) {
            print_usage(argv[0]); return 0;
        } else {
            fprintf(stderr, "Unknown argument: %s\n", argv[i]);
            print_usage(argv[0]); return 1;
        }
    }

    size_t ddr_map_size = (size_t)num_bufs * BUFFER_TOTAL;

    printf("DMA%d configuration:\n", dma_id);
    printf("  AXI base : 0x%08lX\n", axi_base);
    printf("  DDR base : 0x%08lX\n", ddr_base);
    printf("  Buffers  : %d\n", num_bufs);

    // Open /dev/mem once and map both regions (same fd, different offsets)
    int fd = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd < 0) {
        perror("open(/dev/mem)");
        fprintf(stderr, "Error: You need superuser permissions to access /dev/mem\n");
        return 1;
    }

    volatile uint32_t *dma_regs = (volatile uint32_t *)mmap(
        NULL, DMA_MAP_BYTES, PROT_READ | PROT_WRITE, MAP_SHARED, fd, (off_t)axi_base);
    if (dma_regs == MAP_FAILED) {
        perror("mmap(AXI DMA)"); close(fd); return 1;
    }

    volatile uint8_t *ddr = (volatile uint8_t *)mmap(
        NULL, ddr_map_size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, (off_t)ddr_base);
    if (ddr == MAP_FAILED) {
        perror("mmap(DDR)");
        munmap((void *)dma_regs, DMA_MAP_BYTES);
        close(fd);
        return 1;
    }

    int buffer_idx = 0;

    while (!g_stop) {
        size_t   data_offset = (size_t)buffer_idx * BUFFER_TOTAL;
        size_t   flag_offset = data_offset + FLAG_OFFSET;
        uint32_t data_addr   = (uint32_t)(ddr_base + data_offset);

        printf("DMA%d buffer %d: waiting for empty flag at 0x%08X\n",
               dma_id, buffer_idx, data_addr);

        // Wait until reader has consumed the previous buffer
        wait_for_empty(ddr, flag_offset);
        if (g_stop) break;

        // Launch DMA transfer into current buffer
        printf("DMA%d buffer %d: starting transfer...\n", dma_id, buffer_idx);
        start_dma_transfer(dma_regs, data_addr);

        int result = wait_for_transfer(dma_regs, dma_id, buffer_idx);

        if (result == 0) {
            // Clear IOC_Irq bit and mark buffer ready for reader
            dma_reg_write(dma_regs, S2MM_DMASR, 1u << 12);
            set_flag_ready(ddr, flag_offset);
            buffer_idx = (buffer_idx + 1) % num_bufs;
        } else {
            // On error or timeout, retry same buffer after brief pause
            printf("DMA%d: waiting for ADC reactivation...\n", dma_id);
            usleep(1000);
        }

        if (interval > 0.0f)
            usleep((useconds_t)(interval * 1e6f));
    }

    printf("Interrupted by user. Closing DMA and DDR maps...\n");

    munmap((void *)dma_regs, DMA_MAP_BYTES);
    munmap((void *)ddr, ddr_map_size);
    close(fd);
    return 0;
}
