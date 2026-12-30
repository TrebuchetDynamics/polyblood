# Using the library

There are two packages. `polyblood` parses and computes and cannot do I/O. `polyblood_net` talks to
Polymarket. Both are source packages in this repository; no package registry carries them.

- `examples/replay` uses the first alone.
- `examples/quote` makes one live request.

```sh
scripts/blood run examples/replay
scripts/blood run examples/quote -- TOKEN_ID
```

## `polyblood`

| Type | For |
|---|---|
| `Price`, `Shares`, `Money` | exact decimals; `parse` and `to_text` |
| `Book` | `best`, `top`, `level`, `liquidity`, `estimate`, `digest` |
| `Session` | several books fed by raw frames through `apply` |
| `Link` | when to connect, ping, give up and retry |
| `CaptureWriter`, `Replay` | write and check captures |
| `Market`, `MarketGroup` | Gamma metadata; `Market.fees` gives the fee terms |

## `polyblood_net`

`search`, `markets`, `events`, `market`, `event`, `market_of_token`, `book`, `history` and `trades`
each send one request through the `http.Client` you provide. That makes retries, stubs and
transports your choice; `default_retry` is a sensible policy.

`Feed` is the live stream. Call `next` in a loop, read `feed.session` between calls, and finish with
`Feed.close`. It is `linear`, so the compiler makes sure you do.

## Before you rely on it

The API may change before 1.0. A `Feed` belongs to one thread.
