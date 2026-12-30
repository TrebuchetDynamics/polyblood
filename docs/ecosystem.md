# Sibling projects

Trebuchet Dynamics maintains four Polymarket tools. Compared at these commits on 2026-12-30:

| | Polyblood | [Polyrover](https://github.com/TrebuchetDynamics/polyrover) | [Polydart](https://github.com/TrebuchetDynamics/polydart) | [Polygolem](https://github.com/TrebuchetDynamics/polygolem) |
|---|---|---|---|---|
| Commit | this one | `5c74e92` | `b8ec18e` | `9e9bc8c` |
| Language | Blood | Rust | Dart | Go |
| Best for | verified live books and replay | public research and accounts from Rust | Flutter, web and server apps | trading from Go |
| Can sign or trade | no | not in the default build | behind explicit gates | yes |
| Public account data | no | yes | yes | yes |

Choose Polyblood when you need to prove what a book looked like. Choose another when you need
accounts, trading, a published package or a mature language.

The JSON differs too: Polyrover and Polygolem wrap results in an `ok`/`data` envelope, while
Polyblood puts `schema` and `kind` beside the data. Code is not shared between the projects.
