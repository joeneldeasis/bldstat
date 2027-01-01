# How it is built

```
native/      C the program cannot do without: filesystem sizes, macOS counters, priorities
src/
  main, route      what a command line asks for
  probe            the one door to native/, which tests replace
  mounts, disk     bstat disk
  memory, mem      bstat mem, and container limits
  system           processor, disk, network and pressure counters, and rates between two readings
  report           tables, units and intervals shared by io, cpu and proc
  io, cpu, proc    bstat io, cpu and proc
  cputime          processor time by kind
  hardware         graphics processors and batteries
  net, shares      bstat net, and its network folders
  sample           one moment's raw counters, for reports and history
  activity         each report's columns, worked out from two samples
  sar              the report options, live or from history
  history          bstat record, and reading saved days back
  traffic          traffic totals by five minutes, hour, day, month and year
  export           CSV, JSON, XML and SVG
  procs/           the process list for each system, signals and priorities
  live             the live screen's loop, and collecting its readings
  screen           what the screen holds and what each key does
  view             sorting, filtering and the process tree
  paint, panels    drawing, with palette for the colors
  snapshot         the text and JSON snapshots
  settings         the settings file
  *_tests          tests beside the code they cover
packaging/   install and uninstall scripts, and the timers for bstat record
scripts/     checks against df, free, sysstat, the kernel and a real terminal; packaging
```

- **Readers and parsers are separate.** Parsers take text and return numbers, so tests give them recorded files.
- **The live screen is pure until the last step.** `Screen.on_event` turns a key into an action, and `paint` draws a
  `Screen` into a grid. Only `live.blood` touches the terminal, which is why tests can press keys and read the screen.
- **One set of numbers.** The live screen, the snapshots and the commands share the same readers.
- **History holds counters, not rates.** Any two samples give a rate, so a report can use any interval, and a restart
  is noticed by its boot id.
- **Slow filesystems get their own threads.** `native/poll.c` measures each on a detached thread and returns the last
  answer at once.
- **Text from outside is cleaned before display.** Process names, mount points and arguments can hold terminal
  control codes.
- **The compiler is pinned.** Blood changes often and breaks compatibility, so the version in `package.blood` and the
  checksums in `scripts/blood.sha256` move together, on purpose.
