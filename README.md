<p align="center">
  <img src="docs/assets/polyblood.svg" width="720" alt="Polyblood: Polymarket at native speed">
</p>

# Polyblood

**Polymarket at native speed.** A read-only Polymarket SDK and command-line program written in
[Blood](https://github.com/anomalyco/blood).

It finds markets, follows live order books, estimates fills with exact arithmetic, and records
sessions that replay to exactly the same books. There are no wallets, keys, accounts or orders
anywhere in it.

> **Alpha.** The program works and is tested, but Blood itself is early pre-alpha and the library API
> may change. This is an independent project by Trebuchet Dynamics, not affiliated with Polymarket or
> with the Blood project. Nothing it prints is financial advice.

## Install

Linux x86-64 with glibc 2.36 or newer (Debian 12, Ubuntu 24.04, Fedora 37) and an AVX2-class CPU:

```sh
curl -fLO https://github.com/TrebuchetDynamics/polyblood/releases/download/v0.1.0/polyblood-v0.1.0-linux-x86_64.tar.gz
curl -fLO https://github.com/TrebuchetDynamics/polyblood/releases/download/v0.1.0/polyblood-v0.1.0-linux-x86_64.tar.gz.sha256
sha256sum -c polyblood-v0.1.0-linux-x86_64.tar.gz.sha256
tar -xzf polyblood-v0.1.0-linux-x86_64.tar.gz
./polyblood-v0.1.0-linux-x86_64/polyblood doctor --network
```

Or build it, with Clang 16 or newer and LLD installed:

```sh
git clone https://github.com/TrebuchetDynamics/polyblood && cd polyblood
scripts/bootstrap
scripts/blood build --release app -o build/polyblood
```

## Use

```sh
polyblood markets list --active --order volume24hr -n 5
polyblood search "world cup"
polyblood book TOKEN
polyblood estimate buy TOKEN --shares 500
polyblood watch TOKEN
```

`TOKEN` is an outcome's token id, which the first two commands print.

```console
$ polyblood estimate buy TOKEN --shares 500
Louisville vs. Auburn
buy 500 shares of Louisville
  filled    500 shares
  cost      $0.5 before fees
  average   0.001   worst 0.001   impact 0
  taker fee $0.02498 (estimated)
An estimate from visible orders at one moment. It is not a trade or a promise.
```

Replay the real five-second recording in this repository, without a network:

```sh
polyblood replay examples/sample.ndjson
```

Record a session, then prove that replaying it gives the same books:

```sh
polyblood record TOKEN -o session.ndjson --seconds 60
polyblood replay session.ndjson --verify
polyblood replay session.ndjson --until-ms 30000 --buy 100
```

Give live books to another program, over standard input and output:

```sh
polyblood feed
```

Every command takes `--json`. The [CLI guide](docs/cli.md) covers the rest.

## Why trust the numbers

- **Exact.** Prices, shares and money are integers underneath. A fee it cannot determine is
  `unavailable`, not zero.
- **In sync, or it says so.** Books follow Polymarket's sequence numbers. After a gap, the book is
  marked stale and rebuilt from a new snapshot.
- **Checked against upstream.** In a 15-minute recording of 30 live tokens, all 275,131 best prices
  that Polymarket reported beside its changes equalled the rebuilt book's.
- **Replayable.** Live data and replay run the same code. A recording ends with a digest of every
  book, and replay fails if one differs.

## How fast

About 0.5 µs from raw frame text to an updated book on a Ryzen 9 5900X, or roughly two million
changes a second on one thread. The same work takes about 0.3 µs in Rust with `serde_json` and
2.4 µs in Go with its standard library. [Method and caveats](docs/benchmarking.md).

## What is Blood and what is not

Parsing, books, HTTP, WebSocket, JSON, the command line and the drawing are Blood. TLS is
[AWS-LC](https://github.com/aws/aws-lc), a C library, linked statically. The live screen uses libc's
terminal interface, and a recording asks libc for free disk space.

The part that computes, `core`, declares no capabilities, so the compiler guarantees that it cannot
touch a file, a clock or the network.

## Documents

| For | Read |
|---|---|
| Users | [CLI](docs/cli.md) · [Estimates](docs/estimates.md) · [Troubleshooting](docs/troubleshooting.md) |
| Scripts and agents | [Feed](docs/feed.md) · [JSON contracts](docs/json-contracts.md) · [Capture format](docs/recording-format.md) · [`capabilities.json`](capabilities.json) · [`AGENTS.md`](AGENTS.md) |
| Developers | [SDK](docs/sdk.md) · [Architecture](docs/architecture.md) · [Specification](docs/SPEC.md) · [Decisions](docs/decisions/README.md) · [Testing](docs/testing.md) |
| Learning Blood | [Twenty lessons](docs/learning-blood.md) · [What works](docs/blood-capabilities.md) · [What hurts](docs/language-limitations.md) |
| Everyone | [Status](docs/implementation-status.md) · [Roadmap](docs/roadmap.md) · [Sibling projects](docs/ecosystem.md) |

## License

[MIT](LICENSE). The program includes [third-party code](THIRD_PARTY_NOTICES.md).
