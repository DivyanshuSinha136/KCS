<p align="center">
  <img src="docs/assets/hero.svg" alt="KCS — KingCobra Compiler Suite: a compiler that compiles itself" width="900">
</p>

<p align="center">
  <img src="docs/assets/stats.svg" alt="37 k lines of KingCobra · 0.2 s self-compile · 1.4 MB compiler · 9 targets · 4 KB hello world" width="900">
</p>

<p align="center">
  <a href="#what-is-kcs">What is KCS</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#self-hosting">Self-hosting</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#the-language">Language</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="FUNCTION.md">Functions</a> ·
  <a href="GRAMMAR.md">Grammar</a> ·
  <a href="kcs.toml.md">kcs.toml</a> ·
  <a href="RISCV.md">RISC-V</a> ·
  <a href="POINTER.md">Pointers</a> ·
  <a href="STRUCT.md">Structures</a> ·
  <a href="PACKAGE-PUBLISH.md">Publishing</a> ·
  <a href="CLI.md">CLI</a> ·
  <a href="ERROR.md">Errors</a> ·
  <a href="ARRAY.md">Arrays</a> ·
  <a href="STRING.md">Strings</a> ·
  <a href="ASYNC.md">Async</a> ·
  <a href="PATTERNS.md">Patterns</a> ·
  <a href="TOOLS.md">Tools</a> ·
  <a href="HARDWARE.md">Hardware</a> ·
  <a href="KTLS.md">TLS</a> ·
  <a href="#targets">Targets</a> ·
  <a href="#the--o1-optimizer">Optimizer</a> ·
  <a href="#benchmarks">Benchmarks</a> ·
  <a href="#status-and-honest-limitations">Status</a>
</p>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

## What is KCS?

**KCS** — the **K**ing**C**obra **C**ompiler **S**uite (`kcs`, source package *KCC*) — is a complete native compiler toolchain for the
**KingCobra** language, and it is **written in KingCobra**. The `kcs` binary compiles its own source code, byte for byte.

It is also **freestanding**. KCS does not use libc, a C compiler, an assembler, a linker, or any interpreter. It talks to the kernel through raw
system calls, encodes the machine instructions itself (x86-64, AArch64, RISC-V) and writes every output format itself (ELF, PE, Mach-O, flat
binaries, Intel HEX). The whole toolchain — compiler, package manager, TLS 1.3 stack, async runtime and language server — is a single static executable of **1,460,576 bytes** (it was 939,552 bytes at 2.6).

```console
$ bin/kcs examples/hello_linux.kc -o hello && ./hello
Hello from a freestanding Linux executable
$ ls -l hello
-rwxr-xr-x 1 you you 4096 hello          # a complete static executable: no libc, no loader, no dependencies
```

### Why it exists

| | |
|---|---|
| 🐍 **Self-hosting** | `kcs` builds `kcs`. Generation 2 and generation 3 are byte-identical — a fixed point that `bootstrap.sh` verifies before it installs anything. |
| 📦 **One file, no toolchain** | No `gcc`, `as`, `ld`, `make` or `libc` needed to *use* it. Copy one binary to a machine and compile. |
| 🎯 **Nine targets from one binary** | Linux · Windows · macOS · flat x86-64 · RISC-V 32/64 · AArch64, hosted *and* bare metal. Cross-compiling is just `--target=`. |
| ⚡ **A real optimizer** | `-O1` lowers to a virtual-register IR, allocates registers by linear scan and vectorizes with SSE2/AVX2. On the [benchmarks below](#benchmarks) it is **2.5× faster than LuaJIT** and **2× faster than Node.js** (geometric mean), within **1.3× of Rust**, and beats Rust on four of six kernels. It also compiles fast: **20,000 lines in 63 ms**. |
| 🧰 **Batteries included** | A cargo-style CLI (`kcs new/build/run/test/watch`), `kcs.toml` projects, a package manager with lock file and registry, and a built-in **HTTPS client** (TLS 1.3 via **KTLS**, also written in KingCobra, tested by installing a package from GitHub). |
| 💬 **Diagnostics you can read** | GCC-style errors with a caret, stable error codes (`kcs explain KC0201`), *did you mean…?* suggestions and JSON output for editors. |

<p align="center"><img src="docs/assets/terminal.svg" alt="Animated terminal: kcs new, kcs build --release, run, and a did-you-mean diagnostic" width="900"></p>

<p align="center"><sub>Real output from <code>kcs 2.10.2</code>.</sub></p>

## What is new since 2.6

Everything from 2.7 to **2.10.2** is documented in the pages linked below. The code samples of the new pages are compiled and run by `examples/tutorial/check.sh`.

| Area | What you get | Read |
|---|---|---|
| **Imports** | `import "f.kc" as ns;` rewritten (methods, static calls, generics through the alias), selective `import { a, B as C } from "f.kc";` | [GRAMMAR.md](GRAMMAR.md), [LANGUAGE.md](LANGUAGE.md) |
| **Async and networking** | `async fn`, `await`, `spawn`, `join`, `select`, `timeout`, `listen`/`accept`/`connect`/`send`/`recv`; stackful tasks on one event loop; Linux, Windows, macOS; **real DNS**; **TLS client** via `connect tls`; per-task `try`/`catch` | [ASYNC.md](ASYNC.md) |
| **Concurrency toolkit** | `Chan<T>`, `Mutex`, `WaitGroup`, `Ticker`, UDP and IPv6, a worker-thread pool, async file I/O | [ASYNC.md](ASYNC.md) |
| **Errors** | `Result<T, E>` with `Ok`/`Err` and the `?` operator; checked arithmetic (`checked_add`, `wrapping_add`); `--check` builds that trap on overflow, bounds and division by zero (exit 101) | [ERROR.md](ERROR.md), [TOOLS.md](TOOLS.md) |
| **Types** | interfaces and `dyn`, `impl Iface for Type`, generic bounds; `@align`, `@packed`, `@used`; UTF-8 and UTF-16 source, identifiers in any script | [STRUCT.md](STRUCT.md), [GRAMMAR.md](GRAMMAR.md) |
| **Patterns and compile time** | `match` with ranges, guards, bindings, `Ok`/`Err` and struct patterns and **exhaustiveness checks**; `const fn`; `static_assert`; `container_of` | [PATTERNS.md](PATTERNS.md) |
| **Systems and hardware** | `volatile`, `asm`, `loop`; **x86-64 hardware control** (CPUID, MSRs, control registers, GDT/IDT, `isr_*` interrupt handlers, `rep movs`, atomics), `lib/x86.kc`, `lib/hw.kc` (sysfs, I2C, SPI, GPIO, serial, `/dev/mem` on Linux), `kcs cpu` | [HARDWARE.md](HARDWARE.md), [RISCV.md](RISCV.md) |
| **Tools** | **DWARF 4** (`-g`) for gdb, `kcs fmt`, `kcs lint`, **`kcs lsp`** language server, `kcs doc`; semver ranges (`^1.2`, `~1.4`) with a pinned lock file | [TOOLS.md](TOOLS.md), [kcs.toml.md](kcs.toml.md), [CLI.md](CLI.md) |
| **TLS** | **KTLS 2.0.0**: TLS 1.3 with the post-quantum hybrid `X25519MLKEM768`, P-256/P-384, ChaCha20-Poly1305 and AES-GCM, Ed25519/ECDSA/RSA certificates, server mode, tickets, mutual TLS | [KTLS.md](KTLS.md) |

## Quick start

**Linux (x86-64)**

```sh
bin/kcs prog.kc -o prog          # static executable, no libc
sh bootstrap.sh                  # rebuild KCS with itself and check the fixed point
sh tests/run.sh                  # regression suite (~350 checks)
sudo make install                # kcs, man page, shell completions, standard library
```

**Windows** — no WSL, no other tools. `bin\kcs.exe` is KCS compiled for Windows by KCS, and it has been tested on real Windows.

```bat
bin\kcs.exe examples\hello_win.kc -o hello.exe
bootstrap.bat                    :: rebuild kcs.exe with itself and check the fixed point
```

**A project** (cargo-style workflow):

```sh
kcs new hello && cd hello        # kcs.toml, src/main.kc, tests/smoke.kc, .gitignore
kcs run                          # build (debug, -O0 -g) and run
kcs build --release              # -O1, no symbols  →  build/release/hello
kcs check                        # parse + type-check with -Wall, writes nothing
kcs test                         # compile and run every tests/*.kc that has `fn main`
kcs watch run                    # rebuild and rerun when a source file changes
```

**GCC-style one-shot** (when you just want a binary):

```sh
kcs prog.kc -o prog                               # static Linux x86-64 executable
kcs prog.kc -O1 -mavx2 -mfma -o prog              # optimizing back end, AVX2 vector loops, fused multiply-add
kcs lib.kc -c                                     # ELF relocatable object (link it with gcc/ld)
kcs lib.kc -shared -o lib.so                      # shared library
kcs prog.kc --target=windows -o prog.exe          # cross-compile: windows · macos · riscv64 · aarch64 · flat …
kcs blink.kc --target=riscv32 -o blink.hex        # Intel HEX for a microcontroller
```

<details>
<summary><b>More commands</b> — packages, registry, HTTPS, diagnostics</summary>

```text
kcs init | new <dir>            create a project here / in a new directory
kcs install | uninstall | use | list | paths      package store (~/.kcs/packages/<name>/<version>)
kcs add | remove | update | fetch | vendor | verify | tree | patch     dependencies of a project (git, registry, path)
kcs publish | search | yank     registry (index files + git tags; SHA-256 of every package is enforced)
kcs get <url> [-o file]         built-in HTTPS client (HTTP/1.1 over TLS 1.3, redirects, chunked bodies)
kcs doctor | cpu | targets | explain KC0201 | completions bash|zsh|fish | help [topic] | version
kcs fmt | lint | doc | lsp      format / style findings / API reference from /// comments / language server (stdio)
kcs --check prog.kc             run-time traps for overflow, bounds and division by zero (exit 101)
```

`kcs.lock` pins every git/registry dependency by commit **and** by a SHA-256 of its files, so a moved tag or a tampered copy is refused.
Errors carry stable codes and a one-line fix hint; `-fdiagnostics-format=json` emits one JSON object per diagnostic.
Everything is documented in **[docs/REFERENCE.md](docs/REFERENCE.md)** (the full command, language, built-in and target reference).
</details>

## GitHub Actions

The repository is also a **composite action** that installs `kcs` for the runner's platform and can prove, on that runner, that the compiler rebuilds itself.

```yaml
jobs:
  build:
    runs-on: ubuntu-latest          # or windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: OWNER/REPO@v1         # this repository
        with:
          verify-bootstrap: true    # kcs -> kcc2 -> kcc3 must be byte-identical (default)
      - run: kcs build --release
```

| | |
|---|---|
| **Linux x86-64** | uses `bin/kcs`; verification runs `sh bootstrap.sh` |
| **Windows x86-64** | uses `bin/kcs.exe`; verification runs `bootstrap.bat` |
| **macOS, ARM runners** | refused with a clear error: there is no tested macOS build, and `kcs` itself is an x86-64 executable |

| input | default | meaning |
|---|---|---|
| `verify-bootstrap` | `true` | rebuild `kcs` with itself twice and fail the job unless the last two generations are identical. The verified build is the one installed |
| `add-to-path` | `true` | put `kcs` on `PATH` for the following steps |

Outputs: `kcs-path`, `kcs-version`, `kcs-sha256`, `bootstrap-verified`. The action works on a private copy, so it never modifies the checkout, and writes the version and hash to the job summary.

This repository's own workflows are in [`.github/workflows/`](.github/workflows/): **`ci.yml`** runs the action on Linux and Windows, checks that the shipped `bin/kcs`, `kcs.exe` and `kcs.macos` are exactly what `kcs` produces, then runs the regression suite and the tutorial check; **`release.yml`** repeats the reproducibility check on a `v*` tag and publishes the binaries with `SHA256SUMS`.

## Self-hosting

<p align="center"><img src="docs/assets/bootstrap.svg" alt="bin/kcs compiles src/main.kc into kcc2, kcc2 compiles it into kcc3, and cmp shows both are byte-identical" width="900"></p>

| generation | compiler | input | output |
|---|---|---|---|
| seed | `bin/kcs` (or one rebuilt by `contrib/stage0/rebuild-seed.sh`) | `src/main.kc` | `build/kcc2` |
| 2 | `build/kcc2` | `src/main.kc` | `build/kcc3` |

`kcc2` and `kcc3` must be **byte-identical**. `bootstrap.sh` checks that and only then installs `bin/kcs`:

```console
$ time sh bootstrap.sh
gen 1: kcs -> kcc2
gen 2: kcc2 -> kcc3
fixed point reached: kcc2 == kcc3 (939552 bytes, sha256 662a5aa86d4ca2da)
real    0m0.346s
```

Both generations — about 27,000 lines of KingCobra each — take **0.35 s** in total. The shipped seed itself can be rebuilt from scratch:
`contrib/stage0/rebuild-seed.sh` starts from the KingCobra interpreter-hosted compiler, compiles an older KCS snapshot (`contrib/stage0/src`),
which compiles the current sources until a fixed point is reached — and the result is byte-identical to the shipped `bin/kcs`.

## Architecture

<p align="center"><img src="docs/assets/pipeline.svg" alt="Compiler pipeline: lexer, parser, checker, then stock generator or -O1 optimizer, then x86-64 / AArch64 / RISC-V encoders and ELF / PE / Mach-O / flat writers" width="900"></p>

There is no assembler or linker stage because **KCS is the assembler and the linker**: each back end appends encoded instructions to a module model
(`obj.kc`) and a container writer lays out headers, sections, relocations and imports.

| area | files | lines | what it does |
|---|---|---:|---|
| front end | `lex.kc` `parse.kc` `types.kc` | 2,789 | tokens, preprocessor (`#define #if #include`, macros with `#` and `##`), AST, constant folding, generics, namespaces |
| checker + stock generator | `gen.kc` | 3,159 | type checking, warnings, hints, one-pass code generation |
| `-O1` optimizer | `o1.kc` `o1ir.kc` `o1lw.kc` `o1st.kc` `o1opt.kc` `o1ra.kc` `o1em.kc` | 5,490 | virtual-register IR, optimizations, linear-scan allocation, x86-64 emission, vectorizer |
| encoders | `x64.kc` `a64.kc` `rv.kc` | 1,636 | x86-64 (integer, SSE2, AVX2, FMA), AArch64, RISC-V RV32/RV64 IMAFD |
| containers | `elf.kc` `pe.kc` `macho.kc` `obj.kc` | 1,169 | ELF (exe, `.o`, `.so`, flat), PE (exe, dll), Mach-O (exe, dylib) |
| runtime | `rt.kc` `fp.kc` `builtins.kc` | 3,298 | syscalls, heap, exact decimal→double, `printf`, correctly-rounded math library, `qsort`, … |
| tooling | `cli.kc` `main.kc` `pkg.kc` `dep.kc` `depcmd.kc` `diag.kc` | 4,695 | project file, build cache, packages, lock file, diagnostics |
| networking | `net.kc` `http.kc` `tls/` | 3,871 | DNS over UDP, HTTP/1.1, **KTLS**: TLS 1.3 with X25519, ChaCha20-Poly1305, AES-GCM and X.509 chains |

## The language

KingCobra is a small, C-like systems language with modern conveniences. `kcs` compiles the *native core* of it — exactly the subset `kcs` is written in.

```rust
struct Vec2 { x: float, y: float }

impl Vec2 {
    fn len(self) -> float { return sqrt(self.x * self.x + self.y * self.y); }
    fn scale(self, k: float) { self.x = self.x * k; self.y = self.y * k; }
}

fn largest<T>(a: T, b: T) -> T { return a > b ? a : b; }          // generics: one instance per type

enum Shape { Circle, Square, Triangle }
fn sides(s: Shape) -> int {
    return match (s) { Shape.Circle => 0, Shape.Square => 4, _ => 3 };
}

fn main() -> int {
    var v = Vec2 { x: 3.0, y: 4.0 };
    println(f"|v| = {v.len()}");                                  // f-strings
    v.scale(2.0);
    println(f"|2v| = {v.len()}, max(7, 12) = {largest(7, 12)}");

    let offset = 100;
    let shift = fn(n: int) -> int { return n + offset; };         // closures capture by value
    println(f"closure: {shift(23)}, square has {sides(Shape.Square)} sides");

    var total = 0;
    for (i in 1..11) { total += i * i; }
    println(f"sum of squares: {total}");
    return 0;
}
```

```console
$ kcs tour.kc -o tour && ./tour
|v| = 5
|2v| = 10, max(7, 12) = 12
closure: 123, square has 4 sides
sum of squares: 385
```

| | |
|---|---|
| **Types** | `int i8 i16 i32 u8 u16 u32 u64 usize bool float f64 f32 string *T T[N] fn(A) -> R`, `struct`, `packed struct`, `union`, `enum`, type aliases |
| **Control flow** | `if while do for` (ranges, arrays, `(i, x in a)`), labeled `break`/`continue`, `switch`, `match`, `goto`, `defer`, `try/catch/throw` |
| **Abstraction** | `impl` methods, generic functions and structs, namespaces (`import "x.kc" as ns;`), default arguments, `...rest` parameters, closures, slices, destructuring |
| **Systems** | `syscall`, port I/O, atomics, `fnaddr`/`callp`, `packed struct`, `unsafe {}`, bare-metal interrupts (`isr_*`), raw MMIO via pointers |
| **Preprocessor** | object- and function-like macros, `#x` stringify, `a ## b` paste, variadic macros, `#if defined()`, `#error` |
| **Built-ins** | `print`/`printf` (C-exact float formatting), `alloc`/`free` with leak and double-free detection, `qsort`, string and math functions — only what a program calls is emitted ([full list](FUNCTION.md)) |

**New to KingCobra?** Start with the illustrated, runnable **[language tutorial → LANGUAGE.md](LANGUAGE.md)** (fourteen chapters, every program verified).
The grammar, with railroad diagrams and a guide to writing libraries and packages, is in **[GRAMMAR.md](GRAMMAR.md)**. Every key of the project file, with dependencies, `kcs.lock` and publishing, is in **[kcs.toml.md](kcs.toml.md)**. Writing for RISC-V — bare metal, your own kernel and Linux programs — is in **[RISCV.md](RISCV.md)**. How pointers are defined, work and are cast is in **[POINTER.md](POINTER.md)**. Structures — fields, copies, methods, layout, packed structs and unions — are in **[STRUCT.md](STRUCT.md)**. Publishing your own packages — layout, versions, tags, registries, yanking and CI — is in **[PACKAGE-PUBLISH.md](PACKAGE-PUBLISH.md)**. Every `kcs` command, option, target, error code and environment variable is in **[CLI.md](CLI.md)**. Every error — what it means, why it happens and how to fix it — is in **[ERROR.md](ERROR.md)**. Arrays — declaring, indexing, grids, slices, memory layout and the traps — are in **[ARRAY.md](ARRAY.md)**. Strings — literals, f-strings, comparing, UTF-8, ownership and the missing helpers — are in **[STRING.md](STRING.md)**. Every built-in function, with examples, is in **[FUNCTION.md](FUNCTION.md)**. The complete reference is **[docs/REFERENCE.md](docs/REFERENCE.md)**.

## Targets

<p align="center"><img src="docs/assets/targets.svg" alt="Nine KCS targets: linux, windows, macos, flat, riscv32, riscv64, riscv64-elf, aarch64, aarch64-elf" width="900"></p>

The same hello-world compiled for each hosted target (sizes as written by `kcs 2.10.2`):

| `--target=` | output | size |
|---|---|---:|
| `linux` (default) | static ELF64, x86-64 | 4,096 B |
| `windows` | PE32+ `.exe` (imports `msvcrt.dll` / `kernel32.dll`) | 6,656 B |
| `macos` | Mach-O executable | 8,200 B |
| `riscv64` | static ELF64, RISC-V (double-float ABI) | 8,192 B |
| `aarch64` | static ELF64, ARM64 | 8,192 B |

For comparison, the same program through GCC 13.3 is 15,960 B dynamically linked and 785,328 B statically linked.

Bare-metal targets (`riscv32`, `riscv64-elf`, `aarch64-elf`, `flat`) set up the stack, copy `.data`, clear `.bss`, install a trap handler (`trap_handler` / `isr_*`)
and emit `.bin`, `.hex` or `.elf`. A small MCU helper library (`lib/`) ships register-level drivers written in KingCobra: GPIO/HAL, bit-banged **I²C** and **SPI**
(with 25-series NOR flash commands), **UART** (16550, PL011, soft UART), **CAN** (frames, bit timing, J1939, MCP2515) and a **USB 2.0 device stack** (CDC-ACM, HID).

> **Verification status.** **Tested on real Linux x86-64 and real Windows x86-64.** Linux is built, run and regression-tested natively, and the Windows build has been run on a real
> Windows machine. The other targets were verified in emulators written for this project or in `unicorn`: Mach-O in a CPU emulator, RISC-V and AArch64 in `tests/rv/rvemu.py`.
> Nothing has been run on real macOS, QEMU or embedded hardware yet — see [Status](#status-and-honest-limitations).

## The `-O1` optimizer

<p align="center"><img src="docs/assets/optimizer.svg" alt="The -O1 optimizer in three phases: AST peepholes and inlining, IR with linear-scan register allocation, vectorization and tensor passes" width="900"></p>

`-O1` selects a second code generator that works on a virtual-register IR. Per function it lowers the AST to IR, optimizes it, allocates registers with
linear scan and emits x86-64 directly. `-fo1-report` tells you what it did, function by function:

```console
$ kcs tour.kc -O1 -fo1-report -o tour
o1: optimized Vec2.len (13 IR, 0 spills)
o1: optimized Vec2.scale (11 IR, 0 spills)
o1: kept stock code for sides (unsupported expression)
o1: kept stock code for main (language feature outside the -O1 subset)
```

**What that means for the machine code.** The same loop — `gy[i] = gx[i] * a + gy[i]` — through the stock generator (`-O2`) and through `-O1 -mavx2 -mfma`
(real `objdump -d -M intel` output, trimmed):

<table>
<tr><th>stock generator (<code>-O0</code> / <code>-O2</code>)</th><th><code>-O1 -mavx2 -mfma</code></th></tr>
<tr><td>

```asm
; one element per iteration, every temporary
; goes through the stack
mov  rax, [rbp-0x18]     ; i
shl  rax, 3
push rax                 ; address temp
lea  rax, [rip+gx]
push rax
mov  rax, [rbp-0x18]
shl  rax, 3
pop  rcx
add  rax, rcx
mov  rax, [rax]          ; x[i]
mov  rcx, [rbp-0x10]     ; a
movq xmm0, rax
movq xmm1, rcx
mulsd xmm0, xmm1
movq rax, xmm0
push rax
; … ~40 more instructions per element
```

</td><td>

```asm
vbroadcastsd ymm1, xmm0       ; a, once
; 16 doubles per iteration (4 × ymm),
; alias-checked, scalar tail afterwards
.loop:
vmovupd ymm2, [rsi+r9*8]      ; x[i..i+3]
vmulpd  ymm2, ymm2, ymm1
vmovupd ymm3, [rdi+r9*8]      ; y[i..i+3]
vaddpd  ymm2, ymm2, ymm3
vmovupd [rdi+r9*8], ymm2
; … same for +0x20, +0x40, +0x60
add  r9, 0x10
cmp  r9, r10
jl   .loop
vzeroupper
```

</td></tr>
</table>

Highlights: algebraic identities that hold even when no operand is constant (`x^x`, `x&~x`); `÷`/`%` by constants through multiply-high; compile-time evaluation of calls
with constant arguments; inlining (including two levels of self-recursion); loop-invariant hoisting; `cmov` for side-effect-free `if`/`?:`; compare-and-branch macro-fusion;
an SSE2/AVX2 loop vectorizer with a runtime alias check; a tensor pass that unroll-and-jams GEMM `k` loops (bit-identical results); and opt-in FMA.

> **Tip — put hot loops in their own function.** `-O1` leaves a function on the stock generator if it uses something outside the IR subset (struct values, `defer`,
> closures, `goto`, a call to an intrinsic such as `println` …). A kernel written inline in a `main` that prints its result runs at stock speed; moving it into
> `fn kernel() -> int` lets `-O1` see it. The gap is the one in the [benchmarks](#benchmarks) between default and `-O1`: about 2.5× by geometric mean, 21× on a GEMM loop.

## Benchmarks

Six small kernels, each written in KingCobra, Rust, LuaJIT, Node.js, Lua 5.4 and Python, all pinned to one CPU. Every number is **nanoseconds per unit of work**, and the
work counts are exact: 126 M calls in `fib(38)`, 60 M sieve elements, 81 M multiply-adds, 428 M Collatz steps, 40 M `sqrt` iterations and 225 M insertion-sort shifts.
> **Not re-measured for 2.10.2.** These numbers were measured with kcs 2.6.0 on the author's hardware. The optimizer was not changed on purpose since, but I did not re-run the benchmarks, so treat them as 2.6.0 figures.

Compiled languages report the best of 7 runs, the JITs the best of 3, Lua 5.4 the best of 2 and Python a single run.

<p align="center"><img src="docs/assets/bench.svg" alt="Log-scale bar charts of nanoseconds per unit of work for six kernels across KCS -O1, KCS default, Rust, LuaJIT, Node.js, Lua 5.4 and Python" width="900"></p>

### ns per unit of work (lower is faster)

| ns per … | `fib` call | `sieve` element | `matmul` mul-add | `collatz` step | `sqrt` iteration | `isort` shift | geometric mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| kcs `-O1` | 0.96 | **4.62** | **0.54** | **0.84** | 16.24 | **0.31** | **1.48** |
| kcs default | 2.04 | 10.51 | 2.11 | 2.09 | 16.23 | 1.62 | 3.68 |
| Rust | **0.61** | 5.22 | 0.65 | 1.02 | **2.67** | 0.40 | **1.14** |
| LuaJIT | 2.79 | 14.66 | 1.94 | 3.49 | 4.76 | 1.77 | 3.64 |
| Node.js | 2.52 | 6.86 | 1.62 | 10.04 | 3.16 | 0.84 | 3.01 |
| Lua 5.4 | 15.27 | 85.84 | 23.84 | 14.37 | 19.23 | 13.53 | 22.11 |
| Python | 24.46 | 102.38 | 83.18 | 43.53 | 58.77 | 44.51 | 53.60 |

### Speed-up of kcs `-O1` over each (above 1× means kcs is faster)

| | `fib` | `sieve` | `matmul` | `collatz` | `sqrt` | `isort` | geometric mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rust | 0.63× | 1.13× | 1.19× | 1.21× | 0.16× | 1.28× | **0.78×** |
| LuaJIT | 2.91× | 3.17× | 3.57× | 4.14× | 0.29× | 5.62× | **2.47×** |
| Node.js | 2.63× | 1.49× | 2.97× | 11.90× | 0.19× | 2.66× | **2.04×** |
| Lua 5.4 | 15.96× | 18.59× | 43.88× | 17.04× | 1.18× | 43.03× | **14.98×** |
| Python | 25.56× | 22.17× | 153.12× | 51.63× | 3.62× | 141.58× | **36.32×** |

The default `kcs` (no `-O1`) against the same languages — it is roughly level with LuaJIT and Node.js, and 6× and 15× faster than Lua 5.4 and Python:

| | `fib` | `sieve` | `matmul` | `collatz` | `sqrt` | `isort` | geometric mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rust | 0.30× | 0.50× | 0.31× | 0.49× | 0.16× | 0.25× | 0.31× |
| LuaJIT | 1.36× | 1.40× | 0.92× | 1.67× | 0.29× | 1.09× | 0.99× |
| Node.js | 1.24× | 0.65× | 0.77× | 4.80× | 0.19× | 0.52× | 0.82× |
| Lua 5.4 | 7.48× | 8.17× | 11.30× | 6.88× | 1.18× | 8.35× | 6.01× |
| Python | 11.99× | 9.75× | 39.44× | 20.83× | 3.62× | 27.47× | 14.56× |

### Against hand-written assembly

Two assembly versions of the same six kernels: **direct** (a straightforward scalar translation) and **tuned** (register tiling, `bsf` run-stripping, and so on).
Ratios are time ÷ time, so above 1.0 means the first is slower.

| | `fib` | `sieve` | `matmul` | `collatz` | `sqrt` | `isort` | geometric mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| kcs `-O1` / asm direct | 0.84 | 0.80 | 1.13 | 1.00 | 1.87 | 1.16 | **1.09** |
| kcs `-O1` / asm tuned | 1.53 | 1.00 | 3.77 | 1.44 | 12.20 | 1.56 | 2.33 |
| kcs default / asm direct | 1.81 | 1.91 | 4.43 | 2.42 | 1.88 | 5.82 | 2.72 |
| gcc `-O2` / asm tuned | 0.69 | 0.96 | 3.41 | 2.00 | 2.00 | 1.34 | 1.52 |
| asm direct / asm tuned | 1.82 | 1.25 | 3.35 | 1.45 | 6.51 | 1.34 | 2.14 |

### Matrix multiply and the tensor optimizer

The GEMM-shaped loop that the tensor optimizer targets, timed on its own (81 M multiply-adds; `kcs -O1` unless noted):

| | ms | ns per mul-add |
|---|---:|---:|
| kcs `-O1`, tensor optimizer on | 11.2 | 0.14 |
| kcs `-O1 -fno-tensor-opt` | 15.7 | 0.19 |
| previous kcs version, `-O1` | 17.6 | 0.22 |
| kcs default | 208.8 | 2.58 |
| gcc `-O2` / `-O3` / `-O3 -march=native` | 17.3 / 13.6 / 9.4 | 0.21 / 0.17 / 0.12 |
| asm tuned (SSE2 4×4 tile) | 11.9 | 0.15 |
| asm direct (scalar) | 39.8 | 0.49 |

At two problem sizes, against every language:

| | 300×300 ×3 ms | ns per mul-add | 600×600 ×1 ms | ns per mul-add |
|---|---:|---:|---:|---:|
| kcs `-O1` (tensor opt) | 11.2 | 0.139 | 60.6 | 0.281 |
| kcs `-O1 -fno-tensor-opt` | 15.7 | 0.194 | 69.0 | 0.320 |
| kcs `-O1 -mavx2` | 9.1 | 0.112 | 55.1 | 0.255 |
| kcs `-O1 -march=native` | 9.0 | 0.111 | 54.4 | 0.252 |
| kcs default (`-O2`) | 238.6 | 2.946 | 604.2 | 2.797 |
| asm tuned (SSE2 register tile)¹ | 12.0 | 0.148 | – | – |
| gcc `-O2` | 29.8 | 0.368 | 109.7 | 0.508 |
| gcc `-O3` | 14.0 | 0.172 | 82.1 | 0.380 |
| gcc `-O3 -march=native` | 9.9 | 0.122 | 65.6 | 0.304 |
| Rust indexed `-O3` | 18.7 | 0.231 | 81.3 | 0.377 |
| Rust iterators `-O3` | 17.0 | 0.209 | 81.0 | 0.375 |
| Rust iterators `-O3 target-cpu=native` | 20.9 | 0.259 | 77.1 | 0.357 |
| Node.js | 140.8 | 1.738 | 329.8 | 1.527 |
| LuaJIT | 84.0 | 1.038 | 232.3 | 1.076 |
| Lua 5.4 | 1,596 | 19.704 | 4,136 | 19.150 |
| Python (pure) | 4,342 | 53.599 | 12,268 | 56.794 |

<sub>¹ The tuned assembly is fixed at 300×300 ×3, so it has no 600×600 figure.</sub>

Speed-up of `kcs -O1` with the tensor optimizer over each (above 1× means kcs is faster):

| | 300×300 ×3 | 600×600 ×1 |
|---|---:|---:|
| kcs `-O1` without the optimizer | 1.40× | 1.14× |
| kcs default (`-O2`) | 21× | 10× |
| gcc `-O2` | 2.65× | 1.81× |
| gcc `-O3` | 1.24× | 1.35× |
| Rust (indexed / iterators) | 1.66× / 1.51× | 1.34× / 1.34× |
| asm tuned | 1.07× | – |
| Node.js | 12.5× | 5.4× |
| LuaJIT | 7.5× | 3.8× |
| Lua 5.4 | 142× | 68× |
| Python | 386× | 202× |

### A vectorizable kernel

Four loops, 1.31 billion element-operations:

| | ms | ns per element-op |
|---|---:|---:|
| kcs default | 2,553 | 1.948 |
| kcs `-O1` (SSE2) | 558 | 0.426 |
| kcs `-O1 -mavx2` | 226.5 | 0.173 |
| gcc `-O3 -march=native` | 226.8 | 0.173 |
| asm AVX2 (four loops, like the source) | 225.7 | 0.172 |
| asm AVX2 fused (one pass) | 236.8 | 0.181 |

### How to read this

* **`-O1` is the optimizer; the default is not.** `-O0`/`-O2`/`-O3`/`-Os` all select the stock one-pass generator (values live in memory slots, no register allocation). Use `-O1`
  (or `kcs build --release`) when speed matters: it is **2.5×** faster by geometric mean on the six kernels (1.48 vs 3.68 ns), and 21× faster on `matmul`'s GEMM loop.
* **With `-O1`, KCS is in compiled-language territory.** It is **0.78×** Rust by geometric mean (1.30× slower) and **2.5× / 2.0×** faster than LuaJIT / Node.js. It beats Rust on four of the six kernels
  (`sieve`, `matmul`, `collatz`, `isort`) by 13–28%.
* **Where KCS loses:**
  * `sqrt` loop (0.16× Rust): 16.2 ns per iteration, essentially the same as the default generator's 16.2 ns, so this kernel is most likely not being optimized at all by `-O1`. It is the single biggest
    gap: on the other five kernels `kcs -O1` is about 5% ahead of Rust by geometric mean.
  * `fib` (0.63× Rust): Rust unrolls the recursion much deeper than the two levels `kcs -O1` inlines.
* **The tensor optimizer pays for itself.** Unroll-and-jam of the GEMM `k` loop is 1.40× faster at 300×300 and 1.14× at 600×600 than `-fno-tensor-opt`, and 1.57× faster than the previous release. `kcs -O1`
  is 1.24× faster than `gcc -O3` at 300×300 (1.35× at 600×600) and, with `-mavx2`, level with `gcc -O3 -march=native` (9.1 vs 9.9 ms; 55.1 vs 65.6 ms).
* **AVX2 closes the vector gap.** On the vectorizable kernel `kcs -O1 -mavx2` ties `gcc -O3 -march=native` and hand-written AVX2 assembly (0.173 ns per element-op each), and is 11× faster than default `kcs`.
* **Hand-written assembly is not automatically fastest.** A straightforward scalar assembly translation is *slower* than `kcs -O1` on `fib` and `sieve` (ratios 0.84 and 0.80), ties on `collatz`, and is 1.09× slower overall. Tuning —
  register tiles, `bsf` — is what opens a gap, mostly in `matmul` (3.8×) and the `sqrt` loop (12×).

### Compile speed and binary size

Speed is not only about generated code. `kcs` compiles a 20,006-line generated program in **63 ms**, against 1.2 s for `gcc -O0` and 6.0 s for `gcc -O2`:

<p align="center"><img src="docs/assets/compile.svg" alt="Log-scale bars of seconds to compile a 20,000-line program with kcs, zig, go, gcc, rustc and nim" width="900"></p>

| toolchain | 20 k-line compile | lines/s | six small programs (mean) | hello world | hello, stripped | 20 k-line binary |
|---|---:|---:|---:|---:|---:|---:|
| **kcs default** | **0.063 s** | **317,791** | **1.2 ms** | **4,096 B** | **4,096 B** | 471,040 B |
| kcs `-O1` | 0.246 s | 81,377 | 1.8 ms | 4,096 B | 4,096 B | 364,544 B |
| gcc `-O0` | 1.19 s | 16,748 | 25 ms | 15,960 B | 14,472 B | 527,408 B |
| gcc `-O2` | 6.03 s | 3,319 | 37 ms | 15,960 B | 14,472 B | 304,136 B |
| gcc `-O2 -static` | 7.16 s | 2,795 | 49 ms | 785,328 B | 706,576 B | 1,061,152 B |
| g++ `-O2` | 6.14 s | 3,260 | 112 ms | 15,960 B | 14,472 B | 310,584 B |
| rustc `opt-level=0` | 2.92 s | 6,862 | 187 ms | 13,249,656 B | 375,192 B | 15,440,008 B |
| rustc `opt-level=3` | 3.54 s | 5,648 | 180 ms | 13,249,280 B | 375,192 B | 13,249,528 B |
| go build | 1.00 s | 18,009 | 120 ms | 1,893,801 B | 1,231,928 B | 2,663,959 B |
| zig Debug | 0.92 s | 21,693 | 609 ms | 10,442,466 B | 2,606,296 B | 20,142,925 B |
| zig ReleaseFast | 2.24 s | 8,952 | 157 ms | 1,024,056 B | 8,144 B | 1,024,584 B |
| zig ReleaseSmall | 93.4 s | 214 | 94 ms | 4,912 B | 2,432 B | 164,584 B |
| nim `c -d:release` | 26.9 s | 669 | 1,809 ms | 88,512 B | 76,072 B | 1,912,920 B |

Every toolchain's output on the large program was checked for correctness. `kcs` has the fastest compile in every column and the smallest unstripped hello world, but not the smallest binaries
everywhere: `gcc -O2` (304 KB) and `zig ReleaseSmall` (165 KB) produce smaller 20 k-line binaries than `kcs` (471 KB default, 365 KB with `-O1`), and `zig ReleaseSmall` strips a hello world down to 2,432 B.
Per-program numbers are in [`bench/data/`](bench/data/).

### Methodology and caveats

| | |
|---|---|
| **Pinning** | One pinned CPU. Best of 7 for compiled languages, 3 for JITs, 2 for Lua 5.4, 1 for Python |
| **Work units** | Exact counts, so ns per unit is comparable across kernels and languages |
| **Raw data** | [`bench/data/`](bench/data/): `languages.csv` (the table above), `benchmark_ns.csv` (a wider run that adds C, C++, Go and Nim), `compile_size_detail.csv` and `compile_size_summary.csv` |
| **Limits** | Six micro-kernels are not SPEC. Absolute numbers will move on other hardware; the *ratios* are the interesting part. No PGO, no LTO. The Python figure is a single run |

`bench/data/benchmark_ns.csv` is a separate, wider run that also covers C, C++, Go and Nim. Its geometric means in ns per unit are C 0.97, C++ 0.98, Rust 1.19, Go 1.47, Nim 1.62, kcs `-O1` 1.53, LuaJIT 3.74, Node.js 3.21, kcs default 3.71, Lua 5.4 22.15
and Python 53.06, so `kcs -O1` lands between Go and Nim in that run. It was measured separately from the tables above, so compare rows within one run rather than across them.

The charts are drawn from the CSVs, so they cannot drift from the tables:

```sh
python3 docs/assets/generate.py             # redraws bench.svg and compile.svg from bench/data/
```

`bench/run.py` is the earlier five-kernel harness (`kcs` vs GCC vs hand-written assembly, `bench/kc/ c/ asm/`); it still runs and writes `bench/results.{json,md}`, but those results no longer feed the charts above.

## Status and honest limitations

* **Tested on real systems:** Linux x86-64 and Windows x86-64. On Linux that includes the self-hosting fixed point and the regression suite (`sh tests/run.sh`; `xxd` is needed for one check and `pip install unicorn lief` enables the emulator-based ones).
* **KTLS:** with the 1.x library, installing a package over HTTPS with the built-in client succeeded against the real internet, e.g. `kcs install https://github.com/DivyanshuSinha136/TarboCharger@1.0.0`. Since 2.10.2 the compiler embeds **KTLS 2.0.0**; its own KingCobra test (143 checks: every key-exchange group and key type, resumption, exporter) passes under both code generators, but the 2.0.0 library has **not** been re-run against a public server by the person who wrote this update. Re-run the install command above on your machine to confirm.
* **Verified in emulators only:** macOS Mach-O (CPU emulator; dynamic executables and dylibs are validated structurally, never loaded by `dyld`, no code signature),
  flat x86-64 images (`unicorn`), RISC-V and AArch64 (`tests/rv/rvemu.py`). **Try the AArch64 back end on real hardware or QEMU before you rely on it.**
* **Async and networking:** `async` and `connect tls` are for x86-64 executables (Linux, Windows, macOS); there is no async on RISC-V or AArch64 and no Windows IOCP. UDP, IPv6 sockets, the worker-thread pool and async file I/O are Linux and macOS only, and the IPv6 sockets were compiled but never run (the test machine's kernel had no IPv6). `kcs lsp` is Linux and macOS only. macOS has no monotonic clock reachable through raw system calls, so timers use a wall clock that is clamped never to run backwards.
* **Run-time checks:** `--check` works on the x86-64 targets only.
* **Compile time:** `const fn` evaluates integers only; the macro system is still the textual preprocessor.
* **Optimizer:** `-O1` is x86-64 only; RISC-V and AArch64 use the one-pass generator. `-O2`/`-O3`/`-Os` are aliases for the stock generator.
* **Not provided:** `-S` (assembly output), linking of `.o`/`.a` inputs, DWARF for non-x86 and for PE/Mach-O output (DWARF exists for static x86-64 Linux executables), 128-bit integers and `long double`, ARM Cortex-M (Thumb-2), AVR and Xtensa targets, proxies and IPv6 in the built-in HTTPS client.
* **Language subset:** `kcs` compiles the native core of KingCobra; the interpreter-hosted compiler still has the `std.*` modules, dynamic arrays and maps, and closures that share variables by reference.

## Repository layout

```text
bin/kcs  bin/kcs.exe        seed compiler for Linux x86-64 / Windows (built by this very source)
src/                        the compiler: lexer, parser, checker, -O1, encoders, container writers, CLI, packages, TLS
lib/                        async, chan, result (embedded in the compiler) · MCU libraries: rv, mcu, hal, i2c, spi, uart, can, usb · x86 (kernel helpers) and hw (Linux hardware access)
examples/                   hello_linux · hello_win · blink_rv32 · tutorial/ (the 15 programs of LANGUAGE.md + check.sh)
tests/                      test programs, golden outputs and emulators; run.sh drives ~350 checks, tests/rv/ holds the RISC-V/AArch64 emulator
bench/                      benchmarks: data/ (CSVs behind the charts) · kc/ c/ asm/ run.py (five-kernel KCS vs GCC vs asm harness)
contrib/                    stage0 seed rebuild, shell completions, generators
LANGUAGE.md                 illustrated language tutorial
FUNCTION.md                 the built-in functions, with pictures
GRAMMAR.md                  the full grammar, railroad diagrams, how to write libraries and packages
kcs.toml.md                 every kcs.toml key, dependencies, kcs.lock, publishing
RISCV.md                    RISC-V: bare metal, own kernel, Linux programs
POINTER.md                  pointers: define, work, arithmetic, casts, heap
STRUCT.md                   structures: fields, copies, methods, layout, unions
PACKAGE-PUBLISH.md          publishing packages: tags, registries, yank, CI
CLI.md                      the kcs command line: commands, options, targets, error codes
ERROR.md                    every error explained: cause, fix, silent traps, runtime failures
ARRAY.md                    arrays: declare, index, grids, slices, heap, memory, traps
STRING.md                   strings: literals, f-strings, compare, UTF-8, ownership, toolkit
ASYNC.md                    tasks, await, select, TCP/UDP, DNS, TLS, channels, mutexes, worker pool, async files
PATTERNS.md                 match patterns, exhaustiveness, const fn, static_assert, the preprocessor
TOOLS.md                    -g (DWARF), --check, kcs fmt / lint / lsp / doc, semver
HARDWARE.md                 x86-64 hardware control, interrupt handlers, lib/x86.kc, lib/hw.kc, kcs cpu
KTLS.md                     the TLS 1.3 library: connect tls, calling it from KingCobra and from C
action.yml                  composite GitHub Action: installs kcs, verifies the bootstrap
.github/workflows/          ci.yml and release.yml
docs/                       REFERENCE.md (full reference) and assets/ (the SVGs in the README and tutorial, and their generators)
man/kcs.1                   manual page
bootstrap.sh  bootstrap.bat  Makefile
```

## License

MIT — © Divyanshu Sinha. The vendored KTLS sources in `src/tls/` carry their own notice (`src/tls/NOTICE`).

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>
<p align="center"><sub>KCS is written in KingCobra, compiled by KCS, and has no idea what a linker is.</sub></p>
