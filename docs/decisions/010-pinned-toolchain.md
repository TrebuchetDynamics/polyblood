# 010: Pin the toolchain by checksum

Status: accepted, 2026-12-30.

**Context.** Blood is pre-alpha and changes often.

**Decision.** One exact version, installed inside the checkout and checked against a SHA-256 in the script.

**Consequences.** Builds are repeatable. Upgrades are deliberate, and each needs the full checks.
