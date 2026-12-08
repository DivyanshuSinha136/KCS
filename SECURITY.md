# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| 2.6.x | yes |
| older | no |

## Reporting a vulnerability

Please **do not open a public issue** for a security problem.

Use GitHub's private reporting: open the repository's **Security** tab, choose **Report a vulnerability**, and describe the problem. Include the `kcs version`, your OS, and steps or a small `.kc` file or package that reproduces it.

You can expect an acknowledgement within a week. Once a fix is released, the report can be disclosed publicly with credit if you want it.

## Areas of particular interest

- the built-in HTTPS client and TLS 1.3 implementation (`src/tls/`, `src/net.kc`, `src/http.kc`): certificate checks, truncation, redirects
- package installation, `kcs.lock` and package hash checks (`src/pkg.kc`, `src/dep.kc`)
- code generation bugs that produce memory-unsafe output from safe-looking source
- the reproducibility guarantee: anything that makes the shipped binaries differ from what the source produces

## Verifying a download

Releases list the SHA-256 of each binary in the release notes. Check with `sha256sum`. To avoid trusting the shipped binary at all, run `sh contrib/stage0/rebuild-seed.sh`, which rebuilds the seed from the KingCobra interpreter-hosted compiler and checks that it is byte-identical.
