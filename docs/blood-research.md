# Can Blood carry this project?

Blood calls itself early pre-alpha, so each need was tried before the design relied on it. Studied:
release v0.0.28 (`c3b7430`) and development commit `b22d82a`.

**Yes, with two C components at the edge.** HTTPS, WebSocket, JSON, files, signals, tests and
benchmarks all worked. TLS uses AWS-LC, and the live screen uses libc's terminal interface.

What helped most:

- **Capabilities.** `caps: []` turns "the core does no I/O" from a promise into a compile error.
- **Linear types.** Sockets and files cannot leak on an error path.
- **Services.** The program and its tests run the same code with different providers.
- **Exact JSON numbers.** The parser hands back the original digits.
- **Speed of iteration.** A check of all packages takes about two seconds.

What cost time is in [language limitations](language-limitations.md). The evidence for each
capability is in [Blood capabilities](blood-capabilities.md).
