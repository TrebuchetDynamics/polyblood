# Feed: live books for another program

`polyblood feed` is meant to be started by a program, not typed. Commands go in on standard input
and books come out on standard output, one JSON object per line both ways.

```sh
polyblood feed
polyblood feed --silence-seconds 10
```

## Commands

```json
{"command":"add","tokens":["71321045679252212594626385532706912750332728571942532289631379312455583992563"]}
{"command":"remove","tokens":["71321045679252212594626385532706912750332728571942532289631379312455583992563"]}
{"command":"resync"}
{"command":"stop"}
```

- Tokens change on the open connection. Nothing restarts. At most 200 can be followed.
- `resync` asks for fresh snapshots, of every token when none is named.
- A wrong command changes nothing and is answered with an `error` line.
- **Closing standard input stops the feed**, so it also ends when its parent dies. It can take up to
  five seconds if a connection is being made at that moment.

## Lines

Every line has `"schema": "polyblood.feed.v1"` and a `kind`. `polyblood schema show feed.book`
prints the fields of one kind.

| `kind` | When |
|---|---|
| `ready` | once, first |
| `book` | a book changed: at most one per token every 250 ms, always the newest |
| `status` | the connection or one token's standing changed; sent at once |
| `heartbeat` | every second, with counters |
| `error` | a command or a frame was refused; `error.fatal` is true when the feed ends because of it |

### `book`

| Field | Meaning |
|---|---|
| `synchronized`, `stale` | use the book only when `synchronized` is true and `stale` is false |
| `sequence`, `epoch` | upstream's numbering. Both outcomes of a binary market share it, so equal values mean the same moment. Null when upstream sent none |
| `generation` | counts connections |
| `tick_size` | null until upstream reports it |
| `upstream_time_ms` | upstream's clock at the last change, or null |
| `received_at` | this computer's UTC clock when that change arrived |
| `bids`, `asks` | up to 20 levels each, best first, as decimal strings |
| `bid_levels`, `ask_levels`, `truncated` | how many levels exist, and whether some were left out |

A quiet market sends no books. Its last one stays current while heartbeats show `state` as `live`
and no `stale` or `disconnected` status has come.

### `status`

| `state` | Meaning |
|---|---|
| `added`, `removed` | a command was carried out |
| `connected` | books still wait for their snapshots |
| `disconnected` | **every** book is stale; `token` is null and `reason` says why |
| `stale` | this token's book is stale until `synchronized` |
| `synchronized` | a fresh snapshot arrived |
| `resolved` | the market ended; its book is history |
| `stopped` | the last line of an orderly end |

A `stale` token carries a `reason`: `gap`, `epoch_changed`, `sequence_lost`, `unusable`, `bad_frame`,
`resync`, or `no_snapshot` when upstream has not answered for 15 seconds. The feed asks again by
itself, and one such token does not disturb the others.

## When the reader is slow

The feed never waits for its reader. It keeps no old books: each one is taken from memory when the
pipe has room. Status lines are never dropped. After 4,096 unread ones the reader counts as gone and
the feed exits with code 5.

## Exit codes

0 after `stop` or end of input, 130 after a signal, 2 for a command line longer than 64 KiB, 5 when
the output is closed or stuck. The feed writes no files and has no option to.
