# Changelog

## 2.6.0

- Unreachable functions are no longer linked (`-fgc-functions`, on by default for executables). `-fno-gc-functions` keeps everything; `-fgc-report` lists what was removed.
- kcs for macOS: `bin/kcs.macos` (`kcs src/main.kc --target=macos -o kcs.macos`, or `make macos`). Verified in an emulator only.
- CI and release workflows rewritten: bootstrap and reproducibility checks, full regression suite, Windows job, SHA-256 repository support, release binaries attached to the GitHub release.
- The setup action installs only `kcs.exe` on Windows.

See the [release notes](https://github.com/DivyanshuSinha136/KCS/releases/tag/v2.6.0).

## 2.5

- Packages: a fixed store, dependencies in `kcs.toml`, `kcs.lock` with SHA-256 pinning, registries, `kcs publish`, `kcs yank`.
- Built-in HTTPS client (`kcs get`) with TLS 1.3.

## 2.4

- The `kcs` command line: `new`, `build`, `run`, `check`, `test`, `watch`, `clean`, smart diagnostics.
- Flat and macOS emulator verification.
