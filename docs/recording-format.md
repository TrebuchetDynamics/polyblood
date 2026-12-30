# Capture format: `polyblood.capture.v1`

A UTF-8 text file with one JSON object per line.

| `kind` | Fields | Meaning |
|---|---|---|
| `header` | `schema`, `polyblood`, `started_at`, `source`, `tokens` | first line |
| `open` | `record`, `generation`, `elapsed_us` | a connection opened; every book waits for a snapshot |
| `frame` | the same, plus `payload` | one frame exactly as received |
| `resync` | the same, plus `token` | a new snapshot was requested for `tokens[token]` |
| `drop` | the same, plus `reason` | the connection ended |
| `end` | `record`, `elapsed_us`, `complete`, `books` | last line, with one seal per book |

- `record` counts from 1 without gaps. `elapsed_us` never goes back.
- A seal holds the token, whether its book was live, its sequence number, both level counts and a
  digest. `Book.digest` in `core/book.blood` defines the digest byte by byte.
- `started_at` is informational. Replay never reads a clock.

## Guarantees

- `record` never replaces a file, and syncs the file before it reports success.
- Ctrl-C and `--seconds` both write the `end` line. A crash or a full disk leaves a file without
  one. Replay calls that incomplete, and accepts it only with `--allow-partial`.
- Replay fails at the exact record when a number is missing, time goes back, a line is damaged, or a
  book differs from its seal.

Thirty busy tokens produced about 20 MB a minute. Captures compress well with ordinary tools.

Frames that were refused live are recorded too, and replay refuses them again.
