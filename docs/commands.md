# Commands

`bstat` and `bldstat` are the same program. `--help` works after every command.

Exit status: **0** fine, **1** something could not be read, **2** wrong usage, **3** over a `--warn` limit.

## `bstat`: the live screen

| Option | Meaning |
|---|---|
| `--once` | Print one snapshot and exit. This also happens when the output is piped |
| `--json` | Print one snapshot as JSON |
| `--top N` | In a snapshot, list only the N busiest processes |
| `--interval SECONDS` | Time between refreshes, from 0.1 to 3600 |
| `--config FILE` | Use this settings file |
| `--version` | Show the version |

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
| `--json` | Print JSON, in bytes |

## Intervals

`io`, `cpu` and `proc` take an interval in seconds and a count, as in `bstat io -x 1 5`. An interval alone repeats until
Ctrl-C. Without one, they print a single report covering the time since the machine started; for `proc`, that is
each process's use averaged over that whole time. `cpu` and `proc` end with averages.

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
| `-o`, `--output FORMAT` | Output format: JSON |
| `--json` | Print JSON, same as -o JSON |

Other users' disk traffic, stacks and open files need root on Linux. Figures you may not see show as `-`, and a note
on the error output says so.

## `bstat net`: network traffic

Measures for one second, then prints each interface's speed and its totals since the machine started. Also answers
to `bstat vnstat`.

| Option | Meaning |
|---|---|
| `-l`, `--live` | Keep showing the speed of one interface until Ctrl-C |
| `-i`, `--iface NAME` | Which interface to show. The default carries your internet traffic |
| `--bits` | Show speeds in bits instead of bytes |
| `--count N` | With `--live`, stop after N lines |
| `--iflist` | List the interfaces |
| `--json` | Print JSON; with `--live`, one object per line |

vnStat's views by hour, day, month and year need recorded history, which this release does not keep. `-h` is
reserved for hours, as in vnStat, so use `--help` for help.

## Settings

The live screen reads `~/.config/bldstat/config.toml`, or the same path under `XDG_CONFIG_HOME`. Every setting is
optional. A mistake is reported and its default used. Options on the command line win.

```toml
refresh_seconds = 1.5     # 0.1 to 3600
color = "auto"            # or "never"; NO_COLOR works too
interface = "eth0"        # the network interface to follow
network_unit = "bytes"    # or "bits"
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

- A figure that cannot be read is `-`, where the originals print 0.00 or -1.00.
- An unknown disk, process or user is an error, not an empty report.
- `bstat cpu -I SUM` counts only hardware interrupts for each processor. `mpstat` may add software ones.
- `bstat proc -s`, `-v` and `-R` list every process unless you choose some with `-p`.
- Control characters in command names and arguments are shown escaped.
- JSON from `bstat proc` has its own layout, a list of `tasks`.
- Left out: `iostat -g` and `-f`, and `pidstat -e`.
- On macOS, `io` has no merged requests or busy time, and `proc` has no threads.
