# Upstream protocols

What Polyblood relies on, checked against the live service on 2026-12-30.

| Service | Host | Used for |
|---|---|---|
| Gamma | `gamma-api.polymarket.com` | search, markets, events |
| CLOB | `clob.polymarket.com` | book snapshots |
| Data API v2 | `data-api.polymarket.com/v2` | price history, public trades |
| Market channel | `wss://ws-subscriptions-clob.polymarket.com/ws/market` | live books |

## Market channel

- Subscribe with `{"assets_ids":[..],"type":"market","custom_feature_enabled":true}`. The first
  answer is an array of `book` snapshots.
- Send the text `PING` every 10 seconds. The server answers `PONG`.
- `epoch` and `seq` number each token's stream, on snapshots and on every entry of a `price_change`.
- Sizes are absolute. Zero removes a level.
- A frame can hold changes for the opposite outcome's token. They are counted and ignored unless
  that token is tracked too.
- To rebuild one book, unsubscribe and subscribe its token.

## Details that are easy to get wrong

- `outcomes`, `outcomePrices` and `clobTokenIds` are JSON arrays *inside strings*. Polyblood refuses
  to pair labels with tokens when the lengths differ, and never assumes index 0 is "Yes".
- Token ids are 256-bit decimals. They stay text everywhere.
- The best level is last on both sides of a snapshot.
- An empty side is reported as a best bid of 0 or a best ask of 1.
- `last_trade_price` can be an empty string.
- `/v2/trades` includes wallet addresses and names. Polyblood drops them.

## Fees

The published taker fee is `shares x rate x price x (1 - price)`, rounded to five decimals, with the
rate from each market's `feeSchedule`. Polyblood applies it only when the schedule's exponent is 1.
Anything else is reported as `unavailable`, never as zero.

## Limits

Upstream documents per-host limits, for example 1,500 book requests in 10 seconds. Polyblood sends
one request at a time, tries at most three times, and honours `Retry-After` up to 30 seconds.
