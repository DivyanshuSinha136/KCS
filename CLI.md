<p align="center">
  <img src="docs/assets/cli/hero.svg" alt="The kcs command line" width="900">
</p>

<p align="center">
  <a href="README.md">README</a> ·
  <a href="kcs.toml.md">kcs.toml</a> ·
  <a href="PACKAGE-PUBLISH.md">Publishing</a> ·
  <a href="#two-ways">Two ways</a> ·
  <a href="#project">Project commands</a> ·
  <a href="#classic">Classic options</a> ·
  <a href="#targets">Targets</a> ·
  <a href="#diagnostics">Diagnostics</a> ·
  <a href="#environment">Environment</a> ·
  <a href="#cheat-sheet">Cheat sheet</a>
</p>

<p align="center">
  <img src="docs/assets/cli/icon-terminal.svg" width="64" alt=""> <img src="docs/assets/cli/icon-build.svg" width="64" alt=""> <img src="docs/assets/cli/icon-run.svg" width="64" alt=""> <img src="docs/assets/cli/icon-check.svg" width="64" alt=""> <img src="docs/assets/cli/icon-test.svg" width="64" alt=""> <img src="docs/assets/cli/icon-watch.svg" width="64" alt="">
</p>

# The `kcs` command line

`kcs` is one program that is the compiler, the build tool, the test runner and the package manager. It is written in KingCobra, compiles itself, and needs no assembler, linker or libc to produce its output.

```text
$ kcs version
kcs (KingCobra Compiler Suite) 2.10.2
Written in KingCobra and compiled by itself (no libc, no assembler, no linker).
Copyright (c) Divyanshu Sinha. MIT License.
Host target: x86_64-linux-gnu
```

This page describes `kcs` **2.10.2**. The commands and options that were added after 2.6 (`fmt`, `lint`, `lsp`, `doc`, `cpu`, `--check`, DWARF `-g`) were run with 2.10.2 on Linux; the rest of the page was first written against 2.6.0 and re-checked: every command listed here is still accepted by 2.10.2. Everything on this page was run on Linux unless it says otherwise. Windows was tested by hand by the project's author; commands that need the network (`kcs get`, `install` from a URL) were exercised by that same real-world test, not in the sandbox used to write this page.

<p align="center"><img src="docs/assets/cli/cmdmap.svg" alt="Map of every kcs command" width="900"></p>

---

## <a id="two-ways"></a>1. Two ways to call it

<p align="center"><img src="docs/assets/cli/modes.svg" alt="Project commands and the classic compiler line" width="900"></p>

| Style | Looks like | Use it for |
|-------|-----------|------------|
| **Project commands** | `kcs <command> [options]` | day-to-day work: reads `kcs.toml`, keeps profiles, caches, prints progress |
| **Classic** | `kcs [options] file.kc ...` | a GCC-style one-liner: compile some files, write one output |

If the first word is not a command name, `kcs` treats it as a source file. A mistyped command therefore looks like a missing file:

```text
$ kcs frobnicate
frobnicate:1:1: error: cannot read file [KC0604]
```

In classic mode the output is named `a.out` (`a.exe` for Windows targets) unless you pass `-o`:

```sh
kcs hello.kc && ./a.out
kcs -O1 -o hello hello.kc
```

---

## <a id="project"></a>2. Project commands

### Start a project

```text
$ kcs new hello
Creating project 'hello'
  created kcs.toml
  created src/main.kc
  created tests/smoke.kc
  created .gitignore
```

`kcs init` does the same in the current directory (and refuses if a `kcs.toml` already exists). The generated `kcs.toml` is explained key by key in **[kcs.toml.md](kcs.toml.md)**.

| Command | What it does |
|---------|--------------|
| `kcs new <name>` | create a new project directory |
| `kcs init` | turn the current directory into a project |
| `kcs clean` | delete the `build/` directory (`Removed 5 files (66.0 KB) from build`) |

### Build, run, check, test

<p align="center"><img src="docs/assets/cli/profiles.svg" alt="debug and release profiles" width="900"></p>

```text
$ kcs build
   Compiling hello v0.1.0 (debug) [x86_64-linux-gnu, -O0]
    Finished build/debug/hello (16.6 KB, 120 ms)

$ kcs build --release
   Compiling hello v0.1.0 (release) [x86_64-linux-gnu, -O1]
    Finished build/release/hello (8.0 KB, 126 ms)
```

| Command | What it does |
|---------|--------------|
| `kcs build [files] [options]` | compile the project, or the given files into one program named after the first file |
| `kcs run [files] [options] [-- args]` | build and run; the exit status is the program's |
| `kcs check [files]` | parse and type-check only, with `-Wall` on — fast enough to run on every save |
| `kcs test [dir\|file\|filter ...]` | build and run every test program; passes when `main` returns `0` |
| `kcs watch [build\|run\|check\|test]` | repeat the command whenever a source file or `kcs.toml` changes (Linux) |

Options shared by `build`, `run`, `check`, `test` and `watch`:

| Option | Meaning |
|--------|---------|
| `--release` | the `release` profile: `-O1`, no symbols (the default profile is `debug`: `-O0 -g`) |
| `-q`, `--quiet` | no progress lines |
| `--no-cache` | always compile; the cache keys on the sources, imports, options and the compiler |
| `-ftime-report` | show how long each phase took |
| any classic option | `-O1`, `-Wall`, `--target=windows`, `-I dir`, `-D NAME`, … all work |

#### `kcs run`

The compiled program is cached (`build/.kcs-cache` in a project, `~/.cache/kcs` otherwise), so an unchanged program starts without compiling:

```text
$ kcs run
       Fresh build/debug/hello (cached, 16.6 KB)
     Running build/debug/hello
Hello from KingCobra!
```

Everything after `--` goes to your program. A program can take `main(argc: int, argv: **u8)`:

```kc
fn main(argc: int, argv: **u8) -> int {
    var i = 0;
    while (i < argc) { println(f"arg {i} = {argv[i]}"); i++; }
    return argc;
}
```

```text
$ kcs run -- one two
arg 0 = build/debug/hello
arg 1 = one
arg 2 = two
$ echo $?
3
```

#### `kcs test`

Every `.kc` file that defines `fn main` in `tests/` (or `[test] dir`) is compiled and run in its own process. Output is shown only for failures, and a compile error counts as a failure.

```kc
fn main() -> int {
    assert(2 + 2 == 4, "math");
    return 0;
}
```

```text
$ kcs test
running 1 test (debug profile)
test tests/smoke.kc ... ok (94.5 ms)

test result: ok. 1 passed; 0 failed; finished in 94.7 ms
```

Pass a word to run only the tests whose path contains it (`kcs test smoke`), or a directory or file. When nothing matches, you get `no tests found in tests/` and exit status `0`. Tests can import the project's sources because the entry file's directory is on the import path.

#### `kcs check` and editors

`kcs check` writes nothing. With `-fdiagnostics-format=json` it prints one JSON object per line, which is what an editor plugin wants:

```text
$ kcs check bad.kc -fdiagnostics-format=json
{"kind":"error","code":"KC0201","file":"bad.kc","line":1,"column":38,"message":"undefined name 'count'","hint":"declare it with let/var/const, …"}
```

#### `kcs watch`

```text
$ kcs watch test
    Watching kcs test
running 1 test (debug profile)
…
kcs watch: finished in 200 ms. Waiting for changes (Ctrl-C to stop)
```

It re-runs when any source file the build used (imports included) or `kcs.toml` changes, and stops a running program first.

### Packages and dependencies

These commands are covered in detail in **[PACKAGE-PUBLISH.md](PACKAGE-PUBLISH.md)** and **[kcs.toml.md](kcs.toml.md)**. In one table:

| Command | What it does |
|---------|--------------|
| `kcs install [dir\|repo@ver\|name] [--no-default]` | install a package into the store so `import` finds it everywhere |
| `kcs uninstall name[@ver]` · `kcs use name@ver` · `kcs list` · `kcs paths` | manage installed versions; `paths` shows where `import` looks |
| `kcs add <repo@ver\|name[@ver]> [--name n] [--dev]` · `add --path <dir>` | add a dependency to this project (`kcs.toml` + `kcs.lock`) |
| `kcs remove <name>` · `kcs update [name]` | drop or re-resolve a dependency |
| `kcs fetch [--locked] [--offline]` | download what `kcs.lock` pins |
| `kcs vendor` · `kcs verify` · `kcs tree` | copy dependencies into `vendor/`; re-check hashes; print the dependency tree |
| `kcs patch <name\|repo> <dir>` · `patch --remove …` | replace a dependency with a local directory |
| `kcs publish [--push] [--registry dir]` | check the package, tag `v<version>`, add it to a directory registry |
| `kcs search [term]` · `kcs yank name@ver [--undo]` · `kcs hash <file\|dir>` | search a registry; hide a version; print a checksum |
| `kcs get <url> [-o file]` | download a file with the built-in HTTPS client (TLS 1.3 from KTLS) |

`import "x.kc"` is searched in this order (`kcs paths` prints it for your machine):

1. next to the importing file
2. `-I` directories and `[build] include`
3. `KCS_PATH`
4. installed packages (`~/.kcs/packages`)
5. the standard library (`lib/` next to the compiler, or `KCS_LIB`)

### Tools

| Command | What it does |
|---------|--------------|
| `kcs doctor` | check the installation, terminal, CPU and the tools around kcs |
| `kcs cpu` | what the CPU reports through CPUID (vendor, brand, features) and whether `-mavx2` / `-march=native` will run on it |
| `kcs fmt [paths] [--check] [--stdout]` | format source files (4-space indentation, no trailing whitespace); `--check` exits 1 if a file would change |
| `kcs lint [paths] [--max-line=N]` | style findings L001-L007 (trailing whitespace, tab indent, long line, `== true`, ownerless TODO, non-snake_case function, lowercase type); exits 1 when there are findings |
| `kcs lsp` | language server on stdin/stdout: diagnostics, completion, go to definition, hover, outline, formatting (Linux and macOS) |
| `kcs doc [paths] [--html] [--private] [-o file]` | API reference from the `///` comments before declarations |
| `kcs targets` | list the targets kcs can generate code for |
| `kcs explain [CODE]` | explain an error code; without a code, list them all |
| `kcs completions bash\|zsh\|fish` | print a shell completion script |
| `kcs help [topic]` | longer help: `build run check test watch project targets errors optimize warnings packages dependencies` |
| `kcs version` | print the version |

<p align="center"><img src="docs/assets/cli/icon-doctor.svg" width="56" alt=""> <img src="docs/assets/cli/icon-explain.svg" width="56" alt=""> <img src="docs/assets/cli/icon-shell.svg" width="56" alt=""></p>

`kcs doctor` prints `[ok]` and `[info]` lines, and ends with what to fix — the compiler binary and its size, the build cache, whether the CPU has AVX2 and FMA3, and which optional tools exist (`gcc`, `ld`, `objdump`, `nm`, `gdb`, and the emulators `qemu-system-riscv32`, `qemu-system-riscv64`, `qemu-system-aarch64` and `wine`). Missing optional tools are informational, not errors.

Shell completions:

```sh
eval "$(kcs completions bash)"                       # this shell
kcs completions bash > /etc/bash_completion.d/kcs    # every shell
kcs completions fish > ~/.config/fish/completions/kcs.fish
```

(Only `bash`, `zsh` and `fish` exist; there is no PowerShell script.)

---

## <a id="classic"></a>3. Classic options

Everything below also works after a project command. Options are matched exactly; a typo gets a suggestion:

```text
$ kcs build --releas
kcs: error: unrecognized command-line option '--releas'; did you mean '--release'? [KD0001]
```

<p align="center"><img src="docs/assets/cli/icon-flag.svg" width="56" alt=""></p>

### Output kind

| Option | Meaning |
|--------|---------|
| `-o <file>` | write the output to `<file>` |
| `-c` | relocatable object (ELF `.o`, Linux target only) |
| `-shared` | shared library: `.so` (Linux), `.dll` (Windows), `.dylib` (macOS) |
| `--target=<t>` | `linux`, `windows`, `macos`, `flat`, or a triple (see [Targets](#targets)) |
| `-E` | preprocess only; print the token stream |
| `-fsyntax-only` | parse and type-check; write nothing |

The extension of `-o` picks the kind when nothing else does (`.exe .dll .so .o .dylib .bin`). Short forms: `--win --dll --macho --dylib --so --obj --flat --exe`.

### Preprocessor and imports

| Option | Meaning |
|--------|---------|
| `-D<name>[=<value>]` · `-U<name>` | define / undefine a macro |
| `-I <dir>` | add an import / `#include` directory |
| `-M` `-MM` | print a Makefile dependency rule and stop |
| `-MD` `-MMD` | also write `<output>.d` while compiling |
| `-MF <file>` `-MT <name>` `-MP` | name the dependency file, its target, add phony targets |

```text
$ kcs -M h.kc
a.out: h.kc
```

### Optimization and debugging

| Option | Meaning |
|--------|---------|
| `-O0` | no optimization — best for debugging |
| `-O2` `-O3` `-Os` | the single-pass generator (the classic default) |
| `-O1` | the register-allocating optimizer: linear-scan registers, LEA/SIB/memory operands, `cmov`, fused compare+branch, loop-invariant promotion, SSE2 loops (**x86-64 only**) |
| `-mavx2` · `-mfma` · `-march=native` | with `-O1`: AVX2 / FMA3 code (the binary then needs such a CPU; `kcs doctor` shows yours) |
| `-fno-tree-vectorize` | `-O1`: no SSE2 vector loops |
| `-fo1-report` | `-O1`: report what happened to each function |
| `-fno-gc-functions` · `-fgc-report` | keep functions `main` cannot reach · say what was dropped |
| `-g` · `-s` | **DWARF 4** debug information plus a symbol table (line table, functions, locals, struct/array/pointer types; static x86-64 Linux executables; best with `-O0`) · none (default) |
| `--check` · `--check-overflow` · `--check-bounds` · `--check-div` | insert run-time checks for signed overflow, fixed-array bounds and division by zero; a violation prints `file:line` and exits with status **101**. x86-64 targets only (other targets: a clear error) |

```text
$ kcs -O1 -fo1-report h.kc -o h1
o1: kept stock code for main (callee is a generic or an intrinsic)
o1: optimized add (8 IR, 0 spills)
```

### Warnings and diagnostics

| Option | Meaning |
|--------|---------|
| `-Wall` | unused variables and functions |
| `-Wextra` | `-Wall` plus unused parameters |
| `-Wshadow` | a declaration hides another |
| `-W<name>` · `-Wno-<name>` | one warning: `unused-variable unused-function unused-parameter shadow` |
| `-Werror` | warnings become errors; nothing is written |
| `-w` | silence all warnings |
| `-fdiagnostics-color=auto\|always\|never` | colours (`NO_COLOR` is honoured) |
| `-fdiagnostics-format=json` | machine-readable errors |
| `-fno-diagnostics-hints` | hide the `= help:` lines |

```text
$ kcs -Wall w.kc -o w
w.kc:2:24: warning: unused variable 'u' [-Wunused-variable]
$ kcs -Werror -Wall w.kc -o w2      # exit status 1, w2 is not written
w.kc:2:24: error: unused variable 'u' [-Werror=unused-variable]
```

### Bare metal and RISC-V

| Option | Meaning |
|--------|---------|
| `--target=flat` `--base <addr>` `--stack <addr>` `--entry <name>` | x86-64 flat binary (defaults: base `0x10000`, stack `0x80000`, entry `kmain`) |
| `--target=riscv32` `riscv64-elf` `riscv64`, `-march=rv32im[a]` `rv64im[a]` | RISC-V (see **[RISCV.md](RISCV.md)**) |
| `--base` `--ram <addr>` `--ram-size <n>` `--stack` `--entry` `--format=bin\|hex\|elf` | RISC-V memory map and output format (defaults: base `0x80000000`, entry `main`) |
| `isr_*` / `trap_handler` functions | interrupt handlers: all registers saved, `mret`; `trap_handler` is installed in `mtvec` |
| `isr_*` / `isr_err_*` on `--target=flat` (x86-64) | interrupt service routines returning with `iretq` (see **[HARDWARE.md](HARDWARE.md)**) |

### Built-ins and other

| Option | Meaning |
|--------|---------|
| `-ffreestanding` `-nostdlib` `-fno-builtin` | never add `builtins.kc` (the flat target never does); `import "builtins.kc";` adds it explicitly — see **[FUNCTION.md](FUNCTION.md)** |
| `-l<name>` `-L<dir>` | link a dependency library into a shared library (`-lm` → `libm.so.6`) |
| `--gui` | Windows: no console window |
| `@<file>` | read more options from a file, one per line |
| `-v` | verbose: show the target, inputs and output |
| `--version` `-dumpversion` `-dumpmachine` | print the version, the bare version, the host triple |

```text
$ printf -- '-O1\n-Wall\n' > opts.rsp
$ kcs @opts.rsp h.kc -o h
```

---

## <a id="targets"></a>4. Targets

<p align="center"><img src="docs/assets/cli/targets.svg" alt="The nine kcs targets" width="900"></p>

| Name | Triple | Produces |
|------|--------|----------|
| `linux` | `x86_64-linux-gnu` | executable, `.o`, `.so` (default on Linux; static, no libc) |
| `windows` | `x86_64-w64-mingw32` | `.exe`, `.dll` (imports `msvcrt.dll` / `kernel32.dll`) |
| `macos` | `x86_64-apple-darwin` | Mach-O executable, `.dylib` (static, raw BSD system calls; run only on an emulated host here, never on a real Mac by the author of this page) |
| `flat` | `x86_64-unknown-elf` | flat binary for kernels and boot loaders |
| `riscv32` | `riscv32-unknown-elf` | `.bin .hex .elf` (ESP32-C3, GD32V, CH32V) |
| `riscv64` | `riscv64-linux-gnu` | static ELF executable for Linux boards |
| `riscv64-elf` | `riscv64-unknown-elf` | `.bin .hex .elf`, 64-bit bare metal |
| `aarch64` | `aarch64-linux-gnu` | static ELF executable (Raspberry Pi OS) |
| `aarch64-elf` | `aarch64-unknown-elf` | `.bin` (`kernel8.img`) `.hex` `.elf`, Raspberry Pi bare metal (EL1) |

Cross-compiling is a flag, not a toolchain install. Checked here with `file`:

```text
$ kcs --target=windows h.kc -o h.exe     # PE32+ executable (console) x86-64
$ kcs --target=macos   h.kc -o h.macho   # Mach-O 64-bit x86_64 executable
$ kcs --target=aarch64 h.kc -o ha        # ELF 64-bit LSB executable, ARM aarch64, statically linked
$ kcs -c h.kc -o h.o                     # relocatable object
$ kcs -shared h.kc -o h.so               # shared library
```

Set the target for a project with `target = "..."` under `[package]` in `kcs.toml`. `kcs doctor` says which emulators (`qemu-system-*`, `wine`) are installed for trying foreign output.

---

## <a id="diagnostics"></a>5. Diagnostics and error codes

<p align="center"><img src="docs/assets/cli/diag.svg" alt="Anatomy of a kcs error" width="900"></p>

Every error carries a stable code. `kcs explain` shows the meaning, an example that triggers it and how to fix it:

```text
$ kcs explain KC0201
KC0201: undefined name

A name was used that is not declared in the current scope, as a global, a constant or an imported name. …
How to fix: declare it with let/var/const, import the file that defines it, or fix the spelling
```

| Range | Area | Codes |
|-------|------|-------|
| `KC01xx` | syntax | `0101` missing expression · `0102` missing name · `0103` missing type · `0104` not a declaration · `0105` unexpected token · `0106` unfinished construct · `0107` unterminated literal or comment · `0108` bad escape · `0109` preprocessor error |
| `KC02xx` | names | `0201` undefined name · `0202` unknown function · `0203` unknown struct field · `0204` unknown method · `0205` duplicate definition |
| `KC03xx` | types | `0301` operand types do not fit the operator · `0302` conversion not possible · `0303` wrong kind of value · `0304` cannot assign here · `0306` struct is not defined yet |
| `KC04xx` | calls | `0401` wrong number of arguments · `0402` not callable · `0403` missing return value · `0404` default parameter order |
| `KC05xx` | control flow | `0501` break/continue outside a loop · `0502` label problem · `0503` match/switch problem · `0504` try/throw problem |
| `KC06xx` | program and imports | `0601` no entry point · `0602` imported function in this output · `0603` import syntax · `0604` file not found · `0605` needs the built-in runtime · `0606` target-specific intrinsic |
| `KC07xx` | built-ins | `0701` built-in call shape · `0702` print argument not printable |
| `KC08xx` `KC09xx` | limits and globals | `0801` compiler capacity limit · `0901` global initializer · `9901` internal compiler error |
| `KD00xx` | command line | `0001` unknown option · `0002` nothing to compile · `0003` option needs a value · `0004` object file as input · `0005` unknown target |

Misspelled names, fields, options, commands and project keys get a `did you mean` line. Treat a `KC9901` as a bug report: the compiler failed, not your code.

<p align="center"><img src="docs/assets/cli/exits.svg" alt="Exit status 0, 1 and 2" width="900"></p>

---

## <a id="environment"></a>6. Environment variables

<p align="center"><img src="docs/assets/cli/icon-env.svg" width="56" alt=""></p>

| Variable | Effect |
|----------|--------|
| `KCS_FLAGS` | extra default options for every run |
| `NO_COLOR` | no coloured output |
| `TMPDIR` · `XDG_CACHE_HOME` | where temporary files and the cache (`~/.cache/kcs`) live |
| `KCS_PATH` | extra directories for `import` |
| `KCS_LIB` | the standard library directory |
| `KCS_HOME` | moves the package store (default `~/.kcs/packages`, Windows `%LOCALAPPDATA%\kcs\packages`) |
| `KCS_REGISTRY` | registry directory or URL |
| `KCS_CA_FILE` · `SSL_CERT_FILE` | trust this PEM file instead of the system roots (private registries, `connect tls`, `kcs get`) |
| `KCS_USE_CURL` | `1` = use `curl` for downloads (proxies) |
| `KCS_OFFLINE` | `1` = never touch the network |
| `KCS_LOCKED` | `1` = fail if `kcs.lock` would change (`kcs fetch --locked` does the same for one command) |

---

## 7. Recipes

**Release build with symbols for a profiler**

```sh
kcs build --release -g
```

**Fail CI on any warning**

```sh
kcs check -Wextra -Werror && kcs test
```

**Makefile dependency files**

```sh
kcs -MMD -o app app.kc        # also writes app.d
```

**Windows build from Linux**

```sh
kcs --target=windows -O1 -o app.exe app.kc
```

**A shared library**

```sh
kcs -shared -o libgreet.so greet.kc
```

**Always optimize, without editing any file**

```sh
export KCS_FLAGS=-O1
```

**Machine-readable errors for an editor or script**

```sh
kcs check -fdiagnostics-format=json 2> errors.jsonl
```

**Run a single file without a project**

```sh
kcs run hello.kc -- arg1 arg2
```

---

## 8. Troubleshooting

| Symptom | Cause and fix |
|---------|---------------|
| `cannot read file [KC0604]` for a word you meant as a command | a mistyped command is treated as a file name; check `kcs help` |
| `kcs: error: .: there is no kcs.toml here` (exit 2) | a package command ran outside a project; `kcs init` or `cd` into one |
| `no registry: set KCS_REGISTRY or [registry] url` | `kcs search`/`add NAME` need a registry |
| `kcs watch` does nothing useful on Windows | `watch` is Linux only |
| `unrecognized command-line option … did you mean …` | options are matched exactly; use the suggestion |
| `-O1` fails or is ignored on a non-x86 target | the register-allocating optimizer is x86-64 only |
| a program from `-mavx2` / `-march=native` crashes elsewhere | it needs a CPU with those instructions |
| `no tests found in tests/` | a test is a `.kc` file with `fn main() -> int` in `tests/` (or `[test] dir`) |
| stale output you can't explain | `kcs clean`, or `--no-cache` |
| something else is off | `kcs doctor` |

---

## <a id="cheat-sheet"></a>Cheat sheet

```sh
# project
kcs new NAME | kcs init | kcs clean
kcs build [--release] | kcs run [-- ARGS] | kcs check | kcs test [FILTER] | kcs watch [CMD]

# one file, GCC-style
kcs f.kc                       # → ./a.out
kcs -O1 -o f f.kc
kcs --target=windows f.kc      # → a.exe
kcs -c f.kc -o f.o | kcs -shared f.kc -o f.so

# packages
kcs add NAME[@VER] | kcs install URL@VER | kcs publish | kcs yank NAME@VER

# help
kcs help TOPIC | kcs explain KC0201 | kcs doctor | kcs targets | kcs completions bash
```

| Exit status | Meaning |
|-------------|---------|
| `0` | success |
| `1` | compile errors, failed tests, warnings under `-Werror` |
| `2` | usage error |

See also: **[kcs.toml.md](kcs.toml.md)** · **[PACKAGE-PUBLISH.md](PACKAGE-PUBLISH.md)** · **[RISCV.md](RISCV.md)** · **[FUNCTION.md](FUNCTION.md)** · **[GRAMMAR.md](GRAMMAR.md)**
