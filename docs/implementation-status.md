# Implementation status

Version 0.1.0, 2026-12-30.

| Area | State | Verified by |
|---|---|---|
| Search, listing, lookup | works | process tests; live |
| Books, quotes, liquidity, estimates | works | unit and process tests; live |
| History and trades | works | process tests; live |
| Live books and resynchronization | works | unit and process tests; live |
| Live screen | works | pseudo-terminal test |
| Record and replay | works | unit and process tests; live |
| JSON contracts | `polyblood.v1` | process tests |
| Linux x86-64 program | released | CI |
| macOS, Linux arm64 | not built or tested | |

## Fifteen minutes on the live service

On 2026-12-30 a development build shortly before the release recorded 30 active tokens for 900 seconds:

| | |
|---|---|
| Frames | 289,715 |
| Changes to the 30 books | 400,624, about 445 a second |
| Replay | every book matched its seal |
| Best prices upstream reported beside its changes | 275,131, all equal to the rebuilt books |
| Memory | at most 7.9 MB resident, with no upward trend |
| Processor time | about 15 seconds |
| Capture size | 308 MB, about 20 MB a minute |
| Reconnects and gaps | none |

## Known limits

- TLS is AWS-LC, a C library.
- Gaps, drops and bad frames were tested against a local server. None occurred on the live service
  while testing, so recovery has not been seen there.
- Command-line parse errors are plain text, even with `--json`.
- Search returns active events only.
- No independent security review has been done.
