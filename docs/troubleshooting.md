# Troubleshooting

Start with `polyblood doctor --network`.

| Symptom | Cause and fix |
|---|---|
| `Illegal instruction` | The CPU lacks AVX2. Build from source with `BLOOD_CPU=generic`. |
| `GLIBC_ABI_DT_RELR not found` | The system has a glibc older than 2.36, as Ubuntu 22.04 does. Build from source. |
| Linking fails with `unrecognized option '--threads=1'` | `ld.lld` on `PATH` is not LLD. Use `scripts/blood`, which skips it, or install LLD. |
| `no system certificates` | Install your system's `ca-certificates` package. |
| `NOT_FOUND` for a book | The market closed, or the id is a market id. `polyblood resolve` prints token ids. |
| Fee is `unavailable` | The market's terms were missing or unfamiliar. Gross figures are still exact. |
| `STALE` on the live screen | The connection dropped. It reconnects by itself. |
| `Less than 1024 MB is free` | Free some space, record to another disk, or lower `--min-free-mb`. |
| A recording stopped at the size limit | The default is 1024 MB. Raise it with `--max-mb`, and name the file `.gz` to fit more in. |
| `the capture was cut short` | The recording was killed. Add `--allow-partial` to replay what is there. |
| The live screen will not open | Input or output is not a terminal. Use `--plain` or `--json`. |
