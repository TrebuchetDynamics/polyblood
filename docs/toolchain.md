# Toolchain

| Tool | Version | For |
|---|---|---|
| Blood | exactly 0.0.28 | everything |
| Clang and LLD | 16 or newer; tested with 18.1.3 | linking and the TLS shim |
| Python | 3.9 or newer | process and document tests |
| Cargo, Go, jq | any recent | `benchmarks/compare` only |

`scripts/bootstrap` downloads Blood from its GitHub release, checks a SHA-256 written in the script,
and unpacks it into `.toolchain/` in this checkout. `scripts/blood` runs that copy. `package.lock`
pins the Blood packages.

To upgrade: change `toolchain` in `workspace.blood` and the version and checksums in
`scripts/bootstrap`, run `scripts/bootstrap` and `scripts/blood pkg lock`, then `scripts/check` and
`benchmarks/compare`.

The released program needs Linux x86-64 with glibc 2.34 or newer and an AVX2-class CPU. It loads no
library except libc.
