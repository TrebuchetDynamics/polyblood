# JSON contracts

Every document has `"schema": "polyblood.v1"` and a `kind`. `polyblood schema list` names the kinds
and `polyblood schema show KIND` prints a JSON Schema for the fields you may rely on.

- **Decimals are strings.** `"0.41"`, never `0.41`. Counts, sequence numbers and times are integers.
- **Unknown is `null`.** Zero always means zero.
- **Fields may be added** within `v1`. They are not renamed or removed.
- **One document per run**, except `watch --json` and `replay --events`, which print one object per
  line.
- **Logs go to stderr.** With `--json`, a failure is still a document on stdout:

```json
{"schema":"polyblood.v1","kind":"error","error":{"code":"TIMEOUT","message":"The request timed out.","retryable":true}}
```

| `error.code` | Exit | Retryable |
|---|---|---|
| `INVALID_ARGUMENT` | 2 | no |
| `TIMEOUT`, `DNS`, `CONNECT` | 3 | yes |
| `TLS` | 3 | no |
| `UPSTREAM_STATUS` | 3 | for 5xx |
| `PROTOCOL`, `RESPONSE_TOO_LARGE`, `CAPTURE` | 4 | no |
| `FILE` | 5 | no |
| `BOOK_CROSSED` | 7 | yes |
| `UNSYNCHRONIZED` | 7 | no |
| `RATE_LIMITED` | 8 | yes |
| `BENCH` | 9 | no |
| `NOT_FOUND` | 10 | no |

Argument errors found by the parser itself, such as an unknown option, are plain text on stderr with
exit code 2.

## Streams

`watch --json` mixes two kinds:

- `book`, after every change. Use it only while `synchronized` is true and `stale` is false.
- `status`, when the connection changes: `state` is `connected`, `disconnected` or
  `resynchronizing`, and `reason` says why it dropped. Books printed before `disconnected`, or for
  the token named by `resynchronizing`, are out of date until the next `book`.

`feed` has its own schema, `polyblood.feed.v1`, described in [feed.md](feed.md).

`elapsed_us` is monotonic time since the stream began. `source_time_ms` is upstream's clock.
