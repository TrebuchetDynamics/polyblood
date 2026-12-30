# 001: Read-only by design

Status: accepted, 2026-12-30.

**Context.** Trading needs keys, and keys change what a mistake costs.

**Decision.** No code for wallets, signing, credentials or orders exists in this repository, not even behind a flag.

**Consequences.** Users who trade need another tool. There is nothing here to steal.
