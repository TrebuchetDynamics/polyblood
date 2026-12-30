# Development

```sh
scripts/bootstrap
scripts/blood check core net app
scripts/blood test core
scripts/blood build --release app -o build/polyblood
scripts/check
```

`scripts/blood guide` prints the language guide, and `scripts/blood show --sig NAME` a signature.

**Adding a command:** add its arguments to `app/args.blood`, the work to `app/query.blood`, a view to
`app/output.blood`, and entries to `app/catalog.blood`. Regenerate `capabilities.json`, add a process
test, and document it in `docs/cli.md`.

**Releasing:** set the version in the three `package.blood` files, `net/rest.blood` and
`app/args.blood`; update the changelog; run `scripts/check` and `scripts/live-test`; push a tag such
as `v0.1.0`. The release workflow builds, checks and publishes a prerelease.
