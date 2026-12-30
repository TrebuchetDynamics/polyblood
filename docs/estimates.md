# How fills are estimated

`estimate` walks the visible book from the best price until the order is filled, the limit price is
reached, or the book runs out.

- **Buy** takes asks, by shares or by a dollar budget. **Sell** takes bids, by shares.
- `gross_usd` is exact: the sum of price times shares, held in 128 bits.
- `average_price` is gross divided by filled shares, rounded half up at six decimals.
- `price_impact` is the distance from the best price to the worst price touched.
- A budget is spent before fees. Buying stops where one more millionth of a share would exceed it.
- `complete` is false when anything was left unfilled. `unfilled_shares` or `unspent_usd` says how much.
- A crossed book gives an error, not a number.

`fee_status` is `estimated` when the market's published terms apply, `not_applicable` for a fee-free
market, `unavailable` when the terms are missing or unfamiliar, and `excluded` with `--no-fees`.

An estimate ignores hidden liquidity, other traders, latency and rebates. It is not a quote or
advice.
