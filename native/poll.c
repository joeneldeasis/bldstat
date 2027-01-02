/* Measures filesystems on detached threads, so one that stopped answering (a dead NFS server)
   cannot hold up the caller or keep the program from exiting. */
#include "common.h"
#include <pthread.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

enum { STALE_SECONDS = 3, FORGET_SECONDS = 60 };

typedef struct entry {
    struct entry *next;
    uint64_t value[6];
    int running, answered, code;
    time_t started, asked;
    char path[];
} entry_t;

/* One entry for each filesystem asked about. An entry with a running thread is never freed, since
   the thread writes its answer there. */
static entry_t *entries;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;

static time_t now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec;
}

static void *measure(void *arg) {
    entry_t *e = arg;
    uint64_t value[6] = {0};
    int code = bld_fs_usage(e->path, value, 6); /* The path never changes, so it needs no lock. */
    pthread_mutex_lock(&lock);
    memcpy(e->value, value, sizeof value);
    e->code = code;
    e->answered = 1;
    e->running = 0;
    pthread_mutex_unlock(&lock);
    return NULL;
}

/* Finds path, and frees what nobody has asked about for a while, such as a drive that was removed. */
static entry_t *find(const char *path, time_t t) {
    entry_t *found = NULL;
    for (entry_t **at = &entries; *at;) {
        entry_t *e = *at;
        if (!strcmp(e->path, path)) found = e;
        else if (!e->running && t - e->asked > FORGET_SECONDS) {
            *at = e->next;
            free(e);
            continue;
        }
        at = &e->next;
    }
    return found;
}

int32_t bld_fs_poll(const char *path, uint64_t *out, uint64_t n) {
    if (n < 7) return -1;
    time_t t = now();
    pthread_mutex_lock(&lock);
    entry_t *e = find(path, t);
    if (!e) {
        size_t size = strlen(path) + 1;
        e = calloc(1, sizeof *e + size);
        if (!e) {
            pthread_mutex_unlock(&lock);
            return -1;
        }
        memcpy(e->path, path, size);
        e->next = entries;
        entries = e;
    }
    e->asked = t;
    int32_t code = e->answered ? e->code : -2;
    memcpy(out, e->value, sizeof e->value);
    out[6] = e->running && t - e->started >= STALE_SECONDS;
    if (!e->running) {
        pthread_t thread;
        pthread_attr_t attr;
        pthread_attr_init(&attr);
        pthread_attr_setdetachstate(&attr, PTHREAD_CREATE_DETACHED);
        pthread_attr_setstacksize(&attr, 256 * 1024);
        e->running = 1;
        e->started = t;
        if (pthread_create(&thread, &attr, measure, e)) e->running = 0;
        pthread_attr_destroy(&attr);
    }
    pthread_mutex_unlock(&lock);
    return code;
}
