# Blood experiments

Questions asked before and during the build, with where the answer now lives. Most began as throwaway
programs. When the answer became product code with a test, that code is the better evidence, so the
throwaway was not kept.

| # | Question | Answer | Evidence |
|---|---|---|---|
| 1 | Can a pinned toolchain be installed without root? | yes | `scripts/bootstrap` |
| 2 | Does a small program build quickly? | yes: 0.4 s, 158 KB, libc only | first trial |
| 3 | Are 128-bit products exact? | yes | `core/num_tests.blood` |
| 4 | Can a type refuse a price above one dollar? | yes | `core/num.blood` |
| 5 | Does overflow trap? | yes, unless marked `@overflow(wrap)` | `core/synthetic.blood` |
| 6 | Does JSON keep a number's exact text? | yes | `core/market_tests.blood` |
| 7 | Can a frame be read without copying strings? | yes, with a pull parser and spans | `core/wire.blood` |
| 8 | Are long token ids safe? | yes, as text | `core/market_tests.blood` |
| 9 | Which book layout is fastest? | dense array; sorted arrays chosen anyway | [`ladder`](ladder/main.blood) |
| 10 | Do random tests shrink failures? | yes | `core/book_tests.blood` |
| 11 | Does HTTPS work against Polymarket? | yes: a 4 KB book in 208 ms | `net/rest.blood` |
| 12 | Can HTTP be stubbed in a test? | yes | `net/rest_tests.blood` |
| 13 | Does a WebSocket survive a read timeout? | yes: a timeout is an ordinary result | `net/feed.blood` |
| 14 | Are ping, snapshot and changes as documented? | yes; `epoch` and `seq` are live | `docs/protocols.md` |
| 15 | Can the compiler enforce that core does no I/O? | yes | `core/package.blood` |
| 16 | Can a socket leak on an error path? | no: `linear` refuses to compile it | `net/feed.blood` |
| 17 | Can a file be created only if absent? | yes | `app/recorder.blood` |
| 18 | Can Ctrl-C end a recording cleanly? | yes | `tests/test_cli.py` |
| 19 | Does the terminal recover after the live screen? | yes | `tests/test_cli.py` |
| 20 | Where is C unavoidable? | TLS and raw terminal mode, for now | `app/package.blood` |

Run the one that is still a separate program:

```sh
scripts/blood build --release experiments/blood/ladder -o build/ladder && build/ladder
```
