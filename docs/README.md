# KingCobra documentation (kcs 2.10.2)

KingCobra is a small, statically typed systems language. Its compiler, `kcs`, is written in KingCobra, compiles itself, and needs no C compiler, assembler, linker or libc: it encodes machine code and writes ELF, PE and Mach-O files directly.

| Read | When you want to |
|---|---|
| [01 Getting started](01-getting-started.md) | install, build "hello", create a project |
| [02 Language tour](02-language-tour.md) | learn the language in one sitting |
| [03 Types and memory](03-types-and-memory.md) | integers, pointers, arrays, structs, enums, generics, interfaces, the heap |
| [04 Errors and safety](04-errors-and-safety.md) | `Result` and `?`, `try`/`catch`, `defer`, assertions, checked arithmetic, `--check` |
| [05 Modules and packages](05-modules-and-packages.md) | `import`, namespaces, `kcs.toml`, dependencies, semver, `kcs doc` |
| [06 Patterns and compile time](06-patterns-and-compile-time.md) | `match` patterns, exhaustiveness, `const`, `const fn`, `static_assert`, the preprocessor |
| [07 Async and networking](07-async-and-networking.md) | tasks, `await`, timeouts, `select`, TCP, DNS, TLS |
| [08 Concurrency toolkit](08-concurrency-toolkit.md) | `Chan<T>`, `Mutex`, `WaitGroup`, `Ticker`, UDP/IPv6, worker pool, async files |
| [09 Systems programming](09-systems-programming.md) | `volatile`, `asm`, attributes, bare metal, RISC-V and AArch64, drivers |
| [10 Command line and projects](10-command-line.md) | every command and option, `kcs.toml`, caching, diagnostics |
| [11 Debugging and editor tools](11-debugging-and-tools.md) | `-g` DWARF, `kcs fmt`, `kcs lint`, `kcs lsp` (see also [editors](editors.md)) |
| [12 Standard library](12-standard-library.md) | built-in functions and the `lib/` modules |
| [13 Platforms and limits](13-platforms-and-limits.md) | what runs where, what was verified, what is missing |
| [14 FAQ and troubleshooting](14-faq-troubleshooting.md) | common errors and their fixes |
| [15 Using KTLS directly](15-using-ktls.md) | call the TLS library from KingCobra or C |
| [Grammar](GRAMMAR.md) | the formal grammar and operator precedence |
| [Changelog](CHANGELOG.md) | what changed from 2.8 to 2.10.2 |

**Code samples.** Samples marked `kc run` or `kc check` in these files are compiled by `python3 contrib/check-docs.py` (and `run` samples are executed). Fragments without a marker are illustrations.

**Conventions.** `$` lines are shell commands for Linux or macOS; on Windows use `kcs.exe` (`kcs` works in a command prompt if it is on `PATH`). "kcs 2.10.2" is the version printed by `kcs version`.
