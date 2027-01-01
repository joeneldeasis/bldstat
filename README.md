# bldstat

See what your machine is doing, with one command: `bstat`.

![The live screen: processor, memory, disk and network meters above a list of processes](docs/screen.svg)

Bldstat does the everyday jobs of `df`, `free`, `htop`, `iostat`, `mpstat`, `pidstat` and a live network meter in a single program with no
dependencies to install. It runs on Linux and macOS.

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
bstat net               # speed and totals of each network interface
bstat net -l            # live speed until Ctrl-C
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
| `bstat net` | `bstat vnstat` | Network speed, and totals since the machine started |

`bldstat` and `bstat` are the same program. [All options, keys and settings](docs/commands.md) are in one page,
and [what each number means](docs/metrics.md) is in another.

## Install

Download the archive for your machine from the [releases page](https://github.com/joeneldeasis/bldstat/releases), then:

```sh
tar -xzf bldstat-*.tar.gz
cd bldstat-*/
./install.sh
```

This installs to `~/.local`, or to `/usr/local` when run as root; `--prefix DIR` chooses another place. It adds
the program, the `bstat` link, a man page and shell completions, and never replaces a `bstat` that belongs to
something else. The installer prints the command that removes everything again.

Each release has a `SHA256SUMS` file and build provenance, which you can check with
`gh attestation verify FILE --repo joeneldeasis/bldstat`.

**On macOS**, the program is not signed by Apple, so macOS may refuse to open a copy downloaded with a browser.
Building from source avoids that.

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
| Pressure, container limits | Yes | No |
| Battery | Yes | Yes |
| Graphics processor | AMD, NVIDIA; Intel shows speed only | Yes |

A number that cannot be read shows as `-`, or `null` in JSON, never as 0. Disk traffic of other users' processes
needs root on Linux.

Tested so far on macOS on Apple silicon, and on Ubuntu 24.04 on ARM in Docker. Linux on x86-64 has not been tried
yet. Linux graphics cards and batteries, NUMA nodes, cgroup v1 limits, and a network filesystem that stops
answering were tested only with recorded or simulated data.

## Differences from the originals

`bstat disk` and `bstat mem` take the same options as `df` and `free` and give the same numbers; 49 comparisons
with the real tools are part of the tests. They are not byte-for-byte replacements.
[The differences are listed here](docs/commands.md#differences-from-df-and-free).

`bstat io`, `cpu` and `proc` do the same for `iostat`, `mpstat` and `pidstat`, checked by 92 comparisons, with
[their own short list of differences](docs/commands.md#differences-from-iostat-mpstat-and-pidstat).

Not here yet: reports like `sar`, saved history, and network traffic by day or
month.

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
