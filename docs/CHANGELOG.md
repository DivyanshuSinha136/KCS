# Changelog

Versions of the compiler suite (`kcs`). Dates are omitted; the order is chronological.

## 2.10.2

* **Hardware control** merged from the 2.8.1 branch: x86-64 intrinsics (`cpuid`, MSRs, control registers, descriptor tables, `rep movs/stos`, `popcnt`/`ctz`/`clz`/`rotl`, atomics, `emit`), `isr_*` interrupt handlers, `lib/x86.kc`, `lib/hw.kc`, `kcs cpu`, `examples/kernel_x86.kc`.
* **KTLS 2.0.0**: the TLS layer is replaced by the new library. Adds the post-quantum hybrid `X25519MLKEM768`, secp256r1/secp384r1 key exchange, session tickets, ECDSA and RSA-PSS signing, mutual TLS, an exporter and an NSS key log. `connect tls` and `kcs get` use it unchanged. The compiler-specific parts of the vendored copy are unchanged (raw system calls on macOS, a few renamed helpers); `tests/ktls/` carries KTLS's own KingCobra tests.

## 2.10.1

**Language**
* `match` patterns: integer and character ranges (`a..b`, `a..=b`, `..b`, `a..`), alternatives, name bindings, guards (`k if k > 3`), `Ok(p)` / `Err(p)`, struct destructuring (`Pt { x: 0, y }`). Exhaustiveness checks for enums (error for a value match, `-Wmatch` warning for a statement) and for `Result`.
* `const fn`: functions evaluated at compile time for `const` initializers, array sizes and `static_assert`. Integer-only interpreter with loops, recursion, step and depth limits.
* Checked arithmetic: `checked_add/sub/mul`, `wrapping_add/sub/mul`.
* `await` inside `try` blocks: the exception chain is now per task.
* Typed channels `Chan<T>`, `Mutex`, `WaitGroup`, drift-free `Ticker`.
* UDP sockets, IPv6 (`udp6_open`, `sock_listen6`, IPv6 literals in `connect`), and several tasks waiting on one descriptor.
* A worker-thread pool (`pool_start`, `pool_run`) and async file I/O (`afile_*`).

**Compiler and tools**
* `--check`, `--check-overflow`, `--check-bounds`, `--check-div`: run-time traps with exit status 101 (x86-64 targets).
* `kcs fmt` (formatter), `kcs lint` (rules L001-L007), `kcs lsp` (language server: diagnostics, completion, definition, hover, symbols, formatting).
* Programs end with `exit_group`, so worker threads cannot keep a process alive.
* macOS async timers use a clamped (never backwards) clock.
* Fixed: a pre-existing timer overshoot when the main context slept while tasks held longer timeouts; labeled `break`/`continue` after the `?` work; `--check` on RISC-V/AArch64 now gives a clear error instead of an internal one.

**Docs**: this documentation set, `GRAMMAR.md`, `editors.md`, `tests/grammar_tour.kc`, `contrib/check-docs.py`.

## 2.10.0

* **Real DNS** for `connect` (UDP resolver in KingCobra, resolv.conf, hosts file, CNAMEs, cache) on Linux and macOS.
* **TLS 1.3 client**: `connect tls host, port`, certificate validation, `tls_verify_error()`.
* **`Result<T, E>`** with `Ok`, `Err` and the `?` operator.
* **Interfaces**: `interface`, `impl Iface for Type`, `dyn Iface`, generic bounds `<T: Iface>`.
* **DWARF 4 debug information** with `-g` (line table, functions, locals, types) for gdb.
* **Packaging**: semver requirement ranges (`^ ~ >= < 1.x *`) with highest-match resolution pinned in `kcs.lock`; `kcs doc` generates Markdown or HTML from `///` comments.

## 2.9.1

* async works for **Windows** (fibers, ws2_32) and **macOS** (BSD system calls) as well as Linux.
* `lib/async.kc` is embedded in the compiler, so no `lib/` directory is needed.

## 2.9.0

* `async fn`, `await`, `spawn`, `join`, `select`, `timeout ... else`, `sleep`, `yield`.
* Network keywords: `listen`, `accept`, `connect`, `send`, `recv`, `close`.
* Unicode source: UTF-8 and UTF-16 files, identifiers in any script, `\u{...}` escapes.

## 2.8.0

* `import "f.kc" as ns;` rewritten (methods, static calls, struct literals, files imported twice, generics through aliases); selective imports `import { a, B as C } from "f.kc";`.
* System syntax: `loop`, conditions without parentheses, `static_assert`, `container_of`, `volatile`, `asm`, `@align`, `@packed`, `@used`, `@inline @noinline @cold @hot`.

## Earlier releases (summary)

| Version | Highlights |
|---|---|
| 2.7 | executables with `extern fn` imports as dynamically linked PIE files |
| 2.6 | removal of unreachable functions (`-fgc-functions`); the compiler itself for macOS (`bin/kcs.macos`) |
| 2.5 | packages: `kcs install`, dependencies in `kcs.toml`, `kcs.lock` with hashes, registry and `kcs publish`, built-in HTTPS client |
| 2.4 | workflow commands (`new init build run check test watch`), `kcs.toml`, error codes and `kcs explain`, JSON diagnostics, build cache |
| 2.2 | RISC-V and AArch64 back ends (bare metal and Linux), peripheral driver libraries |
| earlier | the self-hosted x86-64 compiler, ELF/PE/Mach-O writers, the `-O1` optimizer with vectorization |
