/* Who this machine is, and a pause that Ctrl-C can end. The same on both platforms. */
#include "common.h"
#include <errno.h>
#include <regex.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/utsname.h>
#ifdef __APPLE__
#include <sys/sysctl.h>
#endif
#include <time.h>

static void boot_id(char *out, size_t cap) {
    out[0] = 0;
#ifdef __APPLE__
    size_t len = cap;
    if (sysctlbyname("kern.bootsessionuuid", out, &len, NULL, 0)) out[0] = 0;
#else
    FILE *f = fopen("/proc/sys/kernel/random/boot_id", "r");
    if (!f) return;
    if (!fgets(out, (int)cap, f)) out[0] = 0;
    fclose(f);
#endif
    out[strcspn(out, "\n")] = 0;
}

int64_t bld_host(int64_t unix_time, uint8_t *buf, uint64_t cap) {
    struct utsname u;
    struct tm t;
    time_t when = (time_t)unix_time;
    if (uname(&u) || !localtime_r(&when, &t)) return -1;
    char date[16], clock[16];
    strftime(date, sizeof date, "%m/%d/%y", &t);
    strftime(clock, sizeof clock, "%H:%M:%S", &t);
#ifdef __APPLE__
    clockid_t since_start = CLOCK_MONOTONIC_RAW;
#else
    clockid_t since_start = CLOCK_BOOTTIME;
#endif
    struct timespec up;
    if (clock_gettime(since_start, &up)) return -1;
    char boot[64];
    boot_id(boot, sizeof boot);
    int n = snprintf((char *)buf, cap, "%s\n%s\n%s\n%s\n%s\n%s\n%llu\n%s\n", u.sysname, u.nodename, u.release, u.machine, date, clock,
                     (unsigned long long)up.tv_sec * 1000000000u + (unsigned long long)up.tv_nsec, boot);
    return n < 0 || (uint64_t)n >= cap ? -1 : n;
}

int32_t bld_make_private(const char *path) { return chmod(path, 0700) ? errno : 0; }

static volatile sig_atomic_t interrupted;
static void on_interrupt(int sig) { (void)sig; interrupted = 1; }

static uint64_t monotonic_ns(void) {
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (uint64_t)now.tv_sec * 1000000000u + (uint64_t)now.tv_nsec;
}

int32_t bld_match(const char *pattern, const char *text) {
    /* macOS refuses an empty pattern, which elsewhere matches everything. */
    if (!*pattern) return 1;
    regex_t r;
    if (regcomp(&r, pattern, REG_EXTENDED | REG_NOSUB)) return -1;
    int found = regexec(&r, text, 0, NULL, 0) == 0;
    regfree(&r);
    return found;
}

int32_t bld_pause(uint64_t ns) {
    uint64_t until = monotonic_ns() + ns;
    static int ready;
    if (!ready) {
        struct sigaction a;
        memset(&a, 0, sizeof a);
        a.sa_handler = on_interrupt;
        sigaction(SIGINT, &a, NULL);
        ready = 1;
    }
    while (!interrupted) {
        uint64_t at = monotonic_ns();
        if (at >= until) return 0;
        /* Short naps, so an interrupt that lands between the check and the sleep is soon seen. */
        uint64_t left = until - at;
        struct timespec nap = {0, (long)(left < 200000000u ? left : 200000000u)};
        nanosleep(&nap, NULL);
    }
    return 1;
}
