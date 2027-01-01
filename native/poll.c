/* Measures filesystems on detached threads, so one that stopped answering (a dead NFS server)
   cannot hold up the caller or keep the program from exiting. */
#include "common.h"
#include <pthread.h>
#include <string.h>
#include <time.h>

enum { SLOTS = 64, PATH_ROOM = 1024, STALE_SECONDS = 3 };

typedef struct {
    char path[PATH_ROOM];
    uint64_t value[6];
    int running, answered, code;
    time_t started;
} slot_t;

static slot_t slots[SLOTS];
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;

static time_t now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec;
}

static void *measure(void *arg) {
    slot_t *s = arg;
    char path[PATH_ROOM];
    uint64_t value[6] = {0};
    pthread_mutex_lock(&lock);
    memcpy(path, s->path, sizeof path);
    pthread_mutex_unlock(&lock);
    int code = bld_fs_usage(path, value, 6);
    pthread_mutex_lock(&lock);
    memcpy(s->value, value, sizeof value);
    s->code = code;
    s->answered = 1;
    s->running = 0;
    pthread_mutex_unlock(&lock);
    return NULL;
}

int32_t bld_fs_poll(const char *path, uint64_t *out, uint64_t n) {
    if (n < 7 || strlen(path) >= PATH_ROOM) return -1;
    pthread_mutex_lock(&lock);
    slot_t *s = NULL, *spare = NULL;
    for (int i = 0; i < SLOTS && !s; i++) {
        if (!strcmp(slots[i].path, path)) s = &slots[i];
        else if (!spare && !slots[i].path[0]) spare = &slots[i];
    }
    /* All slots taken: reuse one whose thread is done. */
    for (int i = 0; i < SLOTS && !s && !spare; i++)
        if (!slots[i].running) spare = &slots[i];
    if (!s && spare) {
        memset(spare, 0, sizeof *spare);
        strcpy(spare->path, path);
        s = spare;
    }
    int32_t code = -2;
    if (s) {
        if (s->answered) code = s->code;
        memcpy(out, s->value, sizeof s->value);
        out[6] = s->running && now() - s->started >= STALE_SECONDS;
        if (!s->running) {
            pthread_t thread;
            pthread_attr_t attr;
            pthread_attr_init(&attr);
            pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
            pthread_attr_setstacksize(&attr, 256 * 1024);
            s->running = 1;
            s->started = now();
            if (pthread_create(&thread, &attr, measure, s)) s->running = 0;
            pthread_attr_destroy(&attr);
        }
    }
    pthread_mutex_unlock(&lock);
    return code;
}
