<p align="center">
  <a href="README.md">README</a> ·
  <a href="CLI.md">CLI</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="GRAMMAR.md">Grammar</a>
</p>

# Debugging and editor tools

> Run with `kcs` 2.10.2 on Linux. The formatter, linter and DWARF output were run here; the language server was exercised with a small scripted client, not inside a real editor.

## `-g`: DWARF 4 debug information

`kcs -g -O0 prog.kc -o prog` adds a symbol table and **DWARF 4** to a static x86-64 Linux executable: a line table, functions with parameters, locals with lexical blocks, globals, and struct, array and pointer types. `kcs build` uses `-g` in the default `debug` profile.

```
$ kcs -g -O0 prog.kc -o prog
$ gdb ./prog
(gdb) break prog.kc:12
(gdb) run
(gdb) print point          # structs print field by field
(gdb) bt
(gdb) info locals
```

Best with `-O0`; `-O1` keeps functions and entry lines only. Not covered: PE and Mach-O output, and the RISC-V and AArch64 targets.

## `--check`: checked arithmetic

| Flag | Traps on |
|---|---|
| `--check-overflow` | `+ - *` and negation on signed integers (not `u64`) |
| `--check-bounds` | indexing a fixed-size array (a constant out-of-range index is a compile error; pointer indexing is not checked) |
| `--check-div` | division and remainder by zero |
| `--check` | all three |

A trap prints e.g. `app.kc:10: array index out of bounds (length 4) (program built with --check)` (or `integer overflow`, `division by zero`) and exits with status **101**. Constant folding of arithmetic is switched off so every operation is really checked. `checked_add`, `checked_sub`, `checked_mul` and the `wrapping_*` versions stay explicit and are not affected by the flags (see [ERROR.md](ERROR.md#result)). x86-64 targets only: on RISC-V and AArch64 the flag is an error.

## `kcs fmt`

```
kcs fmt [files or directories] [--check] [--stdout]
```

Formats in place: 4-space indentation by nesting depth, continuation lines by parenthesis depth, trailing whitespace removed, runs of blank lines collapsed; strings and comments are respected. Idempotent, and only whitespace changes. `--check` writes nothing and exits 1 if a file would change (for CI); `--stdout` prints the result.

## `kcs lint`

```
kcs lint [files or directories] [--max-line=N]
```

| Rule | Finding |
|---|---|
| L001 | trailing whitespace |
| L002 | tab indentation |
| L003 | line longer than `N` (default 120) |
| L004 | comparison with `true` or `false` |
| L005 | `TODO` without an owner (`TODO(name)` passes) |
| L006 | function name not `snake_case` |
| L007 | type name not capitalised |

Each finding is `file:line: Lxxx message`; the exit status is 1 when there are findings.

## `kcs lsp`

A language server over stdin/stdout (JSON-RPC, full-document sync; Linux and macOS, the Windows build prints a notice).

| Feature | How |
|---|---|
| diagnostics | the compiler's `-fsyntax-only` on a copy of the buffer next to the file, so imports resolve |
| completion | keywords, built-ins, declarations of the file and its imports |
| go to definition · hover · symbols | functions, types, constants, variables; imported files included |
| formatting | the `kcs fmt` formatter |

## `kcs doc`

`kcs doc src/*.kc -o API.md` writes Markdown API documentation from `///` comments before declarations (`//!` describes the file); `--html` makes a self-contained page, `--private` includes `static` items.

## Version ranges

Dependencies in [kcs.toml](kcs.toml.md#version-requirements-semver-ranges-kcs-210) accept `^1.2`, `~1.4`, `>=1.0, <2`, `1.x` and `*`; `kcs.lock` pins the highest non-yanked match.

## Diagnostics

`-fdiagnostics-format=json` prints one JSON object per diagnostic. `kcs explain KC0201` explains any error code; the list is in [ERROR.md](ERROR.md). `-ftime-report`, `-fo1-report` and `-fgc-report` show compiler phases, optimizer decisions and removed functions.
