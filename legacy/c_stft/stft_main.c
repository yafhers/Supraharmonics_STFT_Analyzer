// stft_main.c
// Migrated from stft_main.py
// Connects to a PC control server, receives commands, and launches/stops
// dma_writer and ddr_sender subprocesses via fork()/exec().
//
// Usage: sudo ./stft_main

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#include <signal.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>

// ----------------  Network ----------------
#define HOST          "192.168.18.14"
#define PORT_CONTROL  5001

// ----------------  DMA configuration ----------------
// Each entry matches one row in Python's DMAS list.
// Add or comment out entries to match your hardware.
typedef struct {
    int         dma;
    const char *ddr_base;
    const char *axi_base;
    int         port;
} dma_config_t;

static const dma_config_t DMAS[] = {
    { 0, "0x1ff00000", "0x40400000", 5002 },
//  { 1, "0x208c4000", "0x40410000", 5003 },
//  { 2, "0x21288000", "0x40420000", 5004 },
//  { 3, "0x21c4c000", "0x40430000", 5005 },
//  { 4, "0x22610000", "0x40440000", 5006 },
//  { 5, "0x22fd4000", "0x40450000", 5007 },
};
#define NUM_DMAS  ((int)(sizeof(DMAS) / sizeof(DMAS[0])))

// Reader executable assigned to each DMA index.
// Equivalent to Python's DMA_READER_SCRIPT dict.
static const char *dma_reader_exe(int dma_id)
{
    switch (dma_id) {
        case 0: return "./ddr_sender_app";
        default: return "./ddr_sender_app";
    }
}

// -----------------------------------------------
// Process tracking
// -----------------------------------------------
static pid_t writers[NUM_DMAS];
static pid_t readers[NUM_DMAS];

// -----------------------------------------------
// is_running: check if a child process is still
// alive. Equivalent to process.poll() is not None.
// -----------------------------------------------
static int is_running(pid_t pid)
{
    if (pid <= 0) return 0;
    int status;
    pid_t r = waitpid(pid, &status, WNOHANG);
    if (r == 0)  return 1;  // still running
    return 0;               // exited or error
}

// -----------------------------------------------
// launch_writer: fork/exec dma_writer.
// Equivalent to Python's run_writer().
// Returns child PID or -1 on error.
// -----------------------------------------------
static pid_t launch_writer(int dma_id, const char *ddr_base, const char *axi_base)
{
    char dma_str[8];
    snprintf(dma_str, sizeof(dma_str), "%d", dma_id);

    pid_t pid = fork();
    if (pid < 0) { perror("fork(writer)"); return -1; }

    if (pid == 0) {
        // Child: exec dma_writer
        execl("./dma_writer_app", "./dma_writer_app",
              "--buffers",       "2",
              "--ddr_base_addr", ddr_base,
              "--axi_base_addr", axi_base,
              "--dma",           dma_str,
              (char *)NULL);
        perror("execl(dma_writer)");
        _exit(1);
    }

    return pid;
}

// -----------------------------------------------
// launch_reader: fork/exec ddr_sender (or other
// reader executable). Equivalent to run_reader().
// Returns child PID or -1 on error.
// -----------------------------------------------
static pid_t launch_reader(const char *exe, const char *dest_ip, int dest_port,
                            const char *ddr_base)
{
    char port_str[8];
    snprintf(port_str, sizeof(port_str), "%d", dest_port);

    pid_t pid = fork();
    if (pid < 0) { perror("fork(reader)"); return -1; }

    if (pid == 0) {
        execl(exe, exe,
              "--buffers",       "2",
              "--ddr_base_addr", ddr_base,
              "--dest_ip",       dest_ip,
              "--dest_port",     port_str,
              (char *)NULL);
        perror("execl(reader)");
        _exit(1);
    }

    return pid;
}

// -----------------------------------------------
// stop_process: SIGTERM → wait → SIGKILL if needed.
// Equivalent to Python's stop_process().
// -----------------------------------------------
static void stop_process(pid_t *pid_ptr, const char *name)
{
    pid_t pid = *pid_ptr;
    if (pid <= 0) return;

    if (kill(pid, SIGTERM) < 0) {
        if (errno != ESRCH) perror("kill(SIGTERM)");
        *pid_ptr = 0;
        return;
    }

    // Wait up to 3 seconds — equivalent to process.wait(timeout=3.0)
    for (int ms = 0; ms < 3000; ms += 50) {
        int status;
        if (waitpid(pid, &status, WNOHANG) == pid) {
            *pid_ptr = 0;
            return;
        }
        usleep(50000);
    }

    // Escalate to SIGKILL
    printf("%s: did not stop with SIGTERM, sending SIGKILL...\n", name);
    kill(pid, SIGKILL);
    waitpid(pid, NULL, 0);
    *pid_ptr = 0;
}

// -----------------------------------------------
// cmd_start: launch all writers and readers.
// Equivalent to handling b'1' in Python.
// -----------------------------------------------
static void cmd_start(void)
{
    printf("Command 1 received: launching all writers and readers.\n");

    for (int idx = 0; idx < NUM_DMAS; idx++) {
        const dma_config_t *p = &DMAS[idx];

        // Launch writer if not already running
        if (!is_running(writers[idx])) {
            writers[idx] = launch_writer(p->dma, p->ddr_base, p->axi_base);
            if (writers[idx] > 0)
                printf("Writer DMA%d launched (PID %d)\n", p->dma, (int)writers[idx]);
        }

        // Launch reader
        const char *exe = dma_reader_exe(p->dma);
        if (!is_running(readers[idx])) {
            readers[idx] = launch_reader(exe, HOST, p->port, p->ddr_base);
            if (readers[idx] > 0)
                printf("Reader %s DMA%d launched (PID %d)\n",
                       exe, p->dma, (int)readers[idx]);
        }
    }
}

// -----------------------------------------------
// cmd_stop: stop all writers and readers.
// Equivalent to handling b'0' in Python.
// -----------------------------------------------
static void cmd_stop(void)
{
    printf("Command 0 received: stopping all writers and readers.\n");

    for (int idx = 0; idx < NUM_DMAS; idx++) {
        char name[32];
        snprintf(name, sizeof(name), "Writer DMA%d", DMAS[idx].dma);
        stop_process(&writers[idx], name);
        snprintf(name, sizeof(name), "Reader DMA%d", DMAS[idx].dma);
        stop_process(&readers[idx], name);
    }
}

// -----------------------------------------------
// main
// -----------------------------------------------
int main(void)
{
    // Initialize PID arrays
    memset(writers, 0, sizeof(writers));
    memset(readers, 0, sizeof(readers));

    // Connect to PC control server
    int sock = socket(AF_INET, SOCK_STREAM, 0);
    if (sock < 0) { perror("socket"); return 1; }

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port   = htons(PORT_CONTROL);
    if (inet_pton(AF_INET, HOST, &addr.sin_addr) <= 0) {
        fprintf(stderr, "Invalid HOST address: %s\n", HOST);
        close(sock);
        return 1;
    }

    if (connect(sock, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        perror("connect");
        close(sock);
        return 1;
    }

    printf("Connected to PC. Waiting for commands...\n");

    // Command loop — each command is 1 byte ('0' or '1')
    while (1) {
        uint8_t cmd;
        ssize_t n = recv(sock, &cmd, 1, 0);
        if (n <= 0) {
            if (n == 0)
                printf("Connection closed by PC.\n");
            else
                perror("recv");
            break;
        }

        if (cmd == '1') {
            cmd_start();
        } else if (cmd == '0') {
            cmd_stop();
        } else if (cmd == 'q' || cmd == 'Q') {
            printf("Quit command received: stopping everything and disconnecting.\n");
            cmd_stop();
            break;
        } else {
            printf("Unknown command: 0x%02X, ignoring...\n", cmd);
        }
    }

    // Clean up on disconnect
    cmd_stop();
    close(sock);
    return 0;
}