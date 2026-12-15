# 11. Debugging and editor tools

## Debug information: `-g`

`kcs -g prog.kc -o prog` adds a symbol table and **DWARF 4** information to a static x86-64 Linux executable: a line table, functions with parameters, locals with lexical blocks, globals, and struct, array and pointer types. (`kcs build` uses `-g` in the default `debug` profile.) With `gdb`:

```
$ kcs -g -O0 prog.kc -o prog
$ gdb ./prog
(gdb) break prog.kc:12
(gdb) run
(gdb) print point            # structs print field by field
(gdb) bt                     # backtraces work
(gdb) info locals
```

Best with `-O0`: `-O1` keeps functions and entry lines only. `nm`, `objdump -d` and `addr2line` work as well. Not covered: debug information for PE and Mach-O output, and for the RISC-V/AArch64 targets (ELF/HEX images carry no symbol table).

Run-time failures also report source locations by themselves: `assert` and `--check` traps print `file:line:`, see [chapter 4](04-errors-and-safety.md).

## kcs fmt

```
kcs fmt [files or directories] [--check] [--stdout]
```

Formats KingCobra source in place: 4-space indentation by nesting depth, continuation lines indented by their natural parenthesis depth, trailing whitespace removed, runs of blank lines collapsed. Strings and comments are respected. It is idempotent (formatting twice changes nothing) and does not rewrite your code, only whitespace. `--check` changes nothing and exits 1 if a file would change (for CI); `--stdout` prints the result instead of writing it. The compiler's own sources are formatted with it.

## kcs lint

```
kcs lint [files or directories] [--max-line=N]
```

| Rule | Finding |
|---|---|
| L001 | trailing whitespace |
| L002 | tab indentation |
| L003 | line longer than `N` characters (default 120) |
| L004 | comparison with `true` or `false` (`x == true`) |
| L005 | `TODO` without an owner (write `TODO(name)`) |
| L006 | function name not in `snake_case` |
| L007 | type name not capitalised |

Each finding prints `file:line: Lxxx message` followed by a count (`kcs: 6 lint findings`); the exit status is 1 when there are findings, so it can gate a CI job. `TODO(name)` and `TODO(#123)` pass L005. The linter is text based and complements the compiler's own warnings (`-Wall -Wextra -Wshadow`).

## kcs lsp

`kcs lsp` is a language server speaking JSON-RPC over standard input/output with full-document synchronization (Linux and macOS; the Windows build prints a notice).

| Feature | How |
|---|---|
| diagnostics | on open and change, the server runs the compiler's `-fsyntax-only` on a copy of the buffer placed next to the file (so imports resolve), and reports errors and warnings with their line and column; they clear when you fix them |
| completion | keywords, built-in functions, and the declarations of the file and its imports |
| go to definition | functions, types, constants and variables, including in imported files |
| hover | the declaration's signature |
| document symbols | the outline |
| formatting | the same formatter as `kcs fmt` |

Setup for editors is in [editors.md](editors.md). `tests/lsp_client.py` is a small client that exercises every request; it is the quickest way to see the raw protocol.

## Machine-readable diagnostics

`-fdiagnostics-format=json` emits one JSON object per diagnostic (kind, code, file, line, column, message, suggestion, hint) for editors and CI. Combine with `kcs check` for a fast "problems" list.

## Reading errors

```
e.kc:3:12: error: undefined name 'cnt' [KC0201]
   3 |     return cnt;
     |            ^
     = help: declare it with let/var/const, import the file that defines it, or fix the spelling (kcs explain KC0201)
```

* The bracketed code is stable. `kcs explain KC0201` gives the meaning, an example and the fix.
* A close misspelling gets `did you mean 'count'?` instead; it covers variables, functions, struct fields, options, commands and project keys.
* `-Werror` turns warnings into errors; `-w` silences them; `-fno-diagnostics-hints` hides the help lines.

## Timing and optimization reports

`-ftime-report` prints the time of each compiler phase. `-fo1-report` (with `-O1`) says what happened to each function: optimized, or left to the stock generator and why. `-fgc-report` lists functions removed as unreachable and the bytes saved.
