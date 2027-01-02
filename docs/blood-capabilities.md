# Blood capabilities

What this project needed from Blood 0.0.28, and what was observed on Linux x86-64.

- **VERIFIED_NATIVE**: works here in Blood code.
- **VERIFIED_FFI**: works here through a C library.
- **UNTESTED**: Blood documents it; this project has not tried it.

| Need | Status | Evidence |
|---|---|---|
| 128-bit intermediate arithmetic | VERIFIED_NATIVE | `core/num.blood` |
| Refinement types | VERIFIED_NATIVE | `Price` in `core/num.blood` |
| Allocation-light JSON reading | VERIFIED_NATIVE | `core/wire.blood` |
| Derived JSON writing | VERIFIED_NATIVE | `app/output.blood` |
| DNS, TCP, HTTP/1.1 client | VERIFIED_NATIVE | `net/rest.blood` |
| Retry, backoff, `Retry-After` | VERIFIED_NATIVE | `tests/test_cli.py` |
| WebSocket client | VERIFIED_NATIVE | `net/feed.blood` |
| TLS 1.3 | VERIFIED_FFI | AWS-LC through `tls.awslc` |
| Raw terminal mode | VERIFIED_FFI | libc through `terminal` |
| Free disk space | VERIFIED_FFI | libc's `fstatvfs`, in `app/disk.blood` |
| Gzip, both ways | VERIFIED_NATIVE | `app/recorder.blood`, `app/capture_file.blood` |
| Exclusive file creation and sync | VERIFIED_NATIVE | `app/recorder.blood` |
| Signals | VERIFIED_NATIVE | `app/live.blood` |
| Command-line parsing from types | VERIFIED_NATIVE | `app/args.blood` |
| Seeded tests with shrinking | VERIFIED_NATIVE | `core/book_tests.blood` |
| Stubbed HTTP in tests | VERIFIED_NATIVE | `net/rest_tests.blood` |
| Capability limits per package | VERIFIED_NATIVE | `core/package.blood` |
| Tasks and threads | UNTESTED | one thread was enough |
| Blood's own TLS | UNTESTED | |
| macOS, Windows, WebAssembly targets | UNTESTED | |
