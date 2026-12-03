<p align="center">
  <img src="docs/assets/hero.svg" alt="KCS — KingCobra Compiler Suite: a compiler that compiles itself" width="900">
</p>

<p align="center">
  <img src="docs/assets/stats.svg" alt="28 k lines of KingCobra · 0.13 s self-compile · 943 KB compiler · 9 targets · 4 KB hello world" width="900">
</p>

<p align="center">
  <a href="#what-is-kcs">What is KCS</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#self-hosting">Self-hosting</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#the-language">Language</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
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
binaries, Intel HEX). The whole toolchain is a single static executable of **943,640 bytes**.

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
| ⚡ **A real optimizer** | `-O1` lowers to a virtual-register IR, allocates registers by linear scan and vectorizes with SSE2/AVX2. On the [benchmarks below](#benchmarks) it lands within **1.17×** of `gcc -O3` (geometric mean) and is faster than plain `gcc -O3` on `matmul` and — with AVX2 — `saxpy`. |
| 🧰 **Batteries included** | A cargo-style CLI (`kcs new/build/run/test/watch`), `kcs.toml` projects, a package manager with lock file and registry, and a built-in **HTTPS client** (TLS 1.3, also written in KingCobra). |
| 💬 **Diagnostics you can read** | GCC-style errors with a caret, stable error codes (`kcs explain KC0201`), *did you mean…?* suggestions and JSON output for editors. |

<p align="center"><img src="docs/assets/terminal.svg" alt="Animated terminal: kcs new, kcs build --release, run, and a did-you-mean diagnostic" width="900"></p>

<p align="center"><sub>Real output from <code>kcs 2.5.0</code>.</sub></p>

## Quick start

**Linux (x86-64)**

```sh
bin/kcs prog.kc -o prog          # static executable, no libc
sh bootstrap.sh                  # rebuild KCS with itself and check the fixed point
sh tests/run.sh                  # regression suite (~250 checks)
sudo make install                # kcs, man page, shell completions, standard library
```

**Windows** — no WSL, no other tools. `bin\kcs.exe` is KCS compiled for Windows by KCS.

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
kcs doctor | targets | explain KC0201 | completions bash|zsh|fish | help [topic] | version
```

`kcs.lock` pins every git/registry dependency by commit **and** by a SHA-256 of its files, so a moved tag or a tampered copy is refused.
Errors carry stable codes and a one-line fix hint; `-fdiagnostics-format=json` emits one JSON object per diagnostic.
Everything is documented in **[docs/REFERENCE.md](docs/REFERENCE.md)** (the full command, language, built-in and target reference).
</details>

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
fixed point reached: kcc2 == kcc3 (943640 bytes, sha256 4f0abd56356cbb2a)
real    0m0.292s
```

Both generations — about 28,000 lines of KingCobra each — take **0.29 s** in total on a 2-vCPU cloud VM. The shipped seed itself can be rebuilt from scratch:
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
| **Built-ins** | `print`/`printf` (C-exact float formatting), `alloc`/`free` with leak and double-free detection, `qsort`, string and math functions — only what a program calls is emitted |

**New to KingCobra?** Start with the illustrated, runnable **[language tutorial → LANGUAGE.md](LANGUAGE.md)** (fourteen chapters, every program verified).
The complete reference is **[docs/REFERENCE.md](docs/REFERENCE.md)**.

## Targets

<p align="center"><img src="docs/assets/targets.svg" alt="Nine KCS targets: linux, windows, macos, flat, riscv32, riscv64, riscv64-elf, aarch64, aarch64-elf" width="900"></p>

The same hello-world compiled for each hosted target (sizes as written by `kcs 2.5.0`):

| `--target=` | output | size |
|---|---|---:|
| `linux` (default) | static ELF64, x86-64 | 4,096 B |
| `windows` | PE32+ `.exe` (imports `msvcrt.dll` / `kernel32.dll`) | 6,656 B |
| `macos` | Mach-O executable | 8,200 B |
| `riscv64` | static ELF64, RISC-V (double-float ABI) | 8,192 B |
| `aarch64` | static ELF64, ARM64 | 8,192 B |

For comparison, the same program through GCC 13.3 is 15,960 B dynamically linked and 785,208 B statically linked.

Bare-metal targets (`riscv32`, `riscv64-elf`, `aarch64-elf`, `flat`) set up the stack, copy `.data`, clear `.bss`, install a trap handler (`trap_handler` / `isr_*`)
and emit `.bin`, `.hex` or `.elf`. A small MCU helper library (`lib/`) ships register-level drivers written in KingCobra: GPIO/HAL, bit-banged **I²C** and **SPI**
(with 25-series NOR flash commands), **UART** (16550, PL011, soft UART), **CAN** (frames, bit timing, J1939, MCP2515) and a **USB 2.0 device stack** (CDC-ACM, HID).

> **Verification status.** Linux x86-64 is built, run and regression-tested natively. Everything else was verified in emulators written for this project or in
> `unicorn`: Windows executables in a miniature PE loader, Mach-O in a CPU emulator, RISC-V and AArch64 in `tests/rv/rvemu.py`. Nothing has been run on real
> Windows, macOS, QEMU or hardware yet — see [Status](#status-and-honest-limitations).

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
> `fn kernel() -> int` lets `-O1` see it. On the benchmark below this was the difference between **917 ms and 470 ms** (`collatz`) and **450 ms and 255 ms** (`sieve`).

## Benchmarks

Five small kernels, written three ways each — **KingCobra** (`bench/kc/`), **C** (`bench/c/`) and **hand-written NASM x86-64 assembly** (`bench/asm/`) — and
timed against eight toolchain configurations. Every binary prints a checksum, and `bench/run.py` refuses to report a time unless **all 40 binaries print the same answer**.

<p align="center"><img src="docs/assets/bench.svg" alt="Log-scale bar charts of wall-clock time for five kernels across KCS, GCC and hand-written assembly" width="900"></p>

### Wall-clock time, milliseconds (best of 15 interleaved runs — lower is better)

| kernel | kcs `-O0` | kcs `-O2` | kcs `-O1` | kcs `-O1 -mavx2 -mfma` | gcc `-O2` | gcc `-O3` | gcc `-O3 -march=native` | hand-written asm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fib(40)` | 744 | 673 | 260 | 261 | 140 | 138 | **133** | 208 |
| `collatz` < 3 M | 1359 | 904 | 470 | 468 | 492 | 486 | 501 | **250** |
| `sieve` of 50 M | 445 | 432 | 255 | 253 | 215 | **206** | **206** | 208 |
| `saxpy` 1024 × 500 k | 1089 | 1006 | 73 | 47 | 82 | 60 | **28** | 39 |
| `matmul` 256³ × 30 | 1747 | 1295 | 63 | 46 | 103 | 79 | 51 | **25** |

### Relative to `gcc -O3` (1.00× = parity, lower is faster)

| kernel | kcs `-O0` | kcs `-O2` | kcs `-O1` | kcs `-O1 -mavx2 -mfma` | gcc `-O2` | gcc `-O3` | gcc `-O3 -march=native` | hand-written asm |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `fib` | 5.38× | 4.86× | 1.88× | 1.89× | 1.01× | 1.00× | 0.96× | 1.50× |
| `collatz` | 2.79× | 1.86× | **0.97×** | **0.96×** | 1.01× | 1.00× | 1.03× | **0.51×** |
| `sieve` | 2.17× | 2.10× | 1.24× | 1.23× | 1.05× | 1.00× | 1.00× | 1.01× |
| `saxpy` | 18.31× | 16.91× | 1.23× | **0.79×** | 1.39× | 1.00× | **0.46×** | 0.65× |
| `matmul` | 22.14× | 16.41× | **0.80×** | **0.58×** | 1.31× | 1.00× | 0.64× | **0.32×** |
| **geometric mean** | 6.67× | 5.55× | **1.17×** | **1.00×** | 1.14× | 1.00× | 0.78× | 0.70× |

### How to read this

* **`-O1` is the optimizer; the default `-O2` is not.** In `kcs`, `-O0`/`-O2`/`-O3`/`-Os` all select the stock one-pass generator (values live in memory slots, no register
  allocation). It is 5–22× slower than GCC on tight loops. Use `-O1` (or `kcs build --release`) when speed matters.
* **With `-O1`, KCS is competitive with GCC on this suite**: 1.17× `gcc -O3` by geometric mean, and 1.00× once `-mavx2 -mfma` is allowed. That comparison is generous to KCS,
  because plain `gcc -O3` targets baseline x86-64 (SSE2). Against `gcc -O3 -march=native` — AVX2/FMA on both sides — `kcs -O1 -mavx2 -mfma` is **1.28× slower** overall.
* **Where KCS wins:** `matmul` (63 ms vs 79 ms; 46 ms with AVX2+FMA vs 51 ms for `gcc -march=native`). The tensor pass jams four `k` iterations so each element of `C` is loaded and stored a
  quarter as often, and the vectorizer turns the result into AVX2. `collatz` is a statistical tie at 0.96–0.97×.
* **Where GCC wins:**
  * `fib` (1.88×): GCC unrolls the recursion many levels deep (the generated function is 363 lines of assembly with a single real `call fib` left); `kcs -O1` inlines two levels.
  * `saxpy` vs `-march=native` (0.46×): GCC fuses *two consecutive repetitions* of the loop into one pass over `y`, halving memory traffic — a loop-level transformation KCS does not do.
  * `sieve` (1.24×): memory-bound byte stores; GCC's loop structure is simply tighter.
* **Hand-written assembly is not automatically fastest.** It wins `matmul` (a 2×16 register tile kept in eight `ymm` accumulators across the whole `k` loop: 3.2× faster than `gcc -O3`) and `collatz`
  (`bsf` strips every run of halvings at once instead of branching per step — same step count, fewer branches). It ties `sieve` (memory-bound), loses `fib` to GCC's recursion unrolling, and
  loses `saxpy` to GCC's fused repetitions. The assembly was written to be straightforward and correct, not to be a theoretical lower bound.

### Methodology and caveats

| | |
|---|---|
| **Machine** | Intel Xeon @ 2.30 GHz (AVX2, FMA, AVX-512 capable), 2 vCPU cloud VM, Linux 6.18 |
| **Toolchains** | `kcs 2.5.0` · GCC 13.3.0 (Ubuntu 24.04) · NASM 2.16.01 + `ld` |
| **Timing** | wall clock around `fork`+`exec`+run (process start included — a static libc-free binary starts in ~0.14 ms, a dynamic GCC one in ~0.78 ms, negligible against 25–1700 ms kernels), best of 15 runs, configurations interleaved round-robin so machine drift hits all of them equally |
| **Fairness** | C code uses `volatile` inputs so GCC cannot constant-fold the kernels; arrays are global and distinct (no aliasing questions); exact-integer data so FMA/reassociation cannot change a checksum |
| **Algorithms** | KCS and C run *the same* algorithm. The assembly differs where noted (register tiling in `matmul`, `bsf` run-stripping in `collatz`, FMA in `saxpy`) — that is the point of hand-tuning |
| **Limits** | Five micro-kernels on one shared VM are not SPEC. Absolute numbers will move on your hardware; the *ratios* are the interesting part. No PGO, no LTO |

Reproduce everything (an x86-64 CPU with AVX2 + FMA; `gcc` and, on Linux, `nasm` + `ld`):

```sh
python3 bench/run.py --runs 15              # builds all 40 binaries, checks the checksums, writes bench/results.{json,md}
python3 docs/assets/generate.py             # redraws docs/assets/bench.svg from results.json
```

On **Windows**: `python bench\run.py --kcs bin\kcs.exe` (add `--gcc C:\path\to\gcc.exe` if MinGW-w64 isn't on `PATH`). Columns whose tool is missing are skipped; the
hand-written assembly column is Linux-only because it makes Linux system calls. Windows results go to `bench/results-windows.{json,md}` and never overwrite the Linux numbers above.

## Status and honest limitations

* **Verified natively:** Linux x86-64, including the self-hosting fixed point and the regression suite (`sh tests/run.sh`; `xxd` is needed for one check and `pip install unicorn lief` enables the emulator-based ones).
* **Verified in emulators only:** Windows `.exe`/`.dll` (miniature PE loader), macOS Mach-O (CPU emulator; dynamic executables and dylibs are validated structurally, never loaded by `dyld`, no code signature),
  flat x86-64 images (`unicorn`), RISC-V and AArch64 (`tests/rv/rvemu.py`). **Try the AArch64 back end on real hardware or QEMU before you rely on it.**
* **Optimizer:** `-O1` is x86-64 only; RISC-V and AArch64 use the one-pass generator. `-O2`/`-O3`/`-Os` are aliases for the stock generator.
* **Not provided:** `-S` (assembly output), linking of `.o`/`.a` inputs, DWARF line information, 128-bit integers and `long double`, ARM Cortex-M (Thumb-2), AVR and Xtensa targets, proxies and IPv6 in the built-in HTTPS client.
* **Language subset:** `kcs` compiles the native core of KingCobra; the interpreter-hosted compiler still has the `std.*` modules, dynamic arrays and maps, and closures that share variables by reference.

## Repository layout

```text
bin/kcs  bin/kcs.exe        seed compiler for Linux x86-64 / Windows (built by this very source)
src/                        the compiler: lexer, parser, checker, -O1, encoders, container writers, CLI, packages, TLS
lib/                        MCU helper libraries: rv, mcu, hal, i2c, spi, uart, can, usb
examples/                   hello_linux · hello_win · blink_rv32 · tutorial/ (the 15 programs of LANGUAGE.md + check.sh)
tests/                      test programs, golden outputs and emulators; run.sh drives ~250 checks, tests/rv/ holds the RISC-V/AArch64 emulator
bench/                      KCS vs GCC vs hand-written assembly: kc/ c/ asm/ run.py results.json
contrib/                    stage0 seed rebuild, shell completions, generators
LANGUAGE.md                 illustrated language tutorial
docs/                       REFERENCE.md (full reference) and assets/ (the SVGs in the README and tutorial, and their generators)
man/kcs.1                   manual page
bootstrap.sh  bootstrap.bat  Makefile
```

## License

MIT — © Divyanshu Sinha. The vendored KTLS sources in `src/tls/` carry their own notice (`src/tls/NOTICE`).

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>
<p align="center"><sub>KCS is written in KingCobra, compiled by KCS, and has no idea what a linker is.</sub></p>
