# Capture format: `polyblood.capture.v1`

A UTF-8 text file with one JSON object per line, or the same compressed with gzip.

| `kind` | Fields | Meaning |
|---|---|---|
| `header` | `schema`, `polyblood`, `started_at`, `source`, `tokens`, and `part` in a split recording | first line |
| `checkpoint` | `record`, `generation`, `elapsed_us`, `token`, `standing`, `payload` | the book of `tokens[token]` as the part before left it |
| `open` | `record`, `generation`, `elapsed_us` | a connection opened; every book waits for a snapshot |
| `frame` | the same, plus `payload` | one frame exactly as received |
| `resync` | the same, plus `token` | a new snapshot was requested for `tokens[token]` |
| `drop` | the same, plus `reason` | the connection ended |
| `end` | `record`, `elapsed_us`, `complete`, `books` | last line, with one seal per book |

- `record` counts from 1 without gaps. `elapsed_us` never goes back.
- A seal holds the token, whether its book was live, its sequence number, both level counts and a
  digest. `Book.digest` in `core/book.blood` defines the digest byte by byte.
- `started_at` is informational. Replay never reads a clock.

## Parts

`--rotate-mb` splits a recording into files such as `session.0001.ndjson.gz`. **Each part replays
and verifies without the others.** Its `record` and `elapsed_us` start again.

- Part 2 and later begin with one checkpoint per token, in the order of `tokens`.
- The checkpoint's `payload` is the book as an upstream `book` message, written by Polyblood.
  Replay checks it as it checks a frame, and does not count it as one.
- `standing` is `live`, `waiting` (for a snapshot) or `resolved`.
- The last trade price is not carried over. It is unknown until the next trade.
- Polyblood 0.1.0 cannot read part 2 and later. It stops at the first checkpoint.

## Guarantees

- `record` never replaces a file, and syncs the file before it reports success.
- Ctrl-C, `--seconds`, `--max-mb` and `--min-free-mb` all write the `end` line. A crash, or a disk
  that fills up at once, leaves a file without one. Replay calls that incomplete, and accepts it only with `--allow-partial`.
- Replay fails at the exact record when a number is missing, time goes back, a line is damaged, or a
  book differs from its seal.

- Compressed data reaches the disk at every megabyte of text and at least every five seconds. A
  crash costs only what came after that.

## Size

Thirty busy tokens produced about 20 MB a minute, close to 29 GB a day. In a quiet minute on
2027-01-02, 30 tokens produced 2.9 MB of text, or 0.18 MB with gzip, for the same processor time.

Frames that were refused live are recorded too, and replay refuses them again.
