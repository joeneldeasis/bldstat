# Contributing

Thank you for helping. Small fixes can go straight to a pull request. For a new feature, open an issue first so we can
agree on it before you spend time.

## The one firm rule

**Do not copy from df, free, htop, sysstat or vnStat.** They are under the GPL and bldstat is under the MIT license.
That covers code, help text and manual wording, including text an AI tool reproduces. Running those programs, reading
their documented behaviour and comparing output is fine.

## Set up

Follow [Build from source](README.md#build-from-source), then:

```sh
blood check     # types
blood lint      # must report nothing
blood lint --dead --entry bldstat.main  # finds unused code
blood test      # unit tests
```

With Docker, check the Linux build from any machine. The image holds the original tools to compare with:

```sh
scripts/linux-image.sh          # once
scripts/linux-check.sh glibc
scripts/linux-check.sh musl     # the static build used for releases
```

More checks, each given a built program:

| Script | Checks |
|---|---|
| `scripts/compare.sh "$PWD/dist/bstat"` | `disk` and `mem` against `df` and `free` (Linux) |
| `scripts/compare-sysstat.py dist/bstat` | `io`, `cpu` and `proc` against `iostat`, `mpstat` and `pidstat` (Linux) |
| `scripts/live-check.py dist/bstat` | Snapshots and traffic against the kernel (Linux) |
| `scripts/terminal-test.py dist/bstat` | The live screen in a real pseudo-terminal. It signals only a `sleep` it starts |
| `sudo scripts/mounts-test.py dist/bstat` | Disks on a machine with many containers and mounts (Linux). It mounts only where nothing else can see |
| `scripts/check-docs.py dist/bstat` | Documents, links, completions and version numbers |

If you change an option, run `scripts/completions.py dist/bstat` and update `docs/commands.md` and `man/bldstat.1`.

## Adding a number

1. Write a parser that takes text, in the file for that subject, and test it with a recorded sample. Include missing and
   malformed input.
2. Read the file through `std.sys.Fs`, or add a source to `probe.blood` if it needs C.
3. Use `Option` for anything that can be unreadable. Unknown is `-` or `null`, never 0.
4. Say where it comes from in [docs/metrics.md](docs/metrics.md).

Remove user names, host names, addresses and private paths from samples and screenshots.

## Pull requests

- One subject each, with a test that fails without your change.
- Add a line to `CHANGELOG.md` under Unreleased if users would notice.
- Your contribution is released under the [MIT license](LICENSE).

Everyone taking part is expected to follow the [code of conduct](CODE_OF_CONDUCT.md).

## Homebrew formula

`packaging/homebrew/bldstat.rb` installs the archives of the latest release. Do not edit it by hand: each release carries a
new `bldstat.rb`, made by `scripts/brew-formula.sh` from that release's checksums. After a release, copy it over that file
and into the [Homebrew tap](https://github.com/joeneldeasis/homebrew-tap).
