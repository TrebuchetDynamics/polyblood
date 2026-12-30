# 007: AWS-LC for TLS

Status: accepted, 2026-12-30.

**Context.** Blood's HTTP client can use AWS-LC, a C library, or Blood's own TLS.

**Decision.** Use AWS-LC and say so wherever it matters.

**Consequences.** The network path rests on a widely used library. The program is not pure Blood, and AWS-LC supports TLS 1.3 only in this package.
