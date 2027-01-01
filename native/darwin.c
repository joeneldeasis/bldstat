/* macOS figures that come from Mach, IOKit and routing sockets, written as /proc-style text. */
#include "common.h"
#include <CoreFoundation/CoreFoundation.h>
#include <IOKit/IOBSD.h>
#include <IOKit/IOKitLib.h>
#include <IOKit/ps/IOPSKeys.h>
#include <IOKit/ps/IOPowerSources.h>
#include <IOKit/storage/IOBlockStorageDriver.h>
#include <IOKit/storage/IOMedia.h>
#include <SystemConfiguration/SystemConfiguration.h>
#include <errno.h>
#include <libproc.h>
#include <mach/mach.h>
#include <mach/mach_time.h>
#include <net/if.h>
#include <net/if_dl.h>
#include <net/if_types.h>
#include <net/route.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/attr.h>
#include <sys/mount.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/sysctl.h>
#include <unistd.h>

typedef struct { uint8_t *buf; uint64_t cap, len; } out_t;

static void put(out_t *o, const char *s, size_t n) {
    for (size_t i = 0; i < n; i++, o->len++)
        if (o->len < o->cap) o->buf[o->len] = (uint8_t)s[i];
}

static void putf(out_t *o, const char *fmt, ...) __attribute__((format(printf, 2, 3)));
static void putf(out_t *o, const char *fmt, ...) {
    char line[512];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(line, sizeof line, fmt, ap);
    va_end(ap);
    if (n > 0) put(o, line, (size_t)n < sizeof line ? (size_t)n : sizeof line - 1);
}

/* Octal-escapes blanks and backslashes, as /proc/self/mountinfo does. */
static void put_escaped(out_t *o, const char *s) {
    for (; *s; s++) {
        if (*s == ' ' || *s == '\t' || *s == '\n' || *s == '\\') putf(o, "\\%03o", (unsigned char)*s);
        else put(o, s, 1);
    }
}

/* device source target type local */
static int mounts(out_t *o) {
    int n = getfsstat(NULL, 0, MNT_NOWAIT);
    if (n < 0) return -1;
    size_t room = (size_t)n + 16;
    struct statfs *fs = calloc(room, sizeof *fs);
    if (!fs) return -1;
    n = getfsstat(fs, (int)(room * sizeof *fs), MNT_NOWAIT);
    for (int i = 0; i < n; i++) {
        putf(o, "%u ", (uint32_t)fs[i].f_fsid.val[0]);
        put_escaped(o, fs[i].f_mntfromname);
        put(o, " ", 1);
        put_escaped(o, fs[i].f_mntonname);
        putf(o, " %s %d\n", fs[i].f_fstypename, (fs[i].f_flags & MNT_LOCAL) != 0);
    }
    free(fs);
    return n < 0 ? -1 : 0;
}

static int memory(out_t *o) {
    uint64_t total = 0;
    size_t len = sizeof total;
    if (sysctlbyname("hw.memsize", &total, &len, NULL, 0)) return -1;
    vm_statistics64_data_t vm;
    mach_msg_type_number_t count = HOST_VM_INFO64_COUNT;
    mach_port_t host = mach_host_self();
    kern_return_t kr = host_statistics64(host, HOST_VM_INFO64, (host_info64_t)&vm, &count);
    mach_port_deallocate(mach_task_self(), host);
    if (kr != KERN_SUCCESS) return -1;
    uint64_t k = vm_kernel_page_size / 1024;
    uint64_t idle = vm.free_count > vm.speculative_count ? vm.free_count - vm.speculative_count : 0;
    putf(o, "MemTotal: %llu kB\nMemFree: %llu kB\n", total / 1024, idle * k);
    putf(o, "Active: %llu kB\nInactive: %llu kB\n", vm.active_count * k, vm.inactive_count * k);
    putf(o, "Speculative: %llu kB\nPurgeable: %llu kB\n", vm.speculative_count * k, vm.purgeable_count * k);
    putf(o, "FileBacked: %llu kB\nWired: %llu kB\n", vm.external_page_count * k, vm.wire_count * k);
    putf(o, "Compressed: %llu kB\n", vm.compressor_page_count * k);
    struct xsw_usage sw;
    len = sizeof sw;
    if (!sysctlbyname("vm.swapusage", &sw, &len, NULL, 0))
        putf(o, "SwapTotal: %llu kB\nSwapFree: %llu kB\n", sw.xsu_total / 1024, sw.xsu_avail / 1024);
    return 0;
}

/* cpuN user nice system idle, as in /proc/stat */
static int cpu(out_t *o) {
    natural_t cores = 0;
    processor_info_array_t info;
    mach_msg_type_number_t len = 0;
    mach_port_t host = mach_host_self();
    kern_return_t kr = host_processor_info(host, PROCESSOR_CPU_LOAD_INFO, &cores, &info, &len);
    mach_port_deallocate(mach_task_self(), host);
    if (kr != KERN_SUCCESS) return -1;
    for (natural_t i = 0; i < cores; i++) {
        uint32_t *t = (uint32_t *)info + i * CPU_STATE_MAX;
        putf(o, "cpu%u %u %u %u %u\n", i, t[CPU_STATE_USER], t[CPU_STATE_NICE], t[CPU_STATE_SYSTEM], t[CPU_STATE_IDLE]);
    }
    vm_deallocate(mach_task_self(), (vm_address_t)info, len * sizeof(*info));
    return 0;
}

static uint64_t number(CFDictionaryRef d, CFStringRef key) {
    int64_t v = 0;
    CFTypeRef n = CFDictionaryGetValue(d, key);
    if (n && CFGetTypeID(n) == CFNumberGetTypeID()) CFNumberGetValue(n, kCFNumberSInt64Type, &v);
    return (uint64_t)v;
}

/* name reads bytes-read writes bytes-written read-ns write-ns */
static int disks(out_t *o) {
    io_iterator_t it;
    if (IOServiceGetMatchingServices(kIOMainPortDefault, IOServiceMatching(kIOBlockStorageDriverClass), &it)) return -1;
    io_registry_entry_t drive;
    while ((drive = IOIteratorNext(it))) {
        char name[64] = "";
        io_registry_entry_t media;
        if (!IORegistryEntryGetChildEntry(drive, kIOServicePlane, &media)) {
            CFTypeRef bsd = IORegistryEntryCreateCFProperty(media, CFSTR(kIOBSDNameKey), kCFAllocatorDefault, 0);
            if (bsd) {
                if (CFGetTypeID(bsd) == CFStringGetTypeID()) CFStringGetCString(bsd, name, sizeof name, kCFStringEncodingUTF8);
                CFRelease(bsd);
            }
            IOObjectRelease(media);
        }
        CFTypeRef s = IORegistryEntryCreateCFProperty(drive, CFSTR(kIOBlockStorageDriverStatisticsKey), kCFAllocatorDefault, 0);
        IOObjectRelease(drive);
        if (!s) continue;
        if (name[0] && CFGetTypeID(s) == CFDictionaryGetTypeID()) {
            putf(o, "%s %llu %llu %llu %llu %llu %llu\n", name,
                 number(s, CFSTR(kIOBlockStorageDriverStatisticsReadsKey)),
                 number(s, CFSTR(kIOBlockStorageDriverStatisticsBytesReadKey)),
                 number(s, CFSTR(kIOBlockStorageDriverStatisticsWritesKey)),
                 number(s, CFSTR(kIOBlockStorageDriverStatisticsBytesWrittenKey)),
                 number(s, CFSTR(kIOBlockStorageDriverStatisticsTotalReadTimeKey)),
                 number(s, CFSTR(kIOBlockStorageDriverStatisticsTotalWriteTimeKey)));
        }
        CFRelease(s);
    }
    IOObjectRelease(it);
    return 0;
}

/* name rx-bytes rx-packets rx-errors rx-drops tx-bytes tx-packets tx-errors tx-drops physical
   Drops are those netstat reports, on the way out; virtual interfaces leave junk in ifi_iqdrops. */
static int net(out_t *o) {
    int mib[6] = {CTL_NET, PF_ROUTE, 0, 0, NET_RT_IFLIST2, 0};
    size_t len = 0;
    char *buf = NULL;
    for (int tries = 0; tries < 4; tries++) {
        if (sysctl(mib, 6, NULL, &len, NULL, 0)) { free(buf); return -1; }
        len += 4096;
        char *bigger = realloc(buf, len);
        if (!bigger) { free(buf); return -1; }
        buf = bigger;
        if (!sysctl(mib, 6, buf, &len, NULL, 0)) break;
        if (errno != ENOMEM || tries == 3) { free(buf); return -1; }
    }
    for (char *p = buf; p + sizeof(struct if_msghdr) <= buf + len;) {
        struct if_msghdr h;
        memcpy(&h, p, sizeof h);
        if (h.ifm_msglen == 0 || h.ifm_msglen > buf + len - p) break;
        char *record = p;
        p += h.ifm_msglen;
        if (h.ifm_type != RTM_IFINFO2 || h.ifm_msglen < sizeof(struct if_msghdr2)) continue;
        struct if_msghdr2 m;
        memcpy(&m, record, sizeof m);
        char name[IF_NAMESIZE];
        if (!if_indextoname(m.ifm_index, name)) continue;
        struct if_data64 *d = &m.ifm_data;
        putf(o, "%s %llu %llu %llu %llu %llu %llu %llu %llu %d\n", name, d->ifi_ibytes, d->ifi_ipackets,
             d->ifi_ierrors, (uint64_t)0, d->ifi_obytes, d->ifi_opackets, d->ifi_oerrors, (uint64_t)m.ifm_snd_drops,
             d->ifi_type == IFT_ETHER && !strncmp(name, "en", 2));
    }
    free(buf);
    return 0;
}

static int default_iface(out_t *o) {
    int found = -1;
    CFTypeRef v = NULL;
    SCDynamicStoreRef store = SCDynamicStoreCreate(NULL, CFSTR("bldstat"), NULL, NULL);
    if (!store) return -1;
    v = SCDynamicStoreCopyValue(store, CFSTR("State:/Network/Global/IPv4"));
    if (!v) v = SCDynamicStoreCopyValue(store, CFSTR("State:/Network/Global/IPv6"));
    if (v && CFGetTypeID(v) == CFDictionaryGetTypeID()) {
        CFTypeRef name = CFDictionaryGetValue(v, CFSTR("PrimaryInterface"));
        char text[64];
        if (name && CFGetTypeID(name) == CFStringGetTypeID() && CFStringGetCString(name, text, sizeof text, kCFStringEncodingUTF8)) {
            putf(o, "%s\n", text);
            found = 0;
        }
    }
    if (v) CFRelease(v);
    CFRelease(store);
    return found;
}

/* percent state(charging, full, discharging) minutes-left, or - for minutes not known yet */
static int power(out_t *o) {
    int found = -1;
    CFTypeRef info = IOPSCopyPowerSourcesInfo();
    if (!info) return -1;
    CFArrayRef list = IOPSCopyPowerSourcesList(info);
    for (CFIndex i = 0; list && i < CFArrayGetCount(list) && found; i++) {
        CFDictionaryRef d = IOPSGetPowerSourceDescription(info, CFArrayGetValueAtIndex(list, i));
        if (!d) continue;
        CFTypeRef type = CFDictionaryGetValue(d, CFSTR(kIOPSTypeKey));
        if (!type || !CFEqual(type, CFSTR(kIOPSInternalBatteryType))) continue;
        uint64_t now = number(d, CFSTR(kIOPSCurrentCapacityKey)), max = number(d, CFSTR(kIOPSMaxCapacityKey));
        if (!max) continue;
        CFTypeRef charging = CFDictionaryGetValue(d, CFSTR(kIOPSIsChargingKey));
        CFTypeRef source = CFDictionaryGetValue(d, CFSTR(kIOPSPowerSourceStateKey));
        int fills = charging && CFEqual(charging, kCFBooleanTrue);
        int plugged = source && CFEqual(source, CFSTR(kIOPSACPowerValue));
        int64_t minutes = (int64_t)number(d, fills ? CFSTR(kIOPSTimeToFullChargeKey) : CFSTR(kIOPSTimeToEmptyKey));
        putf(o, "%llu %s ", now * 100 / max, fills ? "charging" : plugged ? "plugged" : "discharging");
        if (minutes > 0 && (fills || !plugged)) putf(o, "%lld\n", minutes); else putf(o, "-\n");
        found = 0;
    }
    if (list) CFRelease(list);
    CFRelease(info);
    return found;
}

/* busy-percent memory-bytes name, or - for what the driver does not say */
static int gpu(out_t *o) {
    io_iterator_t it;
    if (IOServiceGetMatchingServices(kIOMainPortDefault, IOServiceMatching("IOAccelerator"), &it)) return -1;
    io_registry_entry_t card;
    while ((card = IOIteratorNext(it))) {
        char name[128] = "GPU";
        CFTypeRef model = IORegistryEntrySearchCFProperty(card, kIOServicePlane, CFSTR("model"), kCFAllocatorDefault,
                                                          kIORegistryIterateRecursively | kIORegistryIterateParents);
        if (model && CFGetTypeID(model) == CFStringGetTypeID()) CFStringGetCString(model, name, sizeof name, kCFStringEncodingUTF8);
        if (model && CFGetTypeID(model) == CFDataGetTypeID()) {
            size_t n = (size_t)CFDataGetLength(model);
            if (n >= sizeof name) n = sizeof name - 1;
            memcpy(name, CFDataGetBytePtr(model), n);
            name[n] = 0;
        }
        CFTypeRef s = IORegistryEntryCreateCFProperty(card, CFSTR("PerformanceStatistics"), kCFAllocatorDefault, 0);
        IOObjectRelease(card);
        if (model) CFRelease(model);
        if (!s) continue;
        if (CFGetTypeID(s) == CFDictionaryGetTypeID()) {
            CFStringRef busy = CFSTR("Device Utilization %"), memory = CFSTR("In use system memory");
            if (CFDictionaryContainsKey(s, busy)) putf(o, "%llu ", number(s, busy)); else putf(o, "- ");
            if (CFDictionaryContainsKey(s, memory)) putf(o, "%llu ", number(s, memory)); else putf(o, "- ");
            putf(o, "%s\n", name);
        }
        CFRelease(s);
    }
    IOObjectRelease(it);
    return 0;
}

int64_t bld_snapshot(int32_t kind, uint8_t *buf, uint64_t cap) {
    out_t o = {buf, cap, 0};
    int rc = -1;
    switch (kind) {
    case BLD_MOUNTS: rc = mounts(&o); break;
    case BLD_MEMORY: rc = memory(&o); break;
    case BLD_CPU: rc = cpu(&o); break;
    case BLD_DISKS: rc = disks(&o); break;
    case BLD_NET: rc = net(&o); break;
    case BLD_DEFAULT_IFACE: rc = default_iface(&o); break;
    case BLD_POWER: rc = power(&o); break;
    case BLD_GPU: rc = gpu(&o); break;
    }
    return rc ? -1 : (int64_t)o.len;
}

/* The bytes one volume uses itself. APFS volumes share a pool, whose free space alone would make
   every volume look as full as all of them together. */
static int volume_used(const char *mount, uint64_t *used) {
    struct attrlist want = {.bitmapcount = ATTR_BIT_MAP_COUNT, .volattr = ATTR_VOL_INFO | ATTR_VOL_SPACEUSED};
    struct { uint32_t length; off_t used; } __attribute__((aligned(4), packed)) got;
    if (getattrlist(mount, &want, &got, sizeof got, 0) || got.length != sizeof got || got.used < 0) return -1;
    *used = (uint64_t)got.used;
    return 0;
}

int32_t bld_mount_point(const char *path, uint8_t *buf, uint64_t cap) {
    struct statfs s;
    if (statfs(path, &s) != 0) return errno;
    size_t n = strlen(s.f_mntonname) + 1;
    if (n > cap) return ENAMETOOLONG;
    memcpy(buf, s.f_mntonname, n);
    return 0;
}

/* statfs, not statvfs: macOS statvfs keeps block counts in 32 bits. */
int32_t bld_fs_usage(const char *path, uint64_t *out, uint64_t n) {
    struct statfs s;
    if (n < 6) return EINVAL;
    while (statfs(path, &s) != 0)
        if (errno != EINTR) return errno;
    out[0] = s.f_bsize;
    out[1] = s.f_blocks;
    out[2] = s.f_bfree;
    uint64_t used;
    if (s.f_bsize && !strcmp(s.f_fstypename, "apfs") && !volume_used(s.f_mntonname, &used)) {
        uint64_t blocks = used / s.f_bsize;
        out[2] = blocks < s.f_blocks ? s.f_blocks - blocks : 0;
    }
    out[3] = s.f_bavail;
    out[4] = s.f_files;
    out[5] = s.f_ffree;
    return 0;
}

int32_t bld_proc_extra(int32_t pid, uint64_t *out, uint64_t n) {
    struct proc_taskallinfo t;
    if (n < 6) return -1;
    if (proc_pidinfo(pid, PROC_PIDTASKALLINFO, 0, &t, sizeof t) != (int)sizeof t) return -1;
    out[0] = t.ptinfo.pti_virtual_size;
    out[1] = (uint64_t)(int64_t)t.ptinfo.pti_priority;
    out[2] = (uint64_t)(int64_t)t.pbsd.pbi_nice;
    struct rusage_info_v2 r;
    out[5] = proc_pid_rusage(pid, RUSAGE_INFO_V2, (rusage_info_t *)&r) == 0;
    out[3] = out[5] ? r.ri_diskio_bytesread : 0;
    out[4] = out[5] ? r.ri_diskio_byteswritten : 0;
    return 0;
}

/* Mach counts process time in ticks that are not nanoseconds on Apple silicon. */
static uint64_t ticks_ns(uint64_t t) {
    static mach_timebase_info_data_t base;
    if (!base.denom) mach_timebase_info(&base);
    return (uint64_t)((__uint128_t)t * base.numer / base.denom);
}

int32_t bld_proc_detail(int32_t pid, uint64_t *out, uint64_t n) {
    struct proc_taskinfo t;
    if (n < 7) return -1;
    if (proc_pidinfo(pid, PROC_PIDTASKINFO, 0, &t, sizeof t) != (int)sizeof t) return -1;
    out[0] = ticks_ns(t.pti_total_user);
    out[1] = ticks_ns(t.pti_total_system);
    out[2] = (uint64_t)(uint32_t)t.pti_faults;
    out[3] = (uint64_t)(uint32_t)t.pti_pageins;
    out[4] = (uint64_t)t.pti_threadnum;
    out[5] = 0;
    /* The first call only estimates the size, so the list itself has to be read to be counted. */
    int room = proc_pidinfo(pid, PROC_PIDLISTFDS, 0, NULL, 0);
    struct proc_fdinfo *list = room > 0 ? malloc((size_t)room) : NULL;
    if (list) {
        int got = proc_pidinfo(pid, PROC_PIDLISTFDS, 0, list, room);
        out[5] = got > 0 ? (uint64_t)got / sizeof *list : 0;
        free(list);
    }
    out[6] = (uint64_t)t.pti_policy;
    return 0;
}

int32_t bld_renice(int32_t pid, int32_t nice) {
    return setpriority(PRIO_PROCESS, (id_t)pid, nice) ? errno : 0;
}
