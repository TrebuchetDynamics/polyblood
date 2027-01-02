# Command line

`polyblood COMMAND --help` lists every option. Add `--json` for one versioned document on stdout.

## Find a market

```sh
polyblood search "bitcoin" -n 5
polyblood markets list --active --order volume24hr
polyblood markets show 8141077
polyblood events list --active -n 10
polyblood events show 12345
polyblood resolve some-market-slug
```

Each outcome has a **token id**, a long decimal number. The commands below take one.

## Read a book

```sh
polyblood book TOKEN --depth 20
polyblood quote TOKEN --json
polyblood spread TOKEN
polyblood liquidity TOKEN --within 0.05
polyblood history TOKEN --interval 1w --bucket-seconds 3600
polyblood trades some-market-slug -n 50
```

## Estimate a fill

```sh
polyblood estimate buy TOKEN --shares 500
polyblood estimate buy TOKEN --budget 250 --limit-price 0.55
polyblood estimate sell TOKEN --shares 500 --no-fees --json
```

[How it is computed](estimates.md).

## Follow live books

```sh
polyblood watch TOKEN
polyblood watch TOKEN TOKEN2 --json --depth 5 --seconds 60
polyblood watch TOKEN --record session.ndjson
```

On a terminal this opens a live screen. Elsewhere, or with `--plain`, it prints a line whenever the
quote changes.

| Key | Does |
|---|---|
| Q, Esc | quit |
| Space | freeze the screen; the feed continues |
| Up, Down | scroll the ladder |
| + and - | show more or fewer levels |
| Tab | next token |
| R | request a fresh snapshot |
| H | help |

## Feed another program

```sh
polyblood feed
```

JSON commands in, JSON lines out. Tokens can change while it runs. [How it works](feed.md).

## Record and replay

```sh
polyblood record TOKEN -o session.ndjson --seconds 300
polyblood record TOKEN -o session.ndjson.gz --rotate-mb 100 --max-mb 5000
polyblood replay session.ndjson --verify
polyblood replay session.ndjson --at 5000 --buy 100
polyblood replay session.ndjson --until-ms 60000 --json
polyblood replay session.ndjson --events --speed 10
```

`--at` stops after a record and `--until-ms` at a moment. `--buy` and `--sell` estimate a fill
against the book as it was then. Replay is offline.

| Option of `record` and `watch --record` | Default | Does |
|---|---|---|
| a file name ending in `.gz` | | compresses the file |
| `--rotate-mb` | 0, one file | starts a new numbered file after this many megabytes |
| `--max-mb` | 1024 | stops when all files together reach this many; 0 never stops |
| `--min-free-mb` | 1024 | stops when less than this is free on the disk; 0 never checks |

Megabytes are millions of bytes on disk. The size limit is checked after each write, so the files
can pass it by one frame, or one compressed block, and the seals. Stopping at a limit seals the
files, prints the summary with `stopped`, and exits with 5. `watch` ends then too.
[File format](recording-format.md).

## This installation

```sh
polyblood doctor --network
polyblood capabilities --json
polyblood schema show estimate
polyblood bench
polyblood version
```

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | unexpected failure |
| 2 | wrong arguments or configuration |
| 3 | network failure |
| 4 | unexpected data from upstream, or a damaged capture |
| 5 | file or output failure, or a recording stopped at a limit; it is still sealed |
| 6 | reserved for unsupported features |
| 7 | the book was not synchronized, or was crossed |
| 8 | rate limited |
| 9 | a benchmark produced a wrong result |
| 10 | not found |
| 130 | interrupted; a recording is still sealed |

## Configuration

Command line first, then environment, then file, then defaults. No file is needed.

| Variable | File key | Default |
|---|---|---|
| `POLYBLOOD_TIMEOUT_MS` | `timeout_ms` | 15000 |
| `POLYBLOOD_GAMMA_URL` | `gamma_url` | public host |
| `POLYBLOOD_CLOB_URL` | `clob_url` | public host |
| `POLYBLOOD_DATA_URL` | `data_url` | public host |
| `POLYBLOOD_STREAM_URL` | `stream_url` | public host |
| `POLYBLOOD_CONFIG` | | `$XDG_CONFIG_HOME/polyblood/config.json` |
| `NO_COLOR` | | unset; any value removes color |
