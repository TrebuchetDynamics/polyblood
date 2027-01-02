# Testing

`scripts/check` runs everything CI runs, offline.

| Layer | Where | Covers |
|---|---|---|
| Unit | `*_tests.blood` beside the code | numbers, books, sequencing, link timing, decoding, rendering |
| Property | `core/book_tests.blood`, `core/num_tests.blood` | random operations against a naive model, with shrinking |
| Fuzz | `core/robustness_tests.blood` | damaged frames, metadata and captures never stop the program |
| Replay | `core/replay_tests.blood` | live and replay equality, tampering |
| Process | `tests/test_cli.py` | the built program against `tests/server.py`: outages, gaps, drops, garbage, a real pseudo-terminal, recording limits and parts, exit codes, JSON fields |
| Feed | `tests/test_feed.py` | `polyblood feed` as another program sees it: commands, pace, slow readers, endings, and recovery from each upstream fault |
| Documents | `tests/test_docs.py` | links, commands and options in these pages |
| Live | `scripts/live-test` | the real service; only when you run it |

Run one process test with `python3 tests/test_cli.py gap`. Set `POLYBLOOD_BIN` to test another build.
