# Product requirements

**Problem.** People and agents who study Polymarket need its public data in a form they can trust:
exact numbers, books known to be in sync, and sessions they can replay. Most tools leave at least
one of those to the user.

**Users.** Researchers, dashboard and bot builders working with public data, coding agents, and
people learning Blood from a real program.

**Goals**

1. Exact market arithmetic, and no invented values.
2. Live books that say when they cannot be trusted.
3. Recordings that replay to the same books, with proof.
4. JSON stable enough to build on.
5. Performance claims anyone can reproduce.
6. Code a newcomer to Blood can learn from.

**Not goals.** Trading, signing, wallets, accounts, private streams, advice, price prediction, a
hosted service.

**Done for 0.1** means every command in [the CLI guide](cli.md) works against the live service, the
offline checks pass from a clean checkout, and a live recording replays to its seals.
