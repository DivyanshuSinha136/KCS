# Contributing to KCS

Thanks for helping. KCS is a self-hosting compiler, so a few rules differ from a typical project. The wiki has the same material with more context: <https://github.com/DivyanshuSinha136/KCS/wiki/Contributing>.

## Build and test

```sh
sh bootstrap.sh        # kcs rebuilds itself; fails unless kcc2 == kcc3
sh tests/run.sh        # regression suite
```

`tests/run.sh` uses `bin/kcs`; set `KCS=path` to test another build. It needs `gcc`, `git`, `python3`, `openssl` and `xxd`. `pip install unicorn lief` enables the emulator-based tests; without them the suite prints `skip` and still passes.

## The binaries are committed

`bin/kcs`, `bin/kcs.exe` and `bin/kcs.macos` are built by this very source, and CI fails unless they are exactly what kcs produces. After changing anything in `src/`:

```sh
sh bootstrap.sh        # installs the new bin/kcs
make macos             # rebuilds bin/kcs.macos and bin/kcs.exe
sh tests/run.sh
```

Commit `src/` and `bin/` together. If you edit `src/builtins.kc`, run `make embed` first.

## Pull requests

1. Open an issue or a Discussion first for anything larger than a bug fix.
2. Keep a pull request to one change.
3. Add or update a test in `tests/` for a behaviour change, and run the suite.
4. Update the docs (`README.md`, `CLI.md`, `kcs.toml.md` and so on) when you change a command, option or language feature.
5. CI must pass: bootstrap fixed point, binaries reproducible, regression suite.

## Reporting bugs

- Include the output of `kcs version`, your OS, and the smallest `.kc` file that shows the problem.
- A `KC9901` error is an internal compiler error: always report it.
- Hardware and macOS results are especially welcome. Run `sh tests/macos_smoke.sh` on a Mac, or try the AArch64 and RISC-V output on real hardware, and report what fails.

## Security issues

Do not open a public issue. See [SECURITY.md](SECURITY.md).

## License

By contributing you agree that your contributions are licensed under the [MIT License](LICENSE).
