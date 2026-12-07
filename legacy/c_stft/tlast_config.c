// tlast_config.c
// Migrated from tlast_config.py
// Usage: sudo ./tlast_config --value 4096
//        sudo ./tlast_config --value 0x1000

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>

// ----------------  GPIO base ----------------
#define GPIO_LENGTH_TLAST  626   // Base GPIO for the TLAST generator buffer size (16 bits)
#define TLAST_BITS         16

// ----------------  Sysfs paths ----------------
#define GPIO_EXPORT_PATH   "/sys/class/gpio/export"
#define GPIO_CLASS_PATH    "/sys/class/gpio/gpio"
#define PATH_BUF_LEN       64

// -----------------------------------------------
// export_gpio: export a single GPIO if needed.
// -----------------------------------------------
static int export_gpio(int number)
{
    char path[PATH_BUF_LEN];
    snprintf(path, sizeof(path), GPIO_CLASS_PATH "%d", number);

    struct stat st;
    if (stat(path, &st) == 0)
        return 0; // already exported

    int fd = open(GPIO_EXPORT_PATH, O_WRONLY);
    if (fd < 0) { perror("open(export)"); return -1; }

    char buf[16];
    int len = snprintf(buf, sizeof(buf), "%d", number);
    if (write(fd, buf, len) < 0) { perror("write(export)"); close(fd); return -1; }

    close(fd);
    usleep(50000); // 50 ms
    return 0;
}

// -----------------------------------------------
// set_gpio_direction
// -----------------------------------------------
static int set_gpio_direction(int number, const char *direction)
{
    char path[PATH_BUF_LEN];
    snprintf(path, sizeof(path), GPIO_CLASS_PATH "%d/direction", number);

    int fd = open(path, O_WRONLY);
    if (fd < 0) { perror("open(direction)"); return -1; }

    if (write(fd, direction, strlen(direction)) < 0) {
        perror("write(direction)"); close(fd); return -1;
    }
    close(fd);
    return 0;
}

// -----------------------------------------------
// write_gpio_value: write 0 or 1.
// -----------------------------------------------
static int write_gpio_value(int number, int value)
{
    char path[PATH_BUF_LEN];
    snprintf(path, sizeof(path), GPIO_CLASS_PATH "%d/value", number);

    int fd = open(path, O_WRONLY);
    if (fd < 0) { perror("open(value)"); return -1; }

    char c = value ? '1' : '0';
    if (write(fd, &c, 1) < 0) { perror("write(value)"); close(fd); return -1; }

    close(fd);
    return 0;
}

// -----------------------------------------------
// export_gpio_block: export and configure a block
// of 'bits' consecutive GPIOs starting at base.
// Equivalent to Python's export_gpio_block().
// -----------------------------------------------
static int export_gpio_block(int base_gpio, int bits, const char *direction)
{
    for (int i = 0; i < bits; i++) {
        int gpio_num = base_gpio + i;
        if (export_gpio(gpio_num) != 0)          return -1;
        if (set_gpio_direction(gpio_num, direction) != 0) return -1;
    }
    return 0;
}

// -----------------------------------------------
// write_gpio_block: write the bits of 'value'
// across 'bits' consecutive GPIOs.
// Equivalent to Python's write_gpio_block().
// LSB → lowest GPIO number (same as Python).
// -----------------------------------------------
static int write_gpio_block(int base_gpio, int bits, uint32_t value)
{
    for (int i = 0; i < bits; i++) {
        int bit_val = (value >> i) & 1;
        if (write_gpio_value(base_gpio + i, bit_val) != 0)
            return -1;
    }
    return 0;
}

// -----------------------------------------------
// print_usage
// -----------------------------------------------
static void print_usage(const char *prog)
{
    fprintf(stderr,
        "Usage: %s --value <N>\n"
        "  --value N   buffer size (decimal or 0x hex), e.g. 4096 or 0x1000\n"
        "  Writes a 16-bit value to GPIOs %d-%d\n",
        prog, GPIO_LENGTH_TLAST, GPIO_LENGTH_TLAST + TLAST_BITS - 1);
}

// -----------------------------------------------
// main
// -----------------------------------------------
int main(int argc, char *argv[])
{
    long raw_value = -1;
    int value_set  = 0;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--value") == 0 && i + 1 < argc) {
            char *end;
            raw_value = strtol(argv[++i], &end, 0); // base 0 = auto (dec/hex)
            if (*end != '\0') {
                fprintf(stderr, "Invalid value: %s\n", argv[i]);
                print_usage(argv[0]);
                return 1;
            }
            value_set = 1;
        } else if (strcmp(argv[i], "--help") == 0 || strcmp(argv[i], "-h") == 0) {
            print_usage(argv[0]);
            return 0;
        } else {
            fprintf(stderr, "Unknown argument: %s\n", argv[i]);
            print_usage(argv[0]);
            return 1;
        }
    }

    if (!value_set) {
        fprintf(stderr, "Error: --value is required\n");
        print_usage(argv[0]);
        return 1;
    }

    // Mask to 16 bits — equivalent to args.value & 0xFFFF
    uint32_t value = (uint32_t)(raw_value & 0xFFFF);
    printf("Writing value: %u (0x%04X) to GPIOs %d-%d\n",
           value, value, GPIO_LENGTH_TLAST, GPIO_LENGTH_TLAST + TLAST_BITS - 1);

    if (export_gpio_block(GPIO_LENGTH_TLAST, TLAST_BITS, "out") != 0) {
        fprintf(stderr, "Error: You need superuser permissions to use GPIOs\n");
        return 1;
    }

    if (write_gpio_block(GPIO_LENGTH_TLAST, TLAST_BITS, value) != 0) {
        fprintf(stderr, "Error writing GPIO block\n");
        return 1;
    }

    printf("All GPIOs configured successfully\n");
    return 0;
}
