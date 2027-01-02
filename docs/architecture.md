# Architecture

```mermaid
flowchart LR
  gamma[Gamma REST] --> net
  clob[CLOB REST] --> net
  data[Data API] --> net
  ws[Market WebSocket] --> net
  net["net: bytes and clocks"] --> core
  file[Capture file] --> core
  core["core: numbers, book, session (no I/O)"] --> app
  app["app: commands, JSON, live screen"] --> out[stdout, terminal, capture]
```

| Package | Name | Capabilities |
|---|---|---|
| `core` | `polyblood` | none |
| `net` | `polyblood_net` | clock, files, network, process, random, scheduler, as its HTTP dependency requires |
| `app` | `polyblood_cli` | everything `main` provides, including the two C components |

## One frame's journey

1. `Feed.next` reads one text frame. It stamps it with a monotonic time and the connection's
   generation.
2. `Session.apply` decodes the whole frame. If any part is malformed, no book changes.
3. For each token it checks every sequence number, side, price and size in the message first, and
   only then changes the book.
4. The recorder writes the raw frame. The screen or the JSON writer reads the book.

Replay enters at step 2 with the same bytes, times and generations. That is why it can promise the
same books.

## Synchronization

A book is `Live` only while every message since its snapshot is accounted for.

| Seen | Result |
|---|---|
| next number | applied |
| a number already covered | skipped |
| a skipped number | `Gap`, then resubscribe and wait for a snapshot |
| a new epoch | `EpochChanged`, same recovery |
| numbering stops | `SequenceLost`, same recovery |
| a price outside 0 to 1, or a snapshot with duplicate levels | `Unusable`, same recovery |
| connection lost | `Awaiting`: levels stay readable but are marked stale |

## Threads, queues and memory

Everything runs on one thread, in a pull loop. There is no internal queue. If the reader is slow,
frames wait in the socket and TCP slows the sender; if it stays slow, the heartbeat ends the
connection and the books start again from a snapshot. `feed` never waits for its
reader and skips old books instead. Decode buffers are reused, and frames, lines
and responses have size limits.
