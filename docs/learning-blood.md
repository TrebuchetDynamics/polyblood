# Learning Blood from this repository

Twenty short lessons. Each one points at code that runs here. They assume you know one systems
language and use Blood 0.0.28.

1. **A package declares what it may touch.** `core/package.blood` says `caps: []`, so no function in
   `core` can open a file, read a clock or use the network. The compiler refuses it, not a reviewer.
2. **Effects are in the signature.** `Feed.next` in `net/feed.blood` lists `needs { std.sys.Net,
   std.sys.Clock, .. }`. Reading that line tells you everything the function can reach.
3. **The caller supplies services.** `app/main.blood` has the `provide { .. }` block that picks real
   DNS, TLS and HTTP. Library code never chooses.
4. **So tests swap them without mocks.** `net/rest_tests.blood` provides `http.Client.Stub` and calls
   the same `book` function the program calls.
5. **Failures are typed.** `parse_micro` in `core/num.blood` `fails { NumError }`. `?` passes a
   failure on, `catch { .. }` handles it, `try f()` turns it into a `Result`.
6. **Postfix `catch` covers the arguments.** `decode(get(url)?) catch { .. }` also catches `get`'s
   failure. `net/rest.blood` binds `let body = get(..)?` first for that reason.
7. **Refinement types carry a rule.** `Price` in `core/num.blood` is built on a `u64` that cannot
   exceed one dollar, so an impossible price has nowhere to exist.
8. **Arithmetic traps on overflow.** Wrapping has to be asked for: `Rng.next` in
   `core/synthetic.blood` is marked `@overflow(wrap)`.
9. **Wide arithmetic is built in.** `mul_wide` and `std.u64.div_rem_wide` give `core/num.blood` exact
   128-bit products without floating point.
10. **Values move; borrows are the default.** A plain parameter is a read-only view, `mut` lets the
    function change it, `move` takes it. Compare `Book.best`, `Book.set` and `Feed.close`.
11. **`Copy` is opt-in.** Small values such as `Level` derive it. `Market` holds strings, so copying
    one is a visible `.clone()`.
12. **`linear` means exactly once.** `Feed` and `Recorder` own a socket and a file. Forgetting to
    close one on an error path does not compile.
13. **Linear values in an `Option` are taken out first.** `put_back` in `net/feed.blood` shows the
    pattern, and why the compiler insists on a plan for the value being replaced.
14. **Enums with payloads model states.** `Sync` in `core/session.blood` says *why* a book is not
    live: `.Gap { expected, got }` carries both numbers.
15. **`match` must cover everything.** Adding a `DropReason` breaks `DropReason.label` until it has a
    word, which is the point.
16. **Pull parsing avoids allocation.** `core/wire.blood` walks a frame with `std.json.Pull` and keeps
    `Span`s into the original text instead of copying strings.
17. **`@derive(std.Json)` writes the encoder.** Every document in `app/output.blood` is a plain struct.
18. **Tests sit beside code and can take random input.** `test "name" (seed: u64, ..)` in
    `core/book_tests.blood` runs several seeds and shrinks a failure.
19. **State machines are easiest to test without I/O.** `core/link.blood` decides when to ping,
    give up or retry from a number passed in. Its tests cover hours in microseconds.
20. **C is allowed, at the edge, in writing.** `allow_ffi: true` appears on two dependencies in
    `app/package.blood`, and only `main` may provide what they need.

Next: `scripts/blood guide language`, then `effects` and `testing`.
