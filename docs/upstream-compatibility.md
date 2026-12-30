# Upstream compatibility

Checked live on 2026-12-30. Polymarket can change its API without notice.

- **New fields and event types** are ignored. The session counts event types it does not know.
- **Missing optional fields** become `null`.
- **A missing required field** gives a `PROTOCOL` error naming it. In a list, the item is skipped and
  counted in `malformed`.
- **If sequence numbers disappear**, the book is marked `SequenceLost`, not trusted silently.

`scripts/live-test` checks the live service on demand. It reaches every host, records eight active
markets, replays them, and compares best prices with the ones upstream reports. The `Live` GitHub
workflow runs the same script and starts only by hand.
