// stft_enable.c
// Migrated from stft_enable.py
// Usage: sudo ./stft_enable --value 1   (1=enable, 0=disable)

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>

// ----------------  GPIO number ----------------
#define GPIO_ENABLE_STFT  725

// ----------------  Sysfs paths ----------------
#define GPIO_EXPORT_PATH   "/sys/class/gpio/export"
#define GPIO_CLASS_PATH    "/sys/class/gpio/gpio"
#define PATH_BUF_LEN       64

// -----------------------------------------------
// export_gpio: export GPIO if not already exported.
// Equivalent to Python's export_gpio().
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
    usleep(50000); // 50 ms — same as time.sleep(0.05)
    return 0;
}

// -----------------------------------------------
// set_gpio_direction: "in" or "out".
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
// Equivalent to Python's write_gpio_value().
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
// print_usage
// -----------------------------------------------
static void print_usage(const char *prog)
{
    fprintf(stderr,
        "Usage: %s --value <0|1>\n"
        "  --value 1   enable STFT calculation block\n"
        "  --value 0   disable STFT calculation block\n",
        prog);
}

// -----------------------------------------------
// main
// -----------------------------------------------
int main(int argc, char *argv[])
{
    int value = -1;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--value") == 0 && i + 1 < argc) {
            // Support decimal and 0x hex — equivalent to int(s, 0) in Python
            char *end;
            value = (int)strtol(argv[++i], &end, 0);
            if (*end != '\0') {
                fprintf(stderr, "Invalid value: %s\n", argv[i]);
                print_usage(argv[0]);
                return 1;
            }
        } else if (strcmp(argv[i], "--help") == 0 || strcmp(argv[i], "-h") == 0) {
            print_usage(argv[0]);
            return 0;
        } else {
            fprintf(stderr, "Unknown argument: %s\n", argv[i]);
            print_usage(argv[0]);
            return 1;
        }
    }

    if (value < 0) {
        fprintf(stderr, "Error: --value is required\n");
        print_usage(argv[0]);
        return 1;
    }

    // Mask to 1 bit — equivalent to args.value & 0x1
    value = value & 0x1;
    printf("Writing value: %d to GPIO %d\n", value, GPIO_ENABLE_STFT);

    if (export_gpio(GPIO_ENABLE_STFT) != 0) {
        fprintf(stderr, "Error: You need superuser permissions to use GPIOs\n");
        return 1;
    }
    if (set_gpio_direction(GPIO_ENABLE_STFT, "out") != 0) return 1;
    if (write_gpio_value(GPIO_ENABLE_STFT, value)   != 0) return 1;

    printf("%s\n", value
        ? "STFT calculation block enabled successfully"
        : "STFT calculation block disabled successfully");

    return 0;
}
