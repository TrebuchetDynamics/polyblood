# Benchmarks

Measured on 2026-12-30: Ryzen 9 5900X, Linux 7.0, Blood 0.0.28, Clang 18.1.3. The machine was also
doing other work, with a load average between 8 and 20 on 24 threads, so treat small differences as
noise.

## This program

`polyblood bench`, median of 25 passes over 20,000 synthetic messages with 40,000 changes:

| Workload | Per operation | p50 | p99 | p99.9 |
|---|---|---|---|---|
| Set one level in a book | 173 ns | 50 ns | 2.2 µs | 2.9 µs |
| Decode one stream frame of two changes | 470 ns | | | |
| Estimate a buy across 31 levels, with fees | 238 ns | | | |
| Raw frame to updated book, per change | 456 ns | | | |
| Raw frame to updated book, one whole frame | | 641 ns | 3.2 µs | 4.4 µs |
| Replay one capture record | 2.4 µs | | | |

The design goals were a p99 under 100 µs and 50,000 changes a second. One thread handles about
2.2 million changes a second.

Single-operation times include about 20 ns of clock. Every pass must end on the expected book, or
the command exits with code 9.

## Against Rust and Go

`benchmarks/compare` runs the same work in three languages: parse a raw frame, check its sequence
numbers, convert its decimals exactly, update a sorted-array book. All three must end on the same
digest. Nanoseconds per change, three rounds:

| Implementation | Round 1 | Round 2 | Round 3 |
|---|---|---|---|
| Rust, `serde_json` | 288 | 316 | 316 |
| Polyblood | 449 | 488 | 497 |
| Go, `encoding/json` | 2396 | 2456 | 2432 |

**Rust is about 1.5 times faster here.** Go's figure mostly measures its standard JSON package;
faster ones exist. Rust and Go were built for this CPU, Polyblood for Blood's portable default;
building it natively made no measurable difference. The Rust and Go programs are small references,
not products: Polyblood's session also tracks statistics, best-price checks and other event types.

## What this does not measure

Network time dominates real use: one book request took about 200 ms from the test machine. Synthetic
traffic has short prices and a dense book.

## Reproduce

```sh
polyblood bench
polyblood bench replay session.ndjson
polyblood bench --export synthetic.ndjson
```

`benchmarks/compare` needs Cargo, Go and jq. The generator has a fixed seed; see
`core/synthetic.blood`.
