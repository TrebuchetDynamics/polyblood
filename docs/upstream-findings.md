# Upstream findings

Notes for possible reports. None has been sent to another project.

## Blood

- **GNU ld aliased as `ld.lld` breaks linking.** If `ld.lld` on `PATH` is really GNU ld, linking
  fails on `--threads=1`. `scripts/blood` steps around such an entry. Checking the program's version
  first would give a clearer message.

## Polymarket

Seen live on 2026-12-30; each is handled.

- `outcomes`, `outcomePrices` and `clobTokenIds` are JSON inside strings.
- A best price can be reported as 0 or 1 when that side is empty.
- Frames include changes for the opposite outcome's token.
- `hash` is empty on the stream.

In a check of 275,131 best prices that upstream reported beside its changes, every one equalled the
best price in Polyblood's rebuilt book.
