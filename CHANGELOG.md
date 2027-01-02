# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions follow
[Semantic Versioning](https://semver.org/); before 1.0, any release may change options or output.

## [Unreleased]

## [0.4.2] - 2027-01-02

### Added

- A Homebrew formula, `bldstat.rb`, with every release.

### Changed

- The live screen's **Memory** panel is now **Memory and storage**, and your home folder is written as `~` in the names
  of disks.

### Fixed

- The live screen, `--once` and `--json` listed every running container as a disk, often as "cannot read". The Disks
  view and `--json` also listed every snap package as a full disk. `bstat disk` still lists both, as `df` does.
- With more than 64 filesystems, some stayed on "measuring", sometimes the main disk too. There is no limit now.
- OrbStack's shared folder no longer looks like a second disk on the main screen. It is still in the Disks view.

## [0.4.1] - 2027-01-02

### Security

- A history file made by someone else can no longer send control codes to the terminal, through the heading or
  `--export csv`.
- A new history folder in your home is private to you. The system's own, `/var/log/bldstat`, stays readable by all.
- `install.sh` writes through temporary files whose names cannot be guessed.

### Fixed

- An impossible date in a history file no longer stops `bstat -f`; that sample is skipped.

## [0.4.0] - 2027-01-02

### Added

- The live screen groups the machine into panels: processors beside memory, and network beside disk, above the
  processes. Windows narrower than 80 columns, or too short, keep the plain lines.
- Disk reads and writes have graphs, as network traffic does.
- The battery is named `Charging` while it charges and `Battery` otherwise.
- Plain keyboard characters take the place of frames and graphs when the locale is not UTF-8 and on the Linux text
  console. The `ascii` setting turns them on or off by hand.

### Changed

- On a terminal, repeated reports of every command update in place. `--scroll` prints one after another, as before.

### Fixed

- `bstat net -l` no longer leaves old lines behind in a narrow window.
- `bstat -d -p` shows the names of device-mapper volumes, as `sar` does.

## [0.3.1] - 2027-01-01

The first version with downloads. It includes everything listed under 0.3.0.

### Fixed

- `bstat io -p` lists every disk in the kernel's order, as `iostat` does.
- `bstat -m` names a sensor by its place on the bus, as `sar` does, and leaves out kinds the machine does not have.

## [0.3.0] - 2027-01-01

Tagged on GitHub without downloads.

### Added

- Reports over time with the options of `sar`, as in `bstat -u -r 1 5`, for processors, memory, disks, filesystems,
  network, load, interrupts, kernel tables and power.
- `bstat record`, which saves a sample to history. `-f`, `-s`, `-e`, `-1` and so on read it back.
- `--export` to CSV, JSON, XML or an SVG chart.
- `bstat net` by five minutes, hour, day, month, year and busiest days, with totals for today and this month there and
  on the live screen.
- `bstat net --shares` for traffic to CIFS and NFS folders on Linux.
- Timers for systemd and launchd that record every five minutes. They are installed switched off.
- The setting `history_days`, and `uninstall.sh --remove-history`.

### Changed

- `bstat net -h` shows hours, as in vnStat. Use `--help` for help.

## [0.2.0] - 2027-01-01

Tagged on GitHub without downloads. It includes everything listed under 0.1.0.

### Added

- `bstat io`, `bstat cpu` and `bstat proc`, with the options and numbers of `iostat`, `mpstat` and `pidstat`, plus
  `--json`.
- Graphics processor use and battery level on the live screen and in snapshots, when the machine has them.

### Fixed

- `bstat proc -p` with `-U` no longer says that a process does not exist when it only belongs to someone else.
- `bstat mem -s` and `bstat net -l` stop when the program reading their output closes.

## 0.1.0

For Linux and macOS. Never published on its own.

### Added

- `bstat`: a live screen with processors, memory, disks, network, pressure and processes. Sort, search, filter, show as
  a tree, signal and renice.
- `bstat disk` and `bstat mem`, with the options and numbers of `df` and `free`, plus `--json` and `--warn`.
- `bstat mem --container`, and container limits on the live screen.
- `bstat net`, with live speed through `-l`.
- Snapshots as text or JSON, with `--once` and `--json`.
- A settings file for the live screen.
- A man page, shell completions, and scripts to install and uninstall.

[Unreleased]: https://github.com/joeneldeasis/bldstat/compare/v0.4.2...HEAD
[0.4.2]: https://github.com/joeneldeasis/bldstat/compare/v0.4.1...v0.4.2
[0.4.1]: https://github.com/joeneldeasis/bldstat/compare/v0.4.0...v0.4.1
[0.4.0]: https://github.com/joeneldeasis/bldstat/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/joeneldeasis/bldstat/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/joeneldeasis/bldstat/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/joeneldeasis/bldstat/tree/v0.2.0
