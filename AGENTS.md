# Notes for coding agents

Polyblood is a read-only Polymarket SDK and CLI in Blood 0.0.28. Blood changes quickly and is poorly
represented in training data: trust the compiler and `scripts/blood guide`, not memory.

## Commands

```sh
scripts/bootstrap                      # once
scripts/blood check core net app       # fast; run after every edit
scripts/blood test core                # one package's unit tests
scripts/blood build --release app -o build/polyblood
python3 tests/test_cli.py [substring]  # process tests, offline; build first
python3 tests/test_feed.py [substring] # the same for `polyblood feed`
scripts/check                          # everything CI runs
```

## Map

| Path | Holds | May not |
|---|---|---|
| `core/` | numbers, book, wire decoding, session, link policy, capture, replay, estimates | do any I/O (`caps: []`) |
| `net/` | REST calls and the feed driver | make market decisions |
| `app/` | arguments, output, live screen, benchmarks | hold market rules |
| `tests/` | the built program against a loopback server | reach the internet |

## Rules

- Never add wallet, signing, credential or order code.
- Never use floating point for a market figure, or zero for an unknown one.
- `Session.apply` is the only way a book changes. Live and replay both go through it.
- Within one message, a token's changes apply all together or not at all.
- After changing a command, regenerate the committed list:
  `build/polyblood capabilities --json > capabilities.json`.
- Do not edit a benchmark number by hand.

## Blood traps met here

- Postfix `catch` also catches failures in the call's arguments. Bind the arguments first.
- A `linear` value must be consumed on every path. Take it out of an `Option` with
  `std.mem.replace`; see `put_back` in `net/feed.blood`.
- C services can be provided only in `main` itself.
- `"$x"` on an enum prints its type name. Give it a `label` if people or files will see it.
- `$` starts interpolation. Write `$$` for a dollar sign.

## Using the program from an agent

Run `polyblood capabilities --json` and `polyblood schema list --json` first. Pass `--json`, read
decimals as strings, and branch on the exit code or `error.code`. Check `synchronized` and `stale`
before using a streamed book.
