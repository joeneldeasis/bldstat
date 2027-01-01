/* Keeps the latest output of nvidia-smi, run on a detached thread because it can take seconds. */
#include "common.h"
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <spawn.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

extern char **environ;
enum { ROOM = 4096, EVERY = 3, STALE = 15 };

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static char latest[ROOM];
static uint64_t latest_len;
static int running, absent, answered;
static time_t started, answered_at;

static time_t clock_now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec;
}

/* Runs the program without a shell. Returns bytes read, or -1 when it cannot run or fails. */
static int64_t capture(char *out, uint64_t cap) {
    char *args[] = {"nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total",
                    "--format=csv,noheader,nounits", NULL};
    int fd[2];
    if (pipe(fd)) return -1;
    fcntl(fd[0], F_SETFD, FD_CLOEXEC);
    fcntl(fd[1], F_SETFD, FD_CLOEXEC);
    posix_spawn_file_actions_t files;
    posix_spawn_file_actions_init(&files);
    posix_spawn_file_actions_addopen(&files, 0, "/dev/null", O_RDONLY, 0);
    posix_spawn_file_actions_adddup2(&files, fd[1], 1);
    posix_spawn_file_actions_addopen(&files, 2, "/dev/null", O_WRONLY, 0);
    /* A group of its own, so Ctrl-C on the terminal is not delivered to it. */
    posix_spawnattr_t attr;
    posix_spawnattr_init(&attr);
    posix_spawnattr_setflags(&attr, POSIX_SPAWN_SETPGROUP);
    posix_spawnattr_setpgroup(&attr, 0);
    pid_t pid;
    int failed = posix_spawnp(&pid, args[0], &files, &attr, args, environ);
    posix_spawn_file_actions_destroy(&files);
    posix_spawnattr_destroy(&attr);
    close(fd[1]);
    if (failed) {
        close(fd[0]);
        return -1;
    }
    uint64_t len = 0;
    char spill[512];
    for (;;) {
        ssize_t n = len < cap ? read(fd[0], out + len, cap - len) : read(fd[0], spill, sizeof spill);
        if (n <= 0) break;
        if (len < cap) len += (uint64_t)n;
    }
    close(fd[0]);
    int status = 0;
    if (waitpid(pid, &status, 0) != pid || !WIFEXITED(status) || WEXITSTATUS(status)) return -1;
    return (int64_t)len;
}

static void *work(void *arg) {
    (void)arg;
    char out[ROOM];
    int64_t n = capture(out, sizeof out);
    pthread_mutex_lock(&lock);
    if (n >= 0) {
        memcpy(latest, out, (size_t)n);
        latest_len = (uint64_t)n;
        answered = 1;
        answered_at = clock_now();
    } else {
        /* Not installed, or no driver: asking again each refresh would only waste time. */
        absent = 1;
        answered = 0;
    }
    running = 0;
    pthread_mutex_unlock(&lock);
    return NULL;
}

int64_t bld_nvidia_poll(uint8_t *buf, uint64_t cap) {
    int64_t n = -1;
    pthread_mutex_lock(&lock);
    time_t now = clock_now();
    /* An answer this old means the driver has stopped responding. */
    if (answered && now - answered_at <= STALE && latest_len <= cap) {
        memcpy(buf, latest, latest_len);
        n = (int64_t)latest_len;
    }
    if (!running && !absent && (!started || now - started >= EVERY)) {
        started = now;
        pthread_t thread;
        running = pthread_create(&thread, NULL, work, NULL) == 0;
        if (running) pthread_detach(thread);
    }
    pthread_mutex_unlock(&lock);
    return n;
}
