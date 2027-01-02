# 011: Other programs get a process, not a library

Status: accepted, 2027-01-02.

**Context.** Programs in other languages want live books. Blood has no stable library interface for them, and a fault here must not take the host program down.

**Decision.** `feed` speaks JSON Lines over standard input and output. It reads the book from the session only when the pipe has room, so it needs no queue of books, and it treats the end of its input as the end of its life.

**Consequences.** This keeps decision 006: still one thread. Unlike `watch`, a slow reader no longer costs the connection, only old books. Notices do wait in a queue, which is bounded by ending the feed. Nothing is read while a connection is being made, so that is limited to five seconds.
