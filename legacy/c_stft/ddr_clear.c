// ddr_clear.c
// Migrated from ddr_clear.py
// Usage: sudo ./ddr_clear [--ddr_base_addr 0x1ff00000] [--buffers 160] [--buffer_total 512000]

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <errno.h>

// ----------------  Defaults (match Python) ----------------
#define DDR_BASE_ADDR_DEFAULT   0x1ff00000UL
#define BUFFER_TOTAL_DEFAULT    (500 * 1024)    // 500 KB per buffer
#define NUM_BUFFERS_DEFAULT     160

// -----------------------------------------------
// print_usage
// -----------------------------------------------
static void print_usage(const char *prog)
{
    fprintf(stderr,
        "Usage: %s [options]\n"
        "  --ddr_base_addr ADDR   Base DDR address (default: 0x1ff00000)\n"
        "  --buffers N            Number of buffers to clear (default: 160)\n"
        "  --buffer_total N       Reserved size per buffer in bytes (default: 512000)\n",
        prog);
}

// -----------------------------------------------
// main
// -----------------------------------------------
int main(int argc, char *argv[])
{
    unsigned long ddr_base   = DDR_BASE_ADDR_DEFAULT;
    int           num_bufs   = NUM_BUFFERS_DEFAULT;
    size_t        buf_total  = BUFFER_TOTAL_DEFAULT;

    // Argument parsing
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--ddr_base_addr") == 0 && i + 1 < argc) {
            char *end;
            ddr_base = strtoul(argv[++i], &end, 0);
            if (*end != '\0') { fprintf(stderr, "Invalid ddr_base_addr\n"); return 1; }
        } else if (strcmp(argv[i], "--buffers") == 0 && i + 1 < argc) {
            num_bufs = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--buffer_total") == 0 && i + 1 < argc) {
            buf_total = (size_t)atol(argv[++i]);
        } else if (strcmp(argv[i], "--help") == 0 || strcmp(argv[i], "-h") == 0) {
            print_usage(argv[0]);
            return 0;
        } else {
            fprintf(stderr, "Unknown argument: %s\n", argv[i]);
            print_usage(argv[0]);
            return 1;
        }
    }

    size_t total_mem = (size_t)num_bufs * buf_total;

    int fd = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd < 0) {
        perror("open(/dev/mem)");
        fprintf(stderr, "Error: You need superuser permissions to access /dev/mem\n");
        return 1;
    }

    // Map the DDR region — equivalent to mmap.mmap() in Python
    void *map = mmap(NULL, total_mem, PROT_READ | PROT_WRITE,
                     MAP_SHARED, fd, (off_t)ddr_base);
    if (map == MAP_FAILED) {
        perror("mmap");
        close(fd);
        return 1;
    }

    // Zero the entire region — equivalent to ddr_map.write(b'\x00' * total_mem)
    memset(map, 0, total_mem);

    // Ensure writes reach the hardware before unmapping
    __sync_synchronize();

    munmap(map, total_mem);
    close(fd);

    printf("DDR cleared: 0x%08lX - 0x%08lX (%zu bytes)\n",
           ddr_base, ddr_base + total_mem - 1, total_mem);

    return 0;
}
