# Changelog

Versions follow [Semantic Versioning](https://semver.org). Before 1.0, a minor version may change
the library API; `polyblood.v1` JSON and `polyblood.capture.v1` files only gain fields.

## Unreleased

- `feed` streams live books to another program as `polyblood.feed.v1` lines. Tokens can change while
  it runs, and a slow reader costs old books only.
- `Session.add` and `Session.remove`, `Feed.idle`, `Feed.add` and `Feed.remove`.

## 0.1.0

First public release: a read-only alpha for Linux x86-64.

- Exact decimal prices, shares and money. No floating point touches a market figure.
- Order books that follow upstream's epoch and sequence rules, apply each message all or nothing,
  and resynchronize after a gap.
- One session engine for live data and replay. Captures seal every book, and replay checks the seals.
- Market and event search, listing and lookup; books, quotes, liquidity, fill estimates with taker
  fees, price history and public trades.
- `watch` with a live terminal screen, `record`, `replay`, `bench` and `doctor`.
- Versioned JSON for every command, and stable exit codes.

Known limits: one prebuilt platform, AWS-LC (C) for TLS, and a toolchain that is itself pre-alpha.
See `docs/implementation-status.md`.
