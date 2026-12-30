# Blood limitations met here

Observed with 0.0.28. They may be fixed in later versions.

- **The language is pre-alpha.** Expect breaking changes. The toolchain is pinned by version and
  checksum.
- **Little outside knowledge exists.** The built-in guide and the compiler's messages are the best
  sources, and they are good.
- **`try` wraps one error type.** A call that can fail in two ways needs a `catch` naming each. That
  is why `app/query.blood` has the small adapters `net`, `file` and `num`.
- **No catch arm binds a whole error type** when several are possible.
- **Capturing closures cannot be stored** in a variable, only passed along.
- **`?` on an `Option`** works only in functions that return one, so tests need a helper.
- **C services are provided only in `main`**, which shapes how a program is laid out.
- **HTTP needs broad capabilities.** `net` must accept the process and scheduler capabilities its
  HTTP dependency declares, although it starts no process itself.
- **It needs a recent CPU.** The default build targets AVX2-class x86-64.
- **Clang and LLD are required** to build native programs.
