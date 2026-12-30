# Security

Report a vulnerability privately through
[GitHub's advisory form](https://github.com/TrebuchetDynamics/polyblood/security/advisories/new) or
by writing to contact@trebuchetdynamics.com. Please do not open a public issue first. The latest
release is the only supported version.

## What Polyblood can and cannot do

- It has no wallet, key, signature, login or order code. There is no credential to leak.
- It sends requests only to Polymarket's public hosts, or to the hosts you configure. It has no
  telemetry and no update check.
- TLS certificates are always checked. Cleartext is accepted only for `127.0.0.1`, for tests.
- `core` declares `caps: []`: the compiler refuses any file, network, clock or environment access
  in the code that parses and computes.
- Responses, frames, lines and retries are bounded. Control characters in upstream text are removed
  before anything is printed.
- Captures hold public frames and timing. They hold no headers and no environment values.

## What it trusts

- **AWS-LC**, a C library, for TLS. It runs with the full rights of the process.
- **The terminal's raw mode**, through libc, only for the live screen.
- **The Blood compiler**, which is early pre-alpha. `scripts/bootstrap` checks its SHA-256.
- **Polymarket's data.** Sequence numbers reveal lost messages, not dishonest ones.

A book digest detects accidents. It is a 64-bit FNV-1a value, not a signature.
