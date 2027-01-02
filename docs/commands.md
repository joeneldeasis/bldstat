# Commands

`bstat` and `bldstat` are the same program. `--help` works after every command.

Exit status: **0** fine, **1** something could not be read, **2** wrong usage, **3** over a `--warn` limit.

## `bstat`: the live screen

![The live screen: processor, memory, disk and network meters above a list of processes](screen.svg)

| Option | Meaning |
|---|---|
| `--once` | Print one snapshot and exit. This also happens when the output is piped |
| `--json` | Print one snapshot as JSON |
| `--top N` | In a snapshot, list only the N busiest processes |
| `--interval SECONDS` | Time between refreshes, from 0.1 to 3600 |
| `--config FILE` | Use this settings file |
| `--version` | Show the version |

### Layout

In a window of at least 80 columns and about 20 rows, the top of the screen is a set of panels:

| Panel | Shows |
|---|---|
| Top bar | Load, uptime, tasks and, with room, threads and time spent waiting. The battery is at the right, named `Charging` while it charges and `Battery` otherwise |
| CPU | A meter for each processor. When there are too many, one for all and a mark for each |
| Memory and storage | Memory, swap, the main disks, graphics card and container limits, whichever the machine has |
| Network | The followed interface's speeds and their past, and its traffic today and this month, or since boot when none is recorded |
| Disk | The disk that has moved the most since the screen opened: its speeds and their past, and how busy it is (Linux) |

Meters look like those of `htop`, with the figure inside, and go from green through orange to red as they fill. The battery is green above 40%, orange down to 21% and red
below that, and always green while charging. Smaller windows show the same subjects as plain lines. At least seven
processes stay in view under the panels.

Frames and graphs need a UTF-8 terminal. When the locale (`LC_ALL`, `LC_CTYPE` or `LANG`) is not UTF-8, or none is
set, and on the Linux text console, the screen uses plain keyboard characters: `+--+` for frames and `_ . : |` for
graphs. If your terminal's font lacks some characters, set `ascii = true` in the [settings file](#settings).

### Keys

| Key | Does |
|---|---|
| `Tab`, `1` to `4` | Next view, or choose Processes, Disks, Network or System |
| Arrows, `PgUp`, `PgDn`, `Home`, `End` | Move |
| `F3` or `/` | Search; `F3` again finds the next match |
| `F4` or `\` | Filter by name or command; `Esc` clears it |
| `F5` or `t` | Show processes as a tree |
| `F6` or `>` | Choose what to sort by |
| `P` `M` `T` `N` | Sort by CPU, memory, time or PID; again to reverse |
| `I` | Reverse the order |
| `u` | Show one user's processes |
| `H`, `K` | Show threads (Linux), show kernel threads |
| `F7`, `F8` or `[`, `]` | Raise or lower a process's priority |
| `F9` or `x` | Send a signal, chosen from a menu |
| `n` | Follow the next network interface |
| `c` | In a container, switch between its own memory and the host's |
| `F1` or `?` | Help |
| `F10` or `q` | Quit |

Unlike htop, `k` moves up, as in vi, so kill is `F9` or `x`. Raising a priority usually needs root. Before it
signals or renices a process, bldstat checks that the PID still belongs to the process you picked.

## `bstat disk`: disk space

Name files or folders to see only their filesystems. Also answers to `bstat df`.

| Option | Meaning |
|---|---|
| `-a`, `--all` | Include filesystems with no space of their own, and repeats |
| `-h`, `--human-readable` | Sizes like 1.5G, in powers of 1024 |
| `-H`, `--si` | Sizes like 1.5G, in powers of 1000 |
| `-k`, `--kib` | Count in 1024-byte blocks, the default |
| `-B`, `--block-size SIZE` | Count in blocks of SIZE, such as `1M`, `MB` or `4096` |
| `-i`, `--inodes` | Show inodes instead of space |
| `-l`, `--local` | Only local filesystems |
| `-P`, `--portability` | POSIX headings |
| `-t`, `--type TYPE` | Only this type; may be repeated |
| `-x`, `--exclude-type TYPE` | Leave out this type; may be repeated |
| `-T`, `--print-type` | Show each filesystem's type |
| `--total` | Add a line with the totals |
| `--output[=FIELDS]` | Choose columns: `source`, `fstype`, `itotal`, `iused`, `iavail`, `ipcent`, `size`, `used`, `avail`, `pcent`, `file`, `target` |
| `--warn PCT` | Exit with status 3 when any filesystem is more than PCT percent full |
| `--json` | Print JSON, with sizes in bytes |

## `bstat mem`: memory and swap

Also answers to `bstat free`.

| Option | Meaning |
|---|---|
| `-b`, `-k`, `-m`, `-g` (`--bytes`, `--kibi`, `--mebi`, `--gibi`), `--tebi`, `--pebi` | Count in powers of 1024 |
| `--kilo`, `--mega`, `--giga`, `--tera`, `--peta` | Count in powers of 1000 |
| `-h`, `--human` | Sizes like 1.5Gi |
| `--si` | Use powers of 1000 instead of 1024 |
| `-l`, `--lohi` | Show low and high memory |
| `-L`, `--line` | Print one line |
| `-t`, `--total` | Add a line with RAM and swap together |
| `-v`, `--committed` | Show memory promised to programs |
| `-w`, `--wide` | Show buffers and cache separately |
| `-s`, `--seconds SECONDS` | Repeat every SECONDS |
| `-c`, `--count COUNT` | Stop after COUNT reports |
| `--container` | Inside a container, show its own limits instead of the host's memory |
| `--warn PCT` | Exit with status 3 when more than PCT percent of memory is used |
| `--scroll` | On a terminal, print each report below the last instead of in its place |
| `--json` | Print JSON, in bytes |

## Intervals

`io`, `cpu` and `proc` take an interval in seconds and a count, as in `bstat io -x 1 5`. An interval alone repeats until
Ctrl-C. Without one, they print a single report covering the time since the machine started; for `proc`, that is
each process's use averaged over that whole time. `cpu` and `proc` end with averages.

On a terminal, each report takes the place of the last one; averages still follow at the end. This also goes for
`bstat mem -s`, `bstat net -l`, `bstat net --shares` and the [reports over time](#reports-over-time). A report too tall
for the window is cut, and its last line says how much is missing; `proc` keeps the busiest processes. Add `--scroll` to
print every report below the last, as the original tools do. Output sent to a pipe or a file always has every report.

## `bstat io`: disk activity

Also answers to `bstat iostat`.

| Option | Meaning |
|---|---|
| `-c`, `--cpu` | Only processor use |
| `-d`, `--disk` | Only disks |
| `-x`, `--extended` | Add request sizes, waiting times and %util, which can reach 100% on an SSD with speed to spare |
| `-s`, `--short` | Fewer, narrower columns |
| `-p`, `--partitions DISKS` | Also show partitions, of every disk or of those listed (DISK,DISK or ALL) |
| `-k`, `--kibi` | Count in kibibytes (the default) |
| `-m`, `--mebi` | Count in mebibytes |
| `-h`, `--readable` | Same as --human --pretty |
| `--human` | Sizes like 1.5M |
| `--pretty` | Put the disk's name last |
| `--dec N` | Decimal places: 0, 1 or 2 |
| `-N`, `--names` | Show the names of device-mapper volumes |
| `-t`, `--time` | Print the time of each report |
| `-y`, `--skip-first` | Skip the report that covers the time since the start |
| `-z`, `--active` | Leave out disks that did nothing |
| `--scroll` | On a terminal, print each report below the last instead of in its place |
| `-o`, `--output FORMAT` | Output format: JSON |
| `--json` | Print JSON, same as -o JSON |

Name disks to see only those, as in `bstat io sda 1`. With an interval, the first report still covers the time since
the start unless you add `-y`.

## `bstat cpu`: use per processor

Also answers to `bstat mpstat`.

| Option | Meaning |
|---|---|
| `-P`, `--processors LIST` | Processors to show, such as 0,2-4 or ALL; "all" alone is their average |
| `-u`, `--use` | Show use (the default, unless -I is given) |
| `-I`, `--interrupts KIND` | Show interrupts a second: SUM, CPU (each one), SCPU (software ones) or ALL |
| `-n`, `--nodes` | Show use for each NUMA node |
| `-N`, `--node-list LIST` | NUMA nodes to show, such as 0,1 or ALL |
| `-T`, `--topology` | Show which core, socket and node each processor is on |
| `-A`, `--all` | Everything: -n -u -I ALL -P ALL |
| `--dec N` | Decimal places: 0, 1 or 2 |
| `--scroll` | On a terminal, print each report below the last instead of in its place |
| `-o`, `--output FORMAT` | Output format: JSON |
| `--json` | Print JSON, same as -o JSON |

Interrupts, NUMA nodes and topology are Linux only.

## `bstat proc`: use per process

Also answers to `bstat pidstat`. Options can be combined; each adds a table, or more columns with `-h`.

| Option | Meaning |
|---|---|
| `-u`, `--use` | Processor time (the default) |
| `-r`, `--memory` | Memory and page faults |
| `-s`, `--stack` | Stack size |
| `-d`, `--disk` | Disk reads and writes |
| `-w`, `--switches` | Switches between processes |
| `-v`, `--files` | Threads and open files |
| `-R`, `--realtime` | Scheduling policy and realtime priority |
| `-p`, `--pid LIST` | Processes to show: numbers such as 1,200, SELF or ALL |
| `-C`, `--command PATTERN` | Only commands whose name matches this regular expression |
| `-G`, `--process PATTERN` | Only processes whose name matches, with all their threads |
| `-U`, `--user NAME` | Show user names, and only NAME's processes when given |
| `-t`, `--threads` | Also show each thread |
| `-T`, `--total KIND` | Count the process alone (TASK), with its finished children (CHILD), or both (ALL) |
| `-l`, `--long` | Show each command with its arguments |
| `-I`, `--divide` | Divide %CPU by the number of processors |
| `-h`, `--one-line` | Everything about a process on one line, without averages |
| `-H`, `--epoch` | Show times as seconds since 1970 |
| `--human` | Sizes like 1.5M |
| `--dec N` | Decimal places: 0, 1 or 2 |
| `--scroll` | On a terminal, print each report below the last instead of in its place |
| `-o`, `--output FORMAT` | Output format: JSON |
| `--json` | Print JSON, same as -o JSON |

Other users' disk traffic, stacks and open files need root on Linux. Figures you may not see show as `-`, and a note
on the error output says so.

## `bstat net`: network traffic

Also answers to `bstat vnstat`. Alone, it measures for one second, then prints each interface's speed and its totals
since the machine started, followed by today, yesterday and this month.

| Option | Meaning |
|---|---|
| `-l`, `--live` | Keep showing the speed of one interface until Ctrl-C |
| `-i`, `--iface NAME` | Which interface to show |
| `-s`, `--short` | Every interface on one line each, with the total of the physical ones |
| `-5`, `--fives` | Traffic in five-minute steps, for two days |
| `-h`, `--hours` | Traffic by the hour, for four days |
| `--hours-graph` | A graph of the last 24 hours; -hg for short |
| `-d`, `--days` | Traffic by the day, for 62 days |
| `-m`, `--months` | Traffic by the month, for 25 months |
| `-y`, `--years` | Traffic by the year |
| `-t`, `--top` | The 20 busiest days |
| `-b`, `--begin TIME` | Leave out what came before this: a date, or a date and time such as "2027-01-02 09:00" |
| `-e`, `--end TIME` | Leave out what came after this |
| `--limit N` | Show at most N rows, the latest ones |
| `--measure N` | Measure the average speed over N seconds; -tr for short |
| `-q`, `--query` | Totals only, without measuring the speed |
| `--bits` | Show speeds in bits instead of bytes |
| `--count N` | With --live, stop after N lines |
| `--shares` | Show traffic to mounted network folders; '--shares --help' lists its own options |
| `--iflist` | List the interfaces |
| `--json` | Print JSON |
| `--xml` | Print XML |

Views by hour, day, month and year, and the totals for today and this month, need [recording](#recording-in-the-background).
Traffic from before the first recording is not known. A number may follow a view, as in `bstat net -d 7`.

- `-h` means hours here, as in vnStat, so use `--help` for help. `-hg` is the hour graph and `-tr 5` measures for five seconds.
- The combined total in `-s` covers physical interfaces only. Loopback, bridges, containers and tunnels carry the
  same traffic a second time.
- Traffic between the last recording and a restart is not counted: up to five minutes of it with the timer.
- With `--live`, `--json` prints one object per line.

### `bstat net --shares`: network folders

Traffic to mounted Windows, Samba (CIFS) and NFS folders. Linux only. Also answers to `bstat cifsiostat`. It takes an
[interval and a count](#intervals).

| Option | Meaning |
|---|---|
| `-k`, `--kibi` | Speeds in kilobytes |
| `-m`, `--mebi` | Speeds in megabytes |
| `-h`, `--readable` | Same as --human --pretty |
| `--human` | Sizes like 1.5M |
| `--pretty` | Put the folder's name last |
| `--dec N` | Decimal places: 0, 1 or 2 |
| `-t`, `--time` | Print the time of each report |
| `--scroll` | On a terminal, print each report below the last instead of in its place |
| `-y`, `--skip-first` | Skip the report that covers the time since the start |
| `--json` | Print JSON |

## Reports over time

`bstat` with any of these options reports system activity as `sar` does, as in `bstat -u -d 1 5`. Options can be
combined. An interval alone, as in `bstat 1 5`, shows processor use.

| Option | Meaning |
|---|---|
| `-A`, `--all` | Every report |
| `-u`, `--cpu[=ALL]` | Processor use; =ALL shows every kind of time |
| `-P`, `--processors LIST` | Processors to show, such as 0,2-4 or ALL |
| `-r`, `--memory[=ALL]` | Memory; =ALL adds kernel memory |
| `-S`, `--swap` | Swap space |
| `-W`, `--swapping` | Pages swapped in and out |
| `-B`, `--paging` | Paging and page faults |
| `-H`, `--hugepages` | Huge pages |
| `-b`, `--io` | Reads and writes of all disks together |
| `-d`, `--disk` | Each disk |
| `-F`, `--filesystems[=MOUNT]` | Filesystems; =MOUNT names them by where they are mounted |
| `-n`, `--network KINDS` | Network: DEV, EDEV, SOCK, IP, TCP, UDP and others, or ALL |
| `-q`, `--load[=KINDS]` | Waiting tasks and load: LOAD, CPU, IO, MEM, PSI (the last three together) or ALL |
| `-w`, `--tasks` | New processes and switches between them |
| `-v`, `--files` | Open files and other kernel tables |
| `-I`, `--interrupts[=KIND]` | Interrupts: SUM or ALL |
| `-m`, `--power KINDS` | Power: CPU, FREQ, FAN, TEMP, IN, BAT, USB or ALL |
| `-y`, `--tty` | Serial ports |
| `--dev LIST` | Only these disks |
| `--fs LIST` | Only these filesystems |
| `--iface LIST` | Only these network interfaces |
| `--int LIST` | Only these interrupts |
| `-z`, `--active` | Leave out devices that did nothing |
| `-h`, `--readable` | Same as --human --pretty |
| `--human` | Sizes like 1.5M |
| `-p`, `--pretty` | Put device names last, and show the names of device-mapper volumes |
| `--dec N` | Decimal places: 0, 1 or 2 |
| `-f`, `--file[=FILE]` | Show saved history: today's, or this file or folder |
| `-s`, `--start[=HH:MM]` | Show saved history from this time of day on (08:00 when left out) |
| `-e`, `--end[=HH:MM]` | Show saved history up to this time of day (18:00 when left out) |
| `--days-ago N` | Show the saved history of N days ago; -1, -2 and so on for short |
| `-i`, `--every SECONDS` | With saved history, leave at least this many seconds between samples |
| `-o`, `--output[=FILE]` | Also save every sample to this file, or to today's history |
| `--scroll` | On a terminal, print each report below the last instead of in its place |
| `--export FORMAT` | Print csv, json, xml or svg (a chart) |
| `--json` | Print JSON, same as --export json |

Most of `-B`, `-H`, `-I`, `-v`, `-y`, `-m` and the network protocols are Linux only. A report the system has no figures
for says so and exits with status 1; `-A` leaves it out.

### Saved history

`-f`, `-s`, `-e`, `-1` and so on read history saved by `bstat record`:

```sh
bstat -u -f                       # today
bstat -u -s 09:00 -e 10:00        # an hour of today
bstat -d -1 --export svg > d.svg  # yesterday's disks, as a chart
bstat -u -o day.jsonl 5 12        # show a minute of samples and keep them
bstat -u -f day.jsonl             # read them back
```

Your own history is used when there is any, otherwise the system's, and a note on the error output names the one
chosen. A restart of the machine shows as `RESTART` instead of a false spike. [The files are described here](history-format.md).

### Exports

`--export csv`, `json`, `xml` or `svg` works on live reports and on history. Live, all but JSON need a count as well as an interval. Times carry their offset from UTC. An
unknown figure is empty in CSV, `null` in JSON and has no `value` in XML. The chart follows the viewer's light or dark
setting.

## `bstat record`: saving history

| Option | Meaning |
|---|---|
| `--keep DAYS` | Days of history to keep, instead of the setting history_days |
| `--config FILE` | Use this settings file |

History goes to `~/.local/state/bldstat`, or under `XDG_STATE_HOME`; root's goes to `/var/log/bldstat`, where everyone
can read it. Process names and command lines are never saved.

### Recording in the background

With Homebrew, `brew services start bldstat` records every five minutes, and `brew services stop bldstat` ends it.

Without Homebrew, the installer puts a timer in place that runs `bstat record` every five minutes, **switched off**. It prints the
command that switches it on. For an install in the default place:

On Linux, as yourself:

```sh
systemctl --user daemon-reload
systemctl --user enable --now bldstat-record.timer
```

This records while you are logged in; `loginctl enable-linger` keeps it going after you log out. On Linux, as root, for
the whole machine:

```sh
systemctl daemon-reload
systemctl enable --now bldstat-record.timer
```

On macOS, as yourself:

```sh
mkdir -p ~/Library/LaunchAgents
cp ~/.local/share/bldstat/com.bldstat.record.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.bldstat.record.plist
```

To switch it off, use `systemctl --user disable --now bldstat-record.timer`, or on macOS
`launchctl bootout gui/$(id -u)/com.bldstat.record` and remove the copied file. Uninstalling does this for you and
keeps the history, unless you run `uninstall.sh --remove-history`.

## Settings

The live screen and `bstat record` read `~/.config/bldstat/config.toml`, or the same path under `XDG_CONFIG_HOME`. Every setting is
optional. A mistake is reported and its default used. Options on the command line win.

```toml
refresh_seconds = 1.5     # 0.1 to 3600
color = "auto"            # or "never"; NO_COLOR works too
interface = "eth0"        # the network interface to follow
network_unit = "bytes"    # or "bits"
ascii = true              # plain characters only; leave it out to decide by the locale and terminal
history_days = 28         # days of history that bstat record keeps, 1 to 3650
```

`bstat net -l` also uses `interface`. Nothing here changes what the other commands or a snapshot prints, except
which interface a snapshot follows.

## Differences from df and free

- The environment variables `DF_BLOCK_SIZE`, `BLOCK_SIZE` and `POSIXLY_CORRECT` are ignored.
- Ubuntu changes its `df` to hide `devtmpfs` and `squashfs`. `bstat disk` shows them, as GNU `df` does; `-x` hides them.
- Wrong usage exits with status 2, where the originals use 1.
- `bstat disk -t X -x X` is wrong usage.
- `bstat mem -L` has no blank at the end of its line.
- On macOS, `disk` follows GNU `df`'s options rather than the Mac's own. Used space is counted for each APFS volume,
  and `/dev` and automounts are hidden unless you add `-a`.

## Differences from iostat, mpstat and pidstat

- On a terminal, repeated reports update in place. `--scroll` prints them one after another.
- A figure that cannot be read is `-`, where the originals print 0.00 or -1.00.
- An unknown disk, process or user is an error, not an empty report.
- `bstat cpu -I SUM` adds up the hardware interrupts of each processor. `mpstat` does too, but
  can give other sums with `-I ALL`.
- Interrupt counts kept for the whole machine, such as `ERR`, show `-` for each processor.
- `bstat proc -s`, `-v` and `-R` list every process unless you choose some with `-p`.
- Control characters in command names and arguments are shown escaped.
- JSON from `bstat proc` has its own layout, a list of `tasks`.
- Left out: `iostat -g` and `-f`, and `pidstat -e`.
- On macOS, `io` has no merged requests or busy time, and `proc` has no threads.

## Differences from sar and sadf

- Without an interval or a history option, a report measures for one second. `sar` would read today's history.
- History is bldstat's own format. Files made by `sar` or `sadc` cannot be read, nor the other way round.
- A figure the kernel does not give is `-`, where `sar` prints 0.00.
- CSV and XML have their own layouts. JSON follows `sadf -j`.
- `--export` takes the place of `sadf`. Its PCP, raw and conversion modes are left out.
- Tape drives are left out.

## Differences from vnstat

- Counting is done by a timer every five minutes, not by a daemon that is always running.
- Left out: image output, alerts, 95th percentile, and editing or merging the database.
- JSON and XML have their own layouts. vnStat's database cannot be read.
