# Third-party notices

The `polyblood` executable contains code from these projects. Their licence texts are in
[`licenses/`](licenses).

| Component | How it is used | Licence |
|---|---|---|
| [Blood](https://github.com/anomalyco/blood) 0.0.28 standard library and `http`, `tls`, `terminal` packages | compiled in | MIT, plus the notices in `Blood-THIRD-PARTY-NOTICES.md` |
| [AWS-LC](https://github.com/aws/aws-lc) 5.19.0 | linked statically for TLS | Apache-2.0 or ISC, plus inherited OpenSSL and BoringSSL terms |

The Rust reference benchmark, which is not shipped, uses `serde` and `serde_json` (MIT or Apache-2.0).
