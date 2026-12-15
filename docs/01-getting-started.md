# 1. Getting started

## Install

The package contains a ready-to-use compiler for each host:

| Host | File |
|---|---|
| Linux x86-64 | `bin/kcs` |
| Windows x86-64 | `bin/kcs.exe` |
| macOS x86-64 (Intel, or Apple Silicon through Rosetta 2) | `bin/kcs.macos` |

Put the file for your host on `PATH` (rename `kcs.macos` to `kcs`). `make install` on Linux/macOS installs `kcs`, the man page, shell completions and the standard library (`lib/`). Without installing, the compiler finds `lib/` next to itself; `KCS_LIB` overrides the location.

```
$ kcs version
$ kcs doctor        # checks the installation and the environment
```

## Hello, world

```kc run
fn main() -> int {
    println("hello,", "world", 40 + 2);
    return 0;
}
```

Save it as `hello.kc`, then:

```
$ kcs hello.kc -o hello
$ ./hello
hello, world 42
```

For Windows use `kcs hello.kc -o hello.exe`. To compile for another system from any host add `--target=windows` or `--target=macos` (see [chapter 10](10-command-line.md)).

The result is a static executable. A program that prints is a few kilobytes; there is no runtime to install.

The value returned by `main` is the process exit status. `main` may also be `fn main(argc: int, argv: **u8) -> int`.

## Your first project

```
$ kcs new hello
$ cd hello
$ kcs run
```

`kcs new` creates a directory with:

```
kcs.toml          project file (name, version, entry point, build options)
src/main.kc       the entry point
tests/smoke.kc    a test: every tests/*.kc with `fn main` is run by `kcs test`, and passes when main returns 0
.gitignore
```

| Command | What it does |
|---|---|
| `kcs build` | builds the project into `build/debug/<name>` (`-O0 -g`) |
| `kcs build --release` | optimized build (`-O1`), no debug info |
| `kcs run -- args` | builds and runs; the exit status is the program's |
| `kcs check` | parses and type-checks with `-Wall`, writes nothing; fast enough for every save |
| `kcs test` | compiles and runs `tests/*.kc` |
| `kcs watch run` | rebuilds and reruns whenever a source file changes |

## Rebuilding the compiler (optional)

KingCobra's compiler is written in KingCobra. To rebuild it with itself and prove the result is stable:

```
$ sh bootstrap.sh          # Windows: bootstrap.bat
```

This builds `kcc2` with the installed compiler, builds `kcc3` with `kcc2`, requires the two to be byte-identical (a fixed point) and only then installs `bin/kcs`. `sh tests/run.sh` runs the regression suite (several hundred checks).

## Where to go next

* [Language tour](02-language-tour.md) for the whole language in a short read.
* [Command line](10-command-line.md) when you need a particular option.
* [FAQ](14-faq-troubleshooting.md) if something does not compile.
