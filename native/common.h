/* The C surface bldstat calls. Everything else is Blood. */
#ifndef BLD_NATIVE_H
#define BLD_NATIVE_H
#include <stdint.h>

/* What bld_snapshot can describe. Each answer is /proc-style text, one record per line, so the
   parsers are the same kind of pure functions on both platforms. */
enum { BLD_MOUNTS, BLD_MEMORY, BLD_CPU, BLD_DISKS, BLD_NET, BLD_DEFAULT_IFACE, BLD_POWER, BLD_GPU };

/* Writes the text into buf and returns its full length, which is larger than cap when it did not
   fit, or -1 when this platform has no such source or reading it failed. */
int64_t bld_snapshot(int32_t kind, uint8_t *buf, uint64_t cap);

/* statvfs for the NUL-terminated path: {unit, blocks, free, available, inodes, free inodes}.
   Returns 0 or an errno. */
int32_t bld_fs_usage(const char *path, uint64_t *out, uint64_t n);

/* The last bld_fs_usage answer for path, taken on another thread, and starts the next one. out[6] is
   1 when the filesystem has stopped answering. Returns -2 until there is a first answer. */
int32_t bld_fs_poll(const char *path, uint64_t *out, uint64_t n);

/* Writes the mount point that holds path into buf, NUL-terminated. Returns 0 or an errno, or -1
   where the mount list answers this. */
int32_t bld_mount_point(const char *path, uint8_t *buf, uint64_t cap);

/* {virtual bytes, priority, nice, bytes read, bytes written, 1 if the I/O figures are known}.
   Priority and nice are signed values stored as two's complement. Returns 0 or -1. */
int32_t bld_proc_extra(int32_t pid, uint64_t *out, uint64_t n);

/* Sets pid's nice value. Returns 0 or an errno. */
int32_t bld_renice(int32_t pid, int32_t nice);

/* One line each: system, host name, release, machine, unix_time as a local date and time, and
   nanoseconds since the machine started, and an id that changes at every start (may be empty). Returns the length, or -1. */
int64_t bld_host(int64_t unix_time, uint8_t *buf, uint64_t cap);

/* Waits. Returns 1 when Ctrl-C ended the wait, now or during an earlier one. */
int32_t bld_pause(uint64_t ns);

/* Whether text matches the extended regular expression: 1 or 0, or -1 when it is not valid. */
int32_t bld_match(const char *pattern, const char *text);

/* Lets only the owner into the folder. Returns 0 or an errno. */
int32_t bld_make_private(const char *path);

/* The latest nvidia-smi answer, and starts the next one on another thread. Returns its length, or
   -1 before the first answer and where the program does not work. */
int64_t bld_nvidia_poll(uint8_t *buf, uint64_t cap);

/* {user ns, system ns, page faults, page-ins, threads, open files, policy}, on macOS. Returns 0 or -1. */
int32_t bld_proc_detail(int32_t pid, uint64_t *out, uint64_t n);

#endif
