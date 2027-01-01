# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions follow
[Semantic Versioning](https://semver.org/); before 1.0, any release may change options or output.

## [Unreleased]

## [0.2.0] - 2027-01-01

The first version on GitHub. It includes everything listed under 0.1.0.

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

[Unreleased]: https://github.com/joeneldeasis/bldstat/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/joeneldeasis/bldstat/releases/tag/v0.2.0
