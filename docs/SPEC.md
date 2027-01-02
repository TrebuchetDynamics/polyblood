# Specification

"Must" statements, and where each is tested.

| # | Requirement | Test |
|---|---|---|
| 1 | Prices, shares and money must be exact decimals; a seventh decimal place is refused, not rounded | `core/num_tests.blood` |
| 2 | A malformed frame must change no book | `core/session_tests.blood` |
| 3 | A token's changes in one message must apply all together or not at all | `core/session_tests.blood` |
| 4 | A gap, epoch change or lost numbering must mark the book unusable at once and trigger a new snapshot | `core/session_tests.blood`, `tests/test_cli.py` |
| 5 | Frames of an old connection must not touch the current books | `core/session_tests.blood` |
| 6 | The book must equal a naive model after any sequence of operations | `core/book_tests.blood` |
| 7 | An estimate must add up exactly and report what was left unfilled | `core/estimate_tests.blood`, `tests/test_cli.py` |
| 8 | Unknown fee terms must be reported as unavailable, never as zero | `core/market_tests.blood`, `tests/test_cli.py` |
| 9 | Replay must rebuild the recorded books and fail at the first damaged record | `core/replay_tests.blood`, `tests/test_cli.py` |
| 10 | Recording must never replace a file, and an interrupted recording must be sealed | `tests/test_cli.py` |
| 11 | Retries must be bounded, spread out, and honour `Retry-After` | `core/link_tests.blood`, `tests/test_cli.py` |
| 12 | Cleartext must be refused except on loopback | `tests/test_cli.py` |
| 13 | Upstream text must not reach a terminal with control characters | `app/live_tests.blood`, `tests/test_cli.py` |
| 14 | The live screen must restore the terminal | `tests/test_cli.py` |
| 15 | `core` must perform no I/O | compiler, through `caps: []` |
| 16 | `feed` must never drop a status or the newest book, must keep memory bounded, and must end with its input | `tests/test_feed.py` |
| 17 | After any gap, drop, silence or bad frame, `feed` must mark the book stale until a new snapshot arrives | `tests/test_feed.py` |
| 18 | A recording must stop, sealed, at its size limit and before the disk is full | `tests/test_cli.py` |
| 19 | Each part of a split recording must replay and verify by itself, compressed or not | `core/replay_tests.blood`, `tests/test_cli.py` |
| 20 | `feed` must write no files | `tests/test_feed.py` |

Limits: 16 MiB per response, 4 MiB per frame, 16 MiB per capture line, prices from 0 to 1 dollar,
10^12 shares per level.
