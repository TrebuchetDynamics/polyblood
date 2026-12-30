# 002: Three packages with different capabilities

Status: accepted, 2026-12-30.

**Context.** Blood checks capabilities per package.

**Decision.** `core` declares none. `net` holds the clients and `app` the program.

**Consequences.** Market rules cannot do I/O by accident. The feed driver passes times into the core instead of letting it read a clock.
