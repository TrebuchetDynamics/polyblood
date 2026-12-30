# Where the time goes

Per change, about 0.24 µs is JSON decoding, 0.17 µs is the book, and the rest is sequence checks and
bookkeeping.

- **Decoding** reads each frame once and copies no strings. Fields are matched by length first.
- **The book** is two sorted arrays per side with the best level last, because changes cluster near
  the best price. The long tail in the latency table is inserts far from it, which move more memory.
- **A dense array** with one slot per tick updates in about 1 ns instead of 110 ns
  (`experiments/blood/ladder`). It would cut a change's total cost by about a quarter. It would also
  need rebuilding on every tick change and special handling for off-grid prices. Live traffic on 30
  busy tokens was under 400 changes a second, so [the simpler layout stays](decisions/004-sorted-ladder.md).
- **Memory** for 30 live books stayed under 8 MB resident. See
  [implementation status](implementation-status.md).
