# 13. Platforms, verification and limits

This chapter says plainly what runs where, what was actually tested, and what is not there. Treat anything listed as *not verified* as unproven.

## Support matrix

| Feature | Linux x86-64 | Windows x86-64 | macOS x86-64 | RISC-V / AArch64 |
|---|---|---|---|---|
| Compile and run programs | yes | yes | yes | yes (emulator-tested) |
| `-O1` optimizer, `-g` DWARF | yes | `-O1` yes; DWARF no | `-O1` yes; DWARF no | no |
| async tasks, TCP, `select`, timeouts | yes | yes (fibers, ws2_32) | yes | **no** |
| DNS, `connect tls` | yes | TLS yes; names via blocking `gethostbyname` | yes | no |
| UDP, IPv6 | yes | no (returns -38) | yes | no |
| Worker pool threads | yes | inline on the calling thread | inline on the calling thread | no |
| Async file I/O | yes | no (returns -38) | yes | no |
| `kcs lsp` | yes | no | yes | n/a |
| `kcs fmt`, `lint`, `doc`, packages | yes | yes | yes | n/a |
| `--check` traps | yes | yes | yes | no (a clear error: x86-64 targets only) |

macOS has no monotonic clock in its raw system calls; async timers use the wall clock, clamped never to go backwards. macOS programs are static Mach-O files that make BSD system calls directly (Apple only documents linking libSystem; there is no arm64-native macOS target, Apple Silicon runs them through Rosetta 2). Recent macOS may require an ad-hoc signature (`codesign -s - bin/kcs.macos`) and a downloaded file may carry the quarantine flag (`xattr -d com.apple.quarantine bin/kcs.macos`).

## What was verified, and where

| Area | How it was checked | Real machine? |
|---|---|---|
| Linux compiler and programs | the full regression suite `tests/run.sh` (several hundred checks) and the self-hosting fixed point | yes: a Linux 6.18 x86-64 machine |
| Windows | the same programs in a miniature PE loader (`tests/harness_exe_win.c`) with msvcrt/kernel32/ws2_32 shims; the rebuilt `kcs.exe` compiles byte-identically to the Linux build. On a real Windows computer the owner ran the `const_fn`, `match_patterns`, `checked_fns` and `trap_demo` examples | partly |
| macOS | programs run in the unicorn CPU emulator over a model of the macOS system-call ABI (`tests/macos_host.py`); `kcs.macos` rebuilds itself byte for byte there | **no real Mac** |
| RISC-V, AArch64 | small emulators in `tests/rv/` (UART, timer interrupt, Linux system calls); peripheral drivers against simulated devices | **no hardware, no QEMU** |
| TLS (KTLS 2.0.0), DNS | KTLS's own KingCobra matrix (143 checks: every group, key type, resumption, exporter) under both code generators; the Windows and macOS builds in the emulated hosts; DNS against a stub resolver. KTLS's Python interop tests against OpenSSL (its own suite) were not run here | not against the public internet |
| x86-64 hardware intrinsics, `lib/x86.kc`, `lib/hw.kc` | the 2.8.1 tests (`tests/hw_*.kc`): intrinsics natively, a freestanding kernel in the `hw_emu.py` CPU emulator, `lib/hw.kc` against sysfs and a pty | privileged instructions only in the emulator |
| IPv6 sockets | compiled; the address parser is tested; the sandbox kernel had no IPv6 so sockets were **not run** | no |

`tests/grammar_tour.kc` checks 50 language constructs and prints `grammar tour: 50 / 50 ok`; run it on your machine to confirm a build.

## Language limits

* No garbage collector; slices, `str` and `f"..."` allocate on the heap, and you free what you `alloc`.
* `int` is 64 bits (32 on `riscv32`). Narrowing conversions truncate silently (use `--check` to trap on arithmetic overflow; casts are not checked).
* Struct values are passed through hidden pointers: pass **pointers** to C functions.
* `*u8[4]` means a pointer to an array; use `int[N]` plus casts for tables of addresses.
* Closures capture by value, and only integers, bools, floats, pointers and functions.
* `async fn` takes up to 6 integer/pointer parameters, no struct values. `await` inside a worker-pool job is not allowed.
* `goto` is function wide but does not run pending `defer`s and cannot jump forward out of a `try`.
* `throw` does not run `defer`s of the frames it unwinds.
* `const fn` handles integers only (no pointers, strings, structs) and must be defined before use.
* Generic function bodies are type-checked per instance, when instantiated.
* Pattern matching works on integers, characters, enums, `Result` and structs; not on strings or arrays.
* `-O1` leaves functions with struct values, `defer`, generics, function pointers, closures, `goto`, slices and `...rest` to the stock generator.

## Not implemented

* async on aarch64 and riscv64 Linux (the scheduler's context switch is x86-64 only); Windows IOCP (the scheduler uses fibers and `select`-style polling, which limits very large connection counts)
* real monotonic clock on macOS
* `kcs lsp` on Windows
* UDP, IPv6, threads and async files on Windows
* a macro system beyond the textual preprocessor; hygiene or procedural macros
* compile-time evaluation of pointers, strings, structs
* Cortex-M, AVR, Xtensa; `-S` assembly output; linking of `.o`/`.a` inputs; DWARF for PE, Mach-O and non-x86 targets
* TLS server side, proxies, HTTP authentication and compression in the built-in HTTPS client
* an arm64-native macOS target
