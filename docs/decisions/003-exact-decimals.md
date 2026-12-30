# 003: Integer millionths and 128-bit money

Status: accepted, 2026-12-30.

**Context.** Binary floating point cannot hold 0.1. Upstream uses at most six decimals.

**Decision.** Prices and shares are integers in millionths, and money is exact to 10^-12 dollars in 128 bits. More than six decimals is an error.

**Consequences.** Sums are exact and results do not depend on order. If upstream adds a seventh decimal, Polyblood reports it instead of rounding.
