/* Linux reads nearly everything from /proc and /sys in Blood. Only statvfs is here, because the
   layout of its struct differs between C libraries. */
#define _FILE_OFFSET_BITS 64
#include "common.h"
#include <errno.h>
#include <sys/resource.h>
#include <sys/statvfs.h>

int64_t bld_snapshot(int32_t kind, uint8_t *buf, uint64_t cap) {
    (void)kind; (void)buf; (void)cap;
    return -1;
}

int32_t bld_fs_usage(const char *path, uint64_t *out, uint64_t n) {
    struct statvfs s;
    if (n < 6) return EINVAL;
    while (statvfs(path, &s) != 0)
        if (errno != EINTR) return errno;
    out[0] = s.f_frsize ? s.f_frsize : s.f_bsize;
    out[1] = s.f_blocks;
    out[2] = s.f_bfree;
    out[3] = s.f_bavail;
    out[4] = s.f_files;
    out[5] = s.f_ffree;
    return 0;
}

int32_t bld_mount_point(const char *path, uint8_t *buf, uint64_t cap) {
    (void)path; (void)buf; (void)cap;
    return -1;
}

int32_t bld_proc_extra(int32_t pid, uint64_t *out, uint64_t n) {
    (void)pid; (void)out; (void)n;
    return -1;
}

int32_t bld_renice(int32_t pid, int32_t nice) {
    return setpriority(PRIO_PROCESS, (id_t)pid, nice) ? errno : 0;
}

int32_t bld_proc_detail(int32_t pid, uint64_t *out, uint64_t n) {
    (void)pid, (void)out, (void)n;
    return -1;
}
