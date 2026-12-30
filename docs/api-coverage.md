# API coverage

| Service | Endpoint | Command | Library |
|---|---|---|---|
| Gamma | `/public-search` | `search` | `search` |
| Gamma | `/markets/keyset` | `markets list` | `markets` |
| Gamma | `/markets/{id}`, `/markets/slug/{slug}` | `markets show`, `resolve` | `market` |
| Gamma | `/markets?clob_token_ids=` | used by `estimate` and `watch` | `market_of_token` |
| Gamma | `/events/keyset` | `events list` | `events` |
| Gamma | `/events/{id}`, `/events/slug/{slug}` | `events show`, `resolve` | `event` |
| CLOB | `/book` | `book`, `quote`, `spread`, `liquidity`, `estimate` | `book` |
| Data v2 | `/v2/prices-history` | `history` | `history` |
| Data v2 | `/v2/trades` | `trades` | `trades` |
| Stream | market channel | `watch`, `record` | `Feed` |

**Not covered:** holders, positions, activity, leaderboards, comments, tags, series, sports, batch
book requests, and everything that needs an account.
