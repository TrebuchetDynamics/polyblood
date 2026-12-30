# 008: Captures are JSON lines with seals

Status: accepted, 2026-12-30.

**Context.** A recording should be readable without this program and should prove itself.

**Decision.** One JSON object per line, holding the raw frame. The last line seals every book with a digest.

**Consequences.** Files are larger than a binary format, and compress well with ordinary tools. Damage is found at the record where it happened.
