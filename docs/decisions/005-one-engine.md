# 005: One session engine for live and replay

Status: accepted, 2026-12-30.

**Context.** Two implementations of the same rules drift apart.

**Decision.** `Session.apply` is the only way a book changes. Replay feeds it the recorded bytes, times and generations.

**Consequences.** A bug reported with a capture can be reproduced exactly. Refused frames have to be recorded too.
