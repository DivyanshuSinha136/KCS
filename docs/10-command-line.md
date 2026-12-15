# 10. Command line and projects

`kcs` has two faces: a **workflow** form (`kcs build`, `kcs run`, ...) that uses the project file, and the classic **GCC-style** form (`kcs prog.kc -o prog`). Both accept the same options. Exit status: `0` success, `1` compile errors or failed tests, `2` usage errors.

## Workflow commands

| Command | Does |
|---|---|
| `kcs new <name>` / `kcs init` | create a project (`kcs.toml`, `src/main.kc`, `tests/smoke.kc`, `.gitignore`) in a new / the current directory |
| `kcs build [--release]` | build the project (or the files given) into `build/<profile>/<name>`, with a progress summary |
| `kcs run [file.kc] -- args` | build and run; results are cached, so repeat runs are instant |
| `kcs check` | parse and type-check with `-Wall`; writes nothing |
| `kcs test` | compile and run every `tests/*.kc` with a `main`; a test passes when `main` returns 0; output only for failures |
| `kcs watch [build\|run\|check\|test]` | repeat the command whenever a source file it used changes |
| `kcs clean` | delete the build directory |
| `kcs doctor` | check installation, terminal, CPU and surrounding tools |
| `kcs cpu` | vendor, brand, features of this processor; whether `-mavx2` and `-march=native` will run |
| `kcs targets` | list code-generation targets |
| `kcs explain [KC0201]` | explain an error code (no code lists them all) |
| `kcs completions bash\|zsh\|fish` | print a completion script |
| `kcs help [topic]` | topics: `build run check test watch project targets errors optimize warnings packages dependencies` |
| `kcs version` | print the version |
| `kcs fmt`, `kcs lint`, `kcs lsp`, `kcs doc` | editor tools: [chapter 11](11-debugging-and-tools.md) |
| `kcs install`, `uninstall`, `use`, `list`, `paths`, `add`, `remove`, `update`, `fetch`, `vendor`, `verify`, `tree`, `patch`, `publish`, `search`, `yank`, `hash`, `get` | packages: [chapter 5](05-modules-and-packages.md). `kcs get <url> [-o file]` downloads over the built-in HTTPS client |

Common options of `build run check test watch`: `--release` (optimized profile), `-q` (no progress lines), `--no-cache`, `-ftime-report` (time per phase). Any classic option works as well.

## The project file

```toml
[package]
name    = "hello"            # output name
version = "0.1.0"
entry   = "src/main.kc"      # or sources = ["a.kc", "b.kc"]
kind    = "exe"              # exe | shared | object | flat
target  = "linux"            # any --target value

[build]
include  = ["lib"]           # -I
define   = ["DEBUG=1"]       # -D
libs     = ["m"]             # -l (shared libraries)
warnings = ["all", "shadow"] # -W
werror   = false
opt      = 2                 # 0, 1 or 2
flags    = ["-mfma"]         # any other option
out-dir  = "build"

[profile.debug]              # the default profile: -O0 -g
opt = 0
symbols = true
[profile.release]            # kcs build --release: -O1, no symbols
opt = 1
symbols = false

[test]
dir = "tests"
```

The file is found in the current directory or any parent. Unknown keys are reported with a suggestion (`-Wproject`).

## Classic form

```
kcs prog.kc -o prog                 static executable for the host: no libc, no loader (needs fn main)
kcs a.kc b.kc -o app                several files form one program
kcs lib.kc -c                       ELF object lib.o
kcs lib.kc -shared -o lib.so        shared library (.so / .dll / .dylib by target)
kcs prog.kc --target=windows -o prog.exe
kcs prog.kc @options.txt            read options from a file
```

### Output kind

| Option | |
|---|---|
| `-o file` | output file; its extension picks the kind when nothing else does (`.exe .dll .so .o .dylib .bin`) |
| `-c` | relocatable object (ELF, Linux target) |
| `-shared` | shared library |
| `--target=<t>` | `linux windows macos flat riscv32 riscv64 riscv64-elf aarch64 aarch64-elf` or a triple |
| `-E` | preprocess only |
| `-fsyntax-only` | parse and type-check only |
| `--gui` | Windows: no console window |

### Optimization

| Option | |
|---|---|
| `-O0` | no optimization |
| `-O2` (default), `-O3`, `-Os` | the single-pass generator: constants and `sizeof` folded, locals addressed in place, jumps to the next instruction removed |
| `-O1` | the register-allocating optimizer (x86-64): virtual registers and linear-scan allocation, addressing-mode and `lea` folding, `cmov`, fused compare+branch, algebraic folding, inlining of small calls, loop-invariant promotion, tail calls to loops, SSE2 vectorization of element-wise loops, constant-call folding. Functions using constructs outside its subset (struct values, `defer`, generics, function pointers, closures, `goto`, slices, `...rest`) keep the stock code; `-fo1-report` says what happened |
| `-mavx2` | `-O1`: 256-bit AVX2 vector loops (needs an AVX2 CPU); `-march=native` asks the CPU |
| `-mfma` | `-O1`: fuse `a*b+c` into FMA3 (changes rounding, so opt-in) |
| `-fno-tree-vectorize`, `-fno-tensor-opt`, `-fno-inline-recursive`, `-fno-shrink-wrap` | switch individual `-O1` passes off |
| `-fno-gc-functions`, `-fgc-report` | unreachable-function removal off / report |

The tensor pass (on with `-O1`) unrolls and jams the `k` loop of GEMM-like kernels over distinct global arrays without changing the floating-point result.

### Checking, debugging, warnings

| Option | |
|---|---|
| `--check`, `--check-overflow`, `--check-bounds`, `--check-div` | run-time traps (exit 101): [chapter 4](04-errors-and-safety.md) |
| `-g` | DWARF 4 debug information for static x86-64 Linux executables, plus a symbol table |
| `-s` | no symbol table (default) |
| `-Wall` | unused variables and functions |
| `-Wextra` | `-Wall` plus unused parameters |
| `-Wshadow` | a declaration hides another variable |
| `-Wmatch` | a statement `match` misses enum members (on by default) |
| `-W<name>`, `-Wno-<name>` | one warning on / off |
| `-Werror` | warnings are errors; nothing is written when there are errors |
| `-w` | no warnings |
| `-fdiagnostics-color=auto\|always\|never`, `--color=...` | colors (`NO_COLOR` is honoured) |
| `-fdiagnostics-format=json` | one JSON object per diagnostic on standard error (kind, code, file, line, column, message, suggestion, hint) |
| `-fno-diagnostics-hints` | hide the `= help:` lines |
| `-ftime-report` | time per phase |
| `-v` | verbose: target, inputs, output |

### Preprocessor and imports

`-D<name>[=<value>]`, `-U<name>`, `-I <dir>`, `-M -MM -MD -MMD -MF -MT -MP` (Makefile dependency rules).

### Bare metal

`--base`, `--stack`, `--entry`, `--ram`, `--ram-size`, `--format=bin|hex|elf`, `-march=...`: [chapter 9](09-systems-programming.md).

### Libraries and built-ins

`-l<name>`, `-L<dir>` add a shared-library dependency. `-ffreestanding`, `-nostdlib`, `-fno-builtin` never add the built-in functions; `import "builtins.kc";` adds them explicitly.

## Environment

| Variable | Meaning |
|---|---|
| `KCS_FLAGS` | default options placed before the command line (like `CFLAGS`) |
| `KCS_PATH` | extra import directories |
| `KCS_HOME` | the package store (default `~/.kcs`; Windows `%LOCALAPPDATA%\kcs`) |
| `KCS_LIB` | the standard-library directory |
| `KCS_CACHE_DIR` | the build cache location (`build/.kcs-cache` in projects, `~/.cache/kcs` otherwise) |
| `KCS_REGISTRY` | the package registry |
| `KCS_CA_FILE`, `SSL_CERT_FILE` | PEM file of trusted roots, replacing the system ones |
| `KCS_OFFLINE`, `KCS_LOCKED` | never use the network / fail if the lock would change |
| `KCS_USE_CURL` | use the `curl` program for downloads (proxies, IPv6) |
| `NO_COLOR`, `TMPDIR`, `XDG_CACHE_HOME` | honoured |

## Build cache

`kcs run` and project builds are keyed on the compiler build, the options and every source and imported file. An unchanged program is not compiled again (`Fresh ... (cached)`). `--no-cache` turns it off; `--cache` turns it on for the classic form.

## Self-hosting

`kcs src/main.kc -o kcc2 && ./kcc2 src/main.kc -o kcc3 && cmp kcc2 kcc3` is the fixed-point test that `sh bootstrap.sh` automates. Cross-builds of the compiler itself: `make macos` (`--target=macos`) and `kcs src/main.kc --target=windows -o kcs.exe`. After editing `src/builtins.kc`, `lib/async.kc`, `lib/result.kc`, `lib/chan.kc` or `src/tls/`, run `sh contrib/embed-builtins.sh` first (it regenerates the embedded copies), then `sh bootstrap.sh`.

`contrib/stage0/rebuild-seed.sh` rebuilds the seed compiler from nothing but the interpreter-hosted KingCobra compiler, and the result is byte-identical to the shipped `bin/kcs`.
