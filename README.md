# bldstat

See what your machine is doing, with one command: `bstat`.

![A 39-second tour of bstat in a terminal: the live screen, filtering processes, network graphs, then the disk, io and proc commands](docs/demo.gif)

Bldstat does the everyday jobs of `df`, `free`, `htop`, `iostat`, `mpstat`, `pidstat`, `sar` and `vnstat` in a single
program with no dependencies to install. It runs on Linux and macOS.

> **Early software.** Bldstat is new, and it is written in [Blood](https://github.com/anomalyco/blood),
> a language that is itself pre-alpha. Check important numbers against the original tools, and please
> [report any that differ](https://github.com/joeneldeasis/bldstat/issues/new/choose).

## Quick start

```sh
bstat                   # live screen: F1 for keys, q to quit
bstat disk -h           # disk space, like df -h
bstat mem -h            # memory and swap, like free -h
bstat io -x 1 5         # disk activity, five one-second reports
bstat cpu -P ALL 1      # every processor, until Ctrl-C
bstat proc -d 1         # disk reads and writes of each process
bstat net               # network speed, and today's and this month's traffic
bstat net -l            # live speed until Ctrl-C
bstat net -d            # traffic by day
bstat -u -r 1 5         # processor and memory reports, like sar
bstat -u -1             # yesterday's processor use, from saved history
bstat -d --export svg 1 30 > disks.svg   # a chart
bstat --once --top 10   # one snapshot as text
bstat --json            # one snapshot as JSON
bstat disk --warn 90    # exit status 3 if any disk is over 90% full
```

| Command | Also answers to | Shows |
|---|---|---|
| `bstat` | | Processors, memory, disks, network and processes, live |
| `bstat disk` | `bstat df` | Disk space used and free |
| `bstat mem` | `bstat free` | Memory and swap |
| `bstat io` | `bstat iostat` | Disk activity: reads, writes, waiting times |
| `bstat cpu` | `bstat mpstat` | Use of each processor, and interrupts |
| `bstat proc` | `bstat pidstat` | Processor, memory and disk use of each process |
| `bstat net` | `bstat vnstat` | Network speed, and traffic by hour, day, month and year |
| `bstat net --shares` | `bstat cifsiostat` | Traffic to mounted network folders |
| `bstat -u`, `-r`, `-d`, `-n DEV`... | | Reports over time, with the options of `sar`, and `--export` in place of `sadf` |
| `bstat record` | | Saves a sample for history and traffic totals |

`bldstat` and `bstat` are the same program. [All options, keys and settings](docs/commands.md) are in one page,
and [what each number means](docs/metrics.md) is in another.

## Install

With [Homebrew](https://brew.sh), on an Apple silicon Mac with macOS 15 or later, or on Linux:

```sh
brew install joeneldeasis/tap/bldstat
```

To save history and daily traffic totals in the background, also run `brew services start bldstat`.

### Without Homebrew

Download the archive for your machine from the [releases page](https://github.com/joeneldeasis/bldstat/releases), then:

```sh
tar -xzf bldstat-*.tar.gz
cd bldstat-*/
./install.sh
```

This installs to `~/.local`, or to `/usr/local` when run as root; `--prefix DIR` chooses another place. It adds
the program, the `bstat` link, a man page and shell completions, and never replaces a `bstat` that belongs to
something else. History and daily traffic totals need a timer, which is
[installed but left switched off](docs/commands.md#recording-in-the-background). The installer prints the commands that switch it on and that remove everything again.

Each release has a `SHA256SUMS` file. Releases made while the repository is public also have build provenance, which you
can check with `gh attestation verify FILE --repo joeneldeasis/bldstat`.

**On macOS**, the program is not signed by Apple, so macOS may refuse to open a copy downloaded with a browser.
Installing with Homebrew or building from source avoids that.

### Build from source

You need macOS 15 or later on Apple silicon with the Xcode Command Line Tools, or Linux with Clang 18 or later.

```sh
scripts/install-blood.sh "$HOME/.local/share/blood-0.0.30"
export PATH="$HOME/.local/share/blood-0.0.30:$PATH"
mkdir -p dist
blood build bldstat.main -o dist/bldstat
ln -s bldstat dist/bstat
dist/bstat --help
```

## Platforms

| | Linux | macOS |
|---|---|---|
| Processors, load, memory, swap | Yes | Yes; available memory is an estimate |
| Disk space and disk reads and writes | Yes | Yes |
| How busy a disk is | Yes | No |
| Network speed, errors and drops | Yes | Yes; the system rounds traffic to about 1 KB |
| Processes, kill and renice | Yes | Yes |
| Threads | Yes | No |
| Interrupts, NUMA nodes | Yes | No |
| Saved history, traffic totals, exports | Yes | Yes |
| Huge pages, kernel tables, serial ports, sockets, protocols | Yes | No |
| Network folders (CIFS, NFS), temperature, fans, USB | Yes | No |
| Pressure, container limits | Yes | No |
| Battery | Yes | Yes |
| Graphics processor | AMD, NVIDIA; Intel shows speed only | Yes |

A number that cannot be read shows as `-`, or `null` in JSON, never as 0. Disk traffic of other users' processes
needs root on Linux.

Tested so far on macOS on Apple silicon, on Ubuntu 24.04 on x86-64 and ARM. Linux graphics cards and batteries, NUMA nodes, cgroup v1 limits, CIFS and NFS
traffic, sensors, USB, serial ports, and a network filesystem that stops answering were tested only with recorded or simulated data.

## Differences from the originals

`bstat disk` and `bstat mem` take the same options as `df` and `free` and give the same numbers; 49 comparisons
with the real tools are part of the tests. They are not byte-for-byte replacements.
[The differences are listed here](docs/commands.md#differences-from-df-and-free).

`bstat io`, `cpu` and `proc` do the same for `iostat`, `mpstat` and `pidstat`, checked by 94 comparisons, with
[their own short list of differences](docs/commands.md#differences-from-iostat-mpstat-and-pidstat).

The reports are checked against `sar` by 50 more comparisons, and traffic totals against `vnstat` and the kernel. Their
differences are listed for [sar](docs/commands.md#differences-from-sar-and-sadf) and
[vnStat](docs/commands.md#differences-from-vnstat). Bldstat cannot read history files made by either.

## Contributing

Bug reports and pull requests are welcome. Start with [CONTRIBUTING](CONTRIBUTING.md). For help, see
[SUPPORT](SUPPORT.md); for security problems, [SECURITY](SECURITY.md).

## Credits

Bldstat is an independent rewrite. It contains no code from GNU coreutils, procps-ng, htop, sysstat or vnStat, whose tools
it follows. The process list began as `bpm`, an example program in the Blood repository. See the
[third-party notices](THIRD-PARTY-NOTICES.md).

It is not related to [ogentoai/bloodstat](https://github.com/ogentoai/bloodstat), an analytics tool also written in
Blood.

[MIT license](LICENSE)
