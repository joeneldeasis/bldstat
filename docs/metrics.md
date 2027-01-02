# What the numbers mean

Rates come from two readings divided by the time that really passed between them. For the first reading, a device
that has just appeared, or a counter that went backwards, the rate is unknown and shows as `-`.

Sizes in meters use powers of 1024. Percentages of a process's CPU time are of one processor, so a program using two
fully shows 200%.

| Number | Linux | macOS |
|---|---|---|
| Processor use | `/proc/stat`: time not idle or waiting for a disk, over all time. Guest time is already in user time | Mach `host_processor_info` |
| Load, uptime | `/proc/loadavg`, `/proc/stat` | `sysctl` |
| Memory | `/proc/meminfo` | Mach `host_statistics64` |
| Disk space | `statvfs` on each entry of `/proc/self/mountinfo` | `statfs`, and the space each APFS volume uses |
| Disk reads and writes | `/proc/diskstats`, whole disks only, 512-byte sectors | IOKit block storage statistics |
| Network | `/proc/net/dev` | `sysctl` interface list |
| Processes | `/proc/PID/stat`, `status`, `io`, `cmdline` | `proc_pidinfo`, `sysctl` |
| Interrupts | `/proc/interrupts`, `/proc/softirqs`, `/proc/stat` | Not available |
| Battery | `/sys/class/power_supply` | IOKit power sources |
| Graphics processor | `/sys/class/drm` for AMD and Intel, `nvidia-smi` for NVIDIA | IOKit accelerator statistics |
| Pressure | `/proc/pressure/*` | Not available |
| Container limits | cgroup v2 `memory.max` and `cpu.max`, or their v1 equivalents | Not available |

## Memory

- **Used** is total minus available, as in current versions of `free`. htop subtracts caches differently, so its
  figure can differ a little.
- **Buff/cache** is buffers, page cache and reclaimable kernel memory.
- **Available** is what the Linux kernel says programs could still get without swapping. macOS gives no such number;
  bldstat adds free, speculative and inactive memory and calls it an estimate.

## Disks

- **Use%** is used / (used + available), rounded up, as `df` does. Space reserved for root counts as neither.
- **Busy** is the share of time a disk had work to do. A fast SSD can be 100% busy and still have room for more.
- In `bstat io`, **tps** is requests finished per second, **await** is the milliseconds a request took including its time
  queued, **aqu-sz** is the average number waiting or in progress, and **%util** is the busy share above.
- Loop, RAM, device-mapper and RAID devices are left out of the reads and writes, because the disks beneath them
  already count that traffic.
- Filesystems are measured in the background on the live screen. One that has not answered for 3 seconds shows
  "not responding" and holds nothing else up.
- The live screen leaves out the filesystems of containers (`overlay` and similar) and read-only packages such as snaps,
  because neither is a disk that can fill up. OrbStack's shared folder is only in the Disks view, since its space is on
  the Mac's own disk. `bstat disk` lists everything `df` does.

## Processors and processes

- `bstat cpu` shows guest time in its own columns and takes it out of `%usr` and `%nice`, so a row adds up to 100.
- `bstat proc` leaves guest time out of `%usr` but counts it in `%CPU`. **%wait** is time spent ready to run but waiting
  for a processor.
- A process that finished between two readings is not seen.

## Graphics processors and batteries

- The live screen's main line shows the busiest card and the first battery. The System tab lists all of them.
- Intel's Linux driver gives a clock speed but no use, so its use shows as `-`.
- `nvidia-smi` runs in the background, at most once every 3 seconds. If it stops answering, the card disappears after
  15 seconds rather than showing an old figure.
- Time left on a battery is the system's estimate on macOS. On Linux it is the charge divided by the present rate.

## Network

- Received and sent count from when the machine started, or from when the interface appeared.
- The interface on the main line is the one with the default route, unless you choose another.
- macOS gives other programs traffic counts rounded to about 1 KB, so a very low speed moves in steps. Its drops are
  the outgoing ones, as in `netstat -d`.

## Reports and traffic totals

- Reports work from two samples of the same counters as `sar` reads: `/proc/stat`, `meminfo`, `vmstat`, `diskstats`,
  `net/*`, `interrupts`, `pressure/*` and `/sys`. Averages are over the whole time shown, not the mean of the rows.
- Traffic is the growth of an interface's own counters between two recordings. The first recording of an interface
  counts nothing. After a restart or a reset, only what the counter shows since then is added.
- On 32-bit Linux a counter that went past 4 GiB is recognized as such.
- The **estimate** for a month extends the rate since the month, or the recording, began. It needs a day of counting.
- An hour or day belongs to the local time at which its samples were taken.

## Pressure

The share of the last 10 seconds during which at least one task waited for a processor, for memory or for a disk.
