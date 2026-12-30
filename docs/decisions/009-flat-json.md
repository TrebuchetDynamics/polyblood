# 009: Flat, versioned JSON

Status: accepted, 2026-12-30.

**Context.** Scripts and agents need output that does not shift under them.

**Decision.** Each document carries `schema` and `kind` beside its data. Decimals are strings, and unknown is null.

**Consequences.** The shape differs from the `ok`/`data` envelope of the sibling projects. A stream line and a single document read the same way.
