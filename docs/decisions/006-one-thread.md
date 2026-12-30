# 006: One thread and no internal queue

Status: accepted, 2026-12-30.

**Context.** A queue between reader and consumer needs a size and a rule for overflow.

**Decision.** The caller pulls frames. A slow caller leaves them in the socket, where TCP slows the sender.

**Consequences.** Nothing can be dropped silently and memory stays bounded. A very slow consumer loses the connection and starts again from a snapshot.
