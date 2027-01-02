# 012: Recordings have limits, and parts that stand alone

Status: accepted, 2027-01-02.

**Context.** Thirty busy tokens write close to 29 GB a day. A forgotten recording could fill the disk of a machine that does other work.

**Decision.** A recording stops at 1 GB, or when less than 1 GB is free, unless told otherwise. It can be split into parts and compressed. A later part begins with every book as a `book` message, which replay applies through the same session as any frame.

**Consequences.** Long recordings now need `--max-mb`. Stopping at a limit exits with 5, so a script cannot mistake a short recording for a complete one. Losing one part does not spoil the others. Blood's library does not report free disk space, so `app` calls one C function, `fstatvfs`.
