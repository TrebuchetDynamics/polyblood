# 004: Sorted arrays for the book

Status: accepted, 2026-12-30.

**Context.** Three layouts were measured on the same operations in `experiments/blood/ladder`: sorted arrays with binary search took about 110 ns, a scan from the best price about 119 ns, and a dense tick array about 1 ns.

**Decision.** Use sorted arrays with binary search.

**Consequences.** A change costs about a quarter more in total than it could. In return, any price and any tick change works with no special case. Revisit this if real traffic ever approaches a million changes a second.
