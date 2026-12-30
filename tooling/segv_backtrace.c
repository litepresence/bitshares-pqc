/*
 * segv_backtrace.c — LD_PRELOAD crash-backtrace diagnostic for chain_test.
 *
 * Installs SIGSEGV/SIGBUS/SIGFPE/SIGILL handlers that dump a raw backtrace
 * plus the executable's load-bias hint (from /proc/self/maps) before
 * re-raising the signal with the default disposition.
 *
 * Build:
 *   gcc -shared -fPIC -O1 -o /workspace/tooling/segv_backtrace.so \
 *       /workspace/tooling/segv_backtrace.c -ldl
 *
 * Use (Boost.Test must not replace the handlers, so pass its option):
 *   LD_PRELOAD=/workspace/tooling/segv_backtrace.so \
 *   ./_build/tests/chain_test --run_test=<suite> --catch_system_errors=no
 *
 * Symbolize offline with /workspace/tooling/symbolize_backtrace.py (PIE
 * addresses: static_addr = frame_addr - load_base from the maps line).
 */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <execinfo.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static void crash_handler(int sig, siginfo_t* si, void* uc)
{
    (void)uc;
    void* frames[64];
    int n = backtrace(frames, 64);

    fprintf(stderr, "\n=== segv_backtrace: sig=%d fault_addr=%p ===\n", sig,
            si ? si->si_addr : NULL);

    /* Load-bias hint: first mapping of the main executable (PIE base). */
    FILE* maps = fopen("/proc/self/maps", "r");
    if (maps) {
        char line[1024];
        while (fgets(line, sizeof(line), maps)) {
            if (strstr(line, "chain_test")) {
                fprintf(stderr, "maps_line: %s", line);
                break; /* first mapping only */
            }
        }
        fclose(maps);
    }

    fprintf(stderr, "raw_frames:\n");
    for (int i =0; i < n; i++) fprintf(stderr, "  [%d] %p\n", i, frames[i]);

    fprintf(stderr, "dyn_symbols:\n");
    backtrace_symbols_fd(frames, n, STDERR_FILENO);

    fprintf(stderr, "=== end segv_backtrace ===\n");
    fflush(stderr);

    /* Restore default disposition and re-raise so the process dies normally
     * (core dump etc.) and exit code reflects the signal. */
    signal(sig, SIG_DFL);
    raise(sig);
}

__attribute__((constructor)) static void segv_backtrace_install(void)
{
    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));
    sa.sa_sigaction = crash_handler;
    sa.sa_flags = SA_SIGINFO | SA_NODEFER;
    sigaction(SIGSEGV, &sa, NULL);
    sigaction(SIGBUS, &sa, NULL);
    sigaction(SIGFPE, &sa, NULL);
    sigaction(SIGILL, &sa, NULL);
    fprintf(stderr, "[segv_backtrace] handlers installed (pid %d)\n",
            (int)getpid());
    fflush(stderr);
}
