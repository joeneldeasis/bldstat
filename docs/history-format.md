# History files

`bstat record` and `bstat -o` write these. The layout may change before version 1.0; the changelog will say so.

| File | Holds |
|---|---|
| `2027-01-02.jsonl` | The samples of one local day, one JSON object per line |
| `2027-01-01.jsonl.gz` | An earlier day, compressed |
| `traffic.json` | Traffic totals, kept apart because they outlive the samples |
| `.history.lock` | Keeps two recordings from writing at once |

Days older than `history_days` (28 unless set) are deleted when a sample is saved. Only files with names like those
above are ever touched.

A day of five-minute samples is roughly 1.5 MB on a laptop, and about a seventh of that once compressed.

## Samples

A line holds raw counters, not rates, so any two lines give a report for the time between them.

| Field | Meaning |
|---|---|
| `time` | Seconds since 1970, UTC |
| `up_ns` | Nanoseconds since the machine started |
| `boot` | Identifies the start of the machine. Two samples with different ones have a restart between them |
| `node`, `system`, `release`, `machine`, `cpus` | The machine, for the heading |
| `sets` | The counters, by kind: each has an `id` and `lines` |

Each of a set's `lines` has `n` (a disk, interface or processor, or empty), `tags` (other text) and `v` (the numbers, in
the order of the source; `null` when the system gives none). The order of each set is written beside its reader in
`src/sample.blood`.

A line cut short by a crash is skipped, and the next sample starts on a line of its own. Process names and command
lines are never saved. Host, disk, interface and mount names are, so look a file over before you share it.

## Traffic totals

`traffic.json` has one entry per interface, with the last counters seen and these lists:

| List | Kept |
|---|---|
| `fives` (five minutes) | 48 hours |
| `hours` | 4 days |
| `days` | 62 |
| `months` | 25 |
| `years` | All |
| `top` (busiest days) | 20 |

The file is replaced in one step. If it cannot be read, it is renamed to `traffic.json.damaged` and counting starts
again.
