# Contributing

```sh
scripts/bootstrap   # installs the pinned Blood toolchain inside this checkout
scripts/check       # everything CI runs; offline after the first time
```

You need Linux x86-64, Clang 16 or newer with LLD, and Python 3.9 or newer for the process tests.

- **Scope.** Public market data only. Changes that sign, authenticate or trade are declined.
- **Numbers.** Prices, shares and money stay in the types from `core/num.blood`. Never parse them
  into floating point, and never turn a missing figure into zero.
- **Where code goes.** Market rules go in `core`, which cannot do I/O. Bytes and clocks go in `net`.
  Printing goes in `app`.
- **Tests.** A bug fix comes with a test that fails without it. Tests do not touch the internet;
  `scripts/live-test` does, and only when you run it.
- **Output.** JSON fields may be added. Renaming or removing one needs a new schema version.
- **Performance claims** need `benchmarks/compare` or `polyblood bench` output, the machine, and the
  unfavourable numbers too.
- **Commits** use `feat:`, `fix:`, `docs:`, `test:`, `perf:` or `chore:`.

New to Blood? Start with [`docs/learning-blood.md`](docs/learning-blood.md).
