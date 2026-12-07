#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <sys/stat.h>

// ----------------  GPIO numbers ----------------
#define GPIO_LED2_RED    516
#define GPIO_LED2_GREEN  515
#define GPIO_LED2_BLUE   514
#define GPIO_LED1_RED    519
#define GPIO_LED1_GREEN  518
#define GPIO_LED1_BLUE   517
#define GPIO_BTN_RIGHT   512
#define GPIO_BTN_LEFT    513

// ----------------  Sysfs paths ----------------
#define GPIO_EXPORT_PATH   "/sys/class/gpio/export"
#define GPIO_UNEXPORT_PATH "/sys/class/gpio/unexport"
#define GPIO_CLASS_PATH    "/sys/class/gpio/gpio"

#define PATH_BUF_LEN 64

// -----------------------------------------------
// export_gpio: exports a GPIO so it's accessible
// from the sysfs filesystem. Equivalent to
// checking os.path.exists() before writing to
// /sys/class/gpio/export in Python.
// Returns 0 on success, -1 on error.
// -----------------------------------------------
static int export_gpio(int number) {
    char path[PATH_BUF_LEN];
    snprintf(path, sizeof(path), GPIO_CLASS_PATH "%d", number);

    struct stat st;
    if (stat(path, &st) == 0) {
        // Already exported
        return 0;
    }

    int fd = open(GPIO_EXPORT_PATH, O_WRONLY);
    if (fd < 0) {
        perror("open(export)");
        return -1;
    }

    char buf[16];
    int len = snprintf(buf, sizeof(buf), "%d", number);
    if (write(fd, buf, len) < 0) {
        perror("write(export)");
        close(fd);
        return -1;
    }

    close(fd);
    usleep(50000); // 50 ms — same as time.sleep(0.05) in Python
    return 0;
}

// -----------------------------------------------
// unexport_gpio: releases a GPIO.
// -----------------------------------------------
static int unexport_gpio(int number) {
    int fd = open(GPIO_UNEXPORT_PATH, O_WRONLY);
    if (fd < 0) {
        perror("open(unexport)");
        return -1;
    }

    char buf[16];
    int len = snprintf(buf, sizeof(buf), "%d", number);
    if (write(fd, buf, len) < 0) {
        perror("write(unexport)");
        close(fd);
        return -1;
    }

    close(fd);
    return 0;
}

// -----------------------------------------------
// set_gpio_direction: sets a GPIO as "in" or "out".
// -----------------------------------------------
static int set_gpio_direction(int number, const char *direction) {
    char path[PATH_BUF_LEN];
    snprintf(path, sizeof(path), GPIO_CLASS_PATH "%d/direction", number);

    int fd = open(path, O_WRONLY);
    if (fd < 0) {
        perror("open(direction)");
        return -1;
    }

    if (write(fd, direction, strlen(direction)) < 0) {
        perror("write(direction)");
        close(fd);
        return -1;
    }

    close(fd);
    return 0;
}

// -----------------------------------------------
// write_gpio_value: writes 0 or 1 to a GPIO output.
// -----------------------------------------------
static int write_gpio_value(int number, int value) {
    char path[PATH_BUF_LEN];
    snprintf(path, sizeof(path), GPIO_CLASS_PATH "%d/value", number);

    int fd = open(path, O_WRONLY);
    if (fd < 0) {
        perror("open(value) for write");
        return -1;
    }

    char c = value ? '1' : '0';
    if (write(fd, &c, 1) < 0) {
        perror("write(value)");
        close(fd);
        return -1;
    }

    close(fd);
    return 0;
}

// -----------------------------------------------
// read_gpio_value: reads 0 or 1 from a GPIO input.
// Returns the value (0 or 1), or -1 on error.
// -----------------------------------------------
static int read_gpio_value(int number) {
    char path[PATH_BUF_LEN];
    snprintf(path, sizeof(path), GPIO_CLASS_PATH "%d/value", number);

    int fd = open(path, O_RDONLY);
    if (fd < 0) {
        perror("open(value) for read");
        return -1;
    }

    // Read up to 3 bytes to capture "0\n" or "1\n" as sysfs returns them,
    // equivalent to Python's f.read().strip()
    char buf[3] = {0};
    ssize_t n = read(fd, buf, sizeof(buf) - 1);
    close(fd);

    if (n < 1) {
        perror("read(value)");
        return -1;
    }

    // Strip whitespace/newline and check first meaningful character
    for (int i = 0; i < n; i++) {
        if (buf[i] == '1') return 1;
        if (buf[i] == '0') return 0;
    }

    return 0;
}

// -----------------------------------------------
// parse_rgb: parses a 3-character string of '0'/'1'
// into three int values. Equivalent to parse_rgb()
// in Python's argparse section.
// Returns 0 on success, -1 if the string is invalid.
// -----------------------------------------------
static int parse_rgb(const char *bits, int *r, int *g, int *b) {
    if (strlen(bits) != 3 ||
        (bits[0] != '0' && bits[0] != '1') ||
        (bits[1] != '0' && bits[1] != '1') ||
        (bits[2] != '0' && bits[2] != '1')) {
        fprintf(stderr, "'%s' is not valid. Use 3 bits, example: 010\n", bits);
        return -1;
    }

    *r = bits[0] - '0';
    *g = bits[1] - '0';
    *b = bits[2] - '0';
    return 0;
}

// -----------------------------------------------
// cleanup: unexports all GPIOs. Called on both
// normal exit and error, mirroring Python's
// finally block.
// -----------------------------------------------
static void cleanup(void) {
    unexport_gpio(GPIO_LED1_RED);
    unexport_gpio(GPIO_LED1_GREEN);
    unexport_gpio(GPIO_LED1_BLUE);
    unexport_gpio(GPIO_LED2_RED);
    unexport_gpio(GPIO_LED2_GREEN);
    unexport_gpio(GPIO_LED2_BLUE);
    unexport_gpio(GPIO_BTN_LEFT);
    unexport_gpio(GPIO_BTN_RIGHT);
}

// -----------------------------------------------
// print_usage
// -----------------------------------------------
static void print_usage(const char *prog) {
    fprintf(stderr,
        "Usage: %s [--led1 RGB] [--led2 RGB]\n"
        "  --led1 RGB   3-bit RGB for LED1 (default: 100)\n"
        "  --led2 RGB   3-bit RGB for LED2 (default: 001)\n"
        "  example: %s --led1 010 --led2 110\n",
        prog, prog);
}

// -----------------------------------------------
// main
// -----------------------------------------------
int main(int argc, char *argv[]) {
    printf("GPIO Test Demo - Outputs and Inputs\n");

    // Defaults matching the Python argparse defaults
    const char *led1_str = "100";
    const char *led2_str = "001";

    // Simple argument parsing (--led1 and --led2)
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--led1") == 0 && i + 1 < argc) {
            led1_str = argv[++i];
        } else if (strcmp(argv[i], "--led2") == 0 && i + 1 < argc) {
            led2_str = argv[++i];
        } else if (strcmp(argv[i], "--help") == 0 || strcmp(argv[i], "-h") == 0) {
            print_usage(argv[0]);
            return 0;
        } else {
            fprintf(stderr, "Unknown argument: %s\n", argv[i]);
            print_usage(argv[0]);
            return 1;
        }
    }

    int led1_r, led1_g, led1_b;
    int led2_r, led2_g, led2_b;

    if (parse_rgb(led1_str, &led1_r, &led1_g, &led1_b) != 0 ||
        parse_rgb(led2_str, &led2_r, &led2_g, &led2_b) != 0) {
        return 1;
    }

    printf("LED1 -> R=%d G=%d B=%d\n", led1_r, led1_g, led1_b);
    printf("LED2 -> R=%d G=%d B=%d\n", led2_r, led2_g, led2_b);

    // Export all GPIOs
    if (export_gpio(GPIO_LED1_RED)   != 0 ||
        export_gpio(GPIO_LED1_GREEN) != 0 ||
        export_gpio(GPIO_LED1_BLUE)  != 0 ||
        export_gpio(GPIO_LED2_RED)   != 0 ||
        export_gpio(GPIO_LED2_GREEN) != 0 ||
        export_gpio(GPIO_LED2_BLUE)  != 0 ||
        export_gpio(GPIO_BTN_LEFT)   != 0 ||
        export_gpio(GPIO_BTN_RIGHT)  != 0) {
        fprintf(stderr, "Error: You need superuser permissions to use GPIOs\n");
        cleanup();
        return 1;
    }

    // Configure directions
    set_gpio_direction(GPIO_LED1_RED,   "out");
    set_gpio_direction(GPIO_LED1_GREEN, "out");
    set_gpio_direction(GPIO_LED1_BLUE,  "out");
    set_gpio_direction(GPIO_LED2_RED,   "out");
    set_gpio_direction(GPIO_LED2_GREEN, "out");
    set_gpio_direction(GPIO_LED2_BLUE,  "out");
    set_gpio_direction(GPIO_BTN_LEFT,   "in");
    set_gpio_direction(GPIO_BTN_RIGHT,  "in");

    // Write initial LED values
    write_gpio_value(GPIO_LED1_RED,   led1_r);
    write_gpio_value(GPIO_LED1_GREEN, led1_g);
    write_gpio_value(GPIO_LED1_BLUE,  led1_b);
    write_gpio_value(GPIO_LED2_RED,   led2_r);
    write_gpio_value(GPIO_LED2_GREEN, led2_g);
    write_gpio_value(GPIO_LED2_BLUE,  led2_b);

    sleep(1); // time.sleep(1)

    // Continuous button read loop — Ctrl+C to exit
    printf("Reading buttons (Ctrl+C to stop)...\n");
    while (1) {
        int btn_left  = read_gpio_value(GPIO_BTN_LEFT);
        int btn_right = read_gpio_value(GPIO_BTN_RIGHT);

        if (btn_left < 0 || btn_right < 0) {
            fprintf(stderr, "Error reading button GPIO\n");
            cleanup();
            return 1;
        }

        printf("BTN_LEFT=%d, BTN_RIGHT=%d\n", btn_left, btn_right);
        usleep(50000); // time.sleep(0.05)
    }

    // Unreachable in normal execution; cleanup happens via Ctrl+C.
    // For a graceful exit, add a SIGINT handler similar to test_2.c.
    cleanup();
    return 0;
}