> **Full reference.** This file is the detailed command, language, built-in-function, target and optimizer reference that used to be the project README.
> The landing page is now [../README.md](../README.md). Test counts below are historical; `sh tests/run.sh` prints the current list.

# KCC — the self-hosted KingCobra compiler (`bin/kcs`)

> **This reference describes kcs 2.6 and is kept for its detail. Current version: 2.10.2.** What was added since has its own pages: [async, networking, TLS](../ASYNC.md) · [match, `const fn`](../PATTERNS.md) · [`-g`, `--check`, `fmt`, `lint`, `lsp`, `doc`](../TOOLS.md) · [x86-64 hardware control](../HARDWARE.md) · [KTLS](../KTLS.md) · [Result and `?`](../ERROR.md#result) · [interfaces](../STRUCT.md#interfaces) · [newer grammar](../GRAMMAR.md) · [CLI](../CLI.md). New commands: `kcs cpu`, `kcs fmt`, `kcs lint`, `kcs lsp`, `kcs doc`; new options: `--check` family, DWARF `-g`, `KCS_CA_FILE`. The `~190 checks` and `96 checks` counts below are historical; the suite now has about 350.

`kcs` is a **freestanding** KingCobra compiler **written in KingCobra** that **compiles itself**. It makes no use of libc,
a C compiler, an assembler, a linker or the `kingcobra` interpreter: it talks to Linux through raw system calls
(`syscall` intrinsic), encodes x86-64 itself and writes every output format itself. (`kcc/src` is the full-language
compiler that runs on the interpreter; `kcs` compiles the *native core* below, which is exactly the subset `kcs` is written in.)

**Windows (no WSL, no other tools):** `bin\kcs.exe` is KCC compiled for Windows by KCC itself.
```
bin\kcs.exe examples\hello_win.kc -o hello.exe     :: then run hello.exe
bootstrap.bat                                       :: rebuild kcs.exe with itself and check the fixed point
```
The runtime uses `msvcrt.dll` there instead of Linux system calls (the `#ifdef __WINDOWS__` parts of `src/rt.kc`). This `.exe` has been tested on real Windows, and also in a
miniature PE loader on Linux (it compiled programs byte-identically to the Linux build and rebuilt itself identically).

**Linux:**
```
sh bootstrap.sh     # rebuild KCC with itself (bin/kcs is the seed) and check the fixed point
sh tests/run.sh     # ~190 checks
bin/kcs prog.kc -o prog
```

This package is standalone: it does not need the rest of the KingCobra repository. `bin/kcs` is a Linux x86-64 seed binary built by this very source;
`contrib/stage0/rebuild-seed.sh` rebuilds that seed from nothing but the KingCobra repository's interpreter-hosted compiler (with
`contrib/stage0-syscall.patch` applied): it compiles a snapshot of an older KCC (`contrib/stage0/src`), which compiles the current sources until a fixed
point — and the result is byte-identical to the shipped `bin/kcs`.

## Bootstrap (proof that it compiles itself)

| generation | compiler | input | output |
|---|---|---|---|
| seed | `bin/kcs` (or one rebuilt by `contrib/stage0/rebuild-seed.sh`) | `src/main.kc` | `build/kcc2` |
| 2 | `build/kcc2` | `src/main.kc` | `build/kcc3` |

`kcc2` and `kcc3` must be **byte-identical** (a fixed point); `bootstrap.sh` checks it and only then installs `bin/kcs`.

**Flat and macOS verification (added in 2.4):** `tests/flat_emu.py` runs flat x86-64 images in the unicorn CPU emulator (serial port, exit port) at -O0/-O1/-O2 and two base addresses; `tests/macho_emu.py` runs static Mach-O executables (write/mmap/munmap/exit) and `bi_main`, `bi_clib`, `bi_math` match the Linux output byte for byte. Needs `pip install unicorn lief`.

## The command line (kcs 2.4, packages 2.5): commands, project file, smart diagnostics

Besides the GCC-style form below, `kcs` has workflow commands. `kcs help` lists them, `kcs help <topic>` explains one.

```
kcs init                      create kcs.toml, src/main.kc, tests/smoke.kc, .gitignore here   (kcs new hello: in a new directory)
kcs build [--release]         build the project (kcs.toml) into build/<profile>/<name>, or build the given files
kcs run [file.kc] -- args     build and run; the exit status is the program's
kcs check                     parse + type-check with -Wall, writes nothing (fast enough for every save)
kcs test                      compile and run every tests/*.kc that has `fn main`; passes when main returns 0; output only for failures
kcs watch [build|run|check|test]   repeat the command whenever a source file it used changes (kills a running program first)
kcs install [dir] | uninstall name[@ver] | use name@ver | list | paths   install packages (import finds them everywhere)
kcs clean | doctor | targets | explain KC0201 | completions bash|zsh|fish | help [topic] | version
```
* **Project file** `kcs.toml` (found in the current directory or any parent): `[package]` name, version, entry or sources, kind (exe/shared/object/flat), target;
  `[build]` include, define, libs, warnings, werror, opt, flags, out-dir; `[profile.debug]` / `[profile.release]` opt, symbols, define, flags; `[test]` dir. `kcs help project` has the full list.
  The default profile is `debug` (`-O0 -g`); `--release` is `-O1`, no symbols. Unknown keys are reported with a suggestion.
* **Build cache.** `kcs run` and project builds are keyed on the compiler build, the options, every source and imported file; an unchanged program is not compiled again
  (`Fresh ... (cached)`). Stored in `build/.kcs-cache` (project) or `~/.cache/kcs`; `--no-cache` turns it off, `--cache` turns it on for the classic form, `KCS_CACHE_DIR` moves it.
* **Error codes.** Every error carries a stable code (`[KC0201]`); `kcs explain KC0201` prints what it means, an example and the fix; `kcs explain` lists them all.
  Each error also gets a one-line `= help:` fix hint, and misspelled variables, functions, struct fields, options, commands and project keys get `did you mean 'count'?`
  (transposed letters count as one edit). `-fno-diagnostics-hints` hides the help lines.
* **Machine-readable output.** `-fdiagnostics-format=json` writes one JSON object per diagnostic to stderr (kind, code, file, line, column, message, suggestion, hint) for editors and CI.
* **Progress and timing.** `Compiling / Finished (size, time) / Running` lines for the commands (`-q` hides them); `-ftime-report` shows the time per phase.
* **Defaults and environment.** `KCS_FLAGS` holds default options placed before the command line (like `CFLAGS`); `NO_COLOR`, `TMPDIR`, `XDG_CACHE_HOME` are honoured; `--color=auto|always|never`.
* **Completions** for bash, zsh and fish are generated from the compiler's own option table (`make completions`, `make install` installs them).
* **Packages (2.5).** One fixed store, every version side by side: `~/.kcs/packages/<name>/<version>/...` (Windows `%LOCALAPPDATA%\kcs\packages`; `KCS_HOME` moves it) with `<name>/.current` naming the default version.
  `kcs install [dir]` copies a package (a directory with `kcs.toml`, `[package] name` and `version`; `build/`, `.git/`, `tests/`, `vendor/` are left out) into the store, `kcs use name@1.2.0` switches the default,
  `kcs uninstall name[@version]`, `kcs list`, `kcs paths`. `import "x.kc"` is searched in this order: next to the importing file, `-I` / `[build] include`, `KCS_PATH`, the installed packages, the standard library
  (`lib/` next to the compiler, `<prefix>/share/kcs/lib` after `make install`, or `KCS_LIB`). `import "i2c/i2c.kc"` is a file of the package `i2c`, and `import "i2c.kc"` is the package's file named like the package;
  use `import "i2c.kc" as bus;` to keep names apart. So `import "i2c.kc"` works anywhere, without `-I lib`.
* **Dependencies of a project (2.5).** `[dependencies]` (and `[dev-dependencies]`, used by `kcs test`) in `kcs.toml`: `hal = "github.com/you/kc-hal@1.2.0"` (git: the tag `v1.2.0` or `1.2.0`, a branch, or a 40-digit commit;
  any git URL or local repository works too), `i2c = "1.0.0"` (a registry package), `dev = { path = "../dev" }` (a local directory) or the table form `[dependencies.hal]` with `git` / `path` / `package` / `version`.
  `kcs.lock` pins every git/registry package by commit and by a SHA-256 of its files (a sorted listing of path, size and bytes; `build`, `.git`, `tests`, `vendor` left out; `kcs hash <dir>` prints it), so a tag that moves or a
  tampered copy is refused. Sources, first match: `[patch]` (a local directory replacing a dependency, for this project only), `vendor/`, the cache `~/.kcs/src`, the network (`git clone`). Two requirements for one repository:
  the highest version wins. Builds follow `kcs.lock`; `kcs fetch`, `add`, `remove`, `update` and `patch` re-resolve it. `KCS_OFFLINE=1` never touches the network, `KCS_LOCKED=1` / `kcs fetch --locked` fail if the lock would change.
  Commands: `kcs add <repo@ver | name[@ver]> [--dev] [--name n]` / `--path dir`, `remove`, `update [name]` (newest tag), `fetch`, `vendor` (copies everything into `vendor/` so the build works offline), `verify` (re-hashes cache and
  `vendor/` against the lock), `tree`, `patch <name|repo> <dir>` / `--remove`, `install <repo@ver | name>` (into the global store).
* **Built-in HTTPS client (2.5).** `kcs get <url> [-o file]` and every registry download use a client written in KingCobra: HTTP/1.1 (redirects, chunked or length-delimited bodies, size limit 256 MiB, `Accept-Encoding: identity`)
  over TLS 1.3 from KTLS (`src/tls/`, vendored; X25519, ChaCha20-Poly1305 / AES-GCM, certificate chains with Ed25519, RSA and ECDSA keys, name check without CN fallback). Names are resolved by `kcs` itself (IPv4 literals, `localhost`,
  `/etc/hosts`, then DNS over UDP to the nameservers of `/etc/resolv.conf`; on Windows `gethostbyname`). Trusted roots: Linux `/etc/ssl/certs/ca-certificates.crt` and the other usual bundles, Windows the `ROOT` certificate store;
  `KCS_CA_FILE` (or `SSL_CERT_FILE`) names a PEM file that replaces them (a private CA). A certificate that is expired, for another name or not trusted is refused with the reason; a redirect from https to http is refused; a body without
  a length must end with TLS `close_notify`. Every network wait times out after 30 s. Tested end to end by installing a package from GitHub (`kcs install https://github.com/DivyanshuSinha136/TarboCharger@1.0.0`). Not supported: proxies and IPv6 (set `KCS_USE_CURL=1` to use the `curl` program instead), HTTP authentication, compression.
* **Registry (2.5).** A registry is a directory (or a web server, or a git repository served over https) with `index/<name>` files and `names.txt`; point at it with `KCS_REGISTRY` or `[registry] url`. An index line is
  `<version> <git repository> <commit> <package hash>`, `yanked <version>` hides a version from new projects (projects that locked it keep working). `kcs publish [--push] [--registry dir]` checks the package (name, version,
  license, no path dependencies, no `[patch]`, a clean git tree), tags `v<version>`, hashes a fresh checkout of the tag and appends the index line (versions are immutable); a remote registry gets the line printed instead.
  `kcs search [term]`, `kcs yank name@version [--undo]`. The registry's hash is enforced when a package is fetched. Registry files are downloaded by the built-in HTTPS client (below); git packages by the `git` program, started through CreateProcess / fork+execve, never a shell.
* Linux has all of it. In `kcs.exe` all commands work (processes through CreateProcess, directories through FindFirstFile; `watch` stops a build with TerminateProcess).
  The 2.4 commands were exercised on Linux; the Windows build compiles and rebuilds itself identically in the PE loader, and `init`, `new`, `build`, `run`, `test`, `clean` and `watch` were exercised there too (tests/harness_exe_win.c emulates the msvcrt/kernel32 calls), and the Windows build has since been tested on real Windows. On Windows `watch` stops the build with TerminateProcess (no process group) and `kcs run` programs are started with CreateProcess.

## Usage (a GCC-style command line)

```
kcs [options] file...              kcs --help | --version | -dumpmachine
kcs prog.kc -o prog                static Linux x86-64 executable: no libc, no loader (needs fn main)
kcs lib.kc -c                      ELF relocatable object lib.o (link with gcc/ld)
kcs lib.kc -shared -o lib.so       shared library (.so / .dll / .dylib by target)
kcs prog.kc --target=windows -o prog.exe        --target=macos  --target=flat  (triples such as x86_64-w64-mingw32 work too)
kcs a.kc b.kc -o app               several files are one program
kcs prog.kc -O0 | -O2 | -g         optimization off / on (default) / symbol table for nm, objdump -d, gdb
kcs prog.kc -O1 [-mfma|-march=native] [-fno-tree-vectorize] [-fo1-report]   the register-allocating optimizer (see below)
kcs prog.kc -Wall -Wextra -Wshadow -Werror -w     warnings (unused variable/function/parameter, shadowing)
kcs prog.kc -I inc -DNAME=1 -UNAME import search path and macros
kcs prog.kc -E | -fsyntax-only     preprocess only | check only
kcs prog.kc -M | -MD -MP           Makefile dependencies (`-MF <file>` names the .d file, `-MT <name>` its target)
kcs prog.kc -fno-gc-functions      keep functions `main` cannot reach (executables drop them by default; `-fgc-report` says what was dropped)
kcs prog.kc --target=windows --gui Windows: a GUI-subsystem executable, no console window
kcs prog.kc @options.txt           options from a file
```
Output kind: `-c` (object), `-shared`, `--target=`; the extension of `-o` decides when nothing else does (`.exe .dll .so .o .dylib .bin`).
Older spellings keep working (`--win --dll --macho --dylib --so --obj --flat --exe`, `-Dx` etc.). `-l<name>` adds a dependency to a shared library.
Bare metal: `--target=flat --base 0x10000 --stack 0x90000 --entry kmain`.
Diagnostics look like GCC's, with the source line and a caret, colored on a terminal (`-fdiagnostics-color=`, `NO_COLOR`), and a misspelled option gets
`did you mean '--shared'?`. Exit status is 0 or 1; under `-Werror` nothing is written. `make install` installs `kcs`, `man/kcs.1` and bash completion.
Not provided: `-S` (assembly output), linking of `.o`/`.a` inputs, DWARF line information, `-O` levels beyond stock / `-O1`.
`extern fn name(...) -> T [from "lib"];` imports work for objects, shared libraries, Windows and macOS outputs. On macOS `syscall(nr, ...)` adds the BSD
class bit itself (write = 4, exit = 1).

## The language kcs compiles

**Types** `int i8 i16 i32 u8 u16 u32 u64 usize bool string float f64 double f32 *T T[N] fn(A, B) -> R`, `struct`, `packed struct`, `union`,
`enum` (`Enum.Member`), `type`/`typedef` aliases. **Declarations** `const`, globals with constant initializers (ints, floats, strings, `&global`,
array literals `[1,2]`, `[0; 64]`, string-initialised `u8[N]`), `fn`/`static fn`/`extern fn`, `import "f.kc";`, `import "f.kc" as ns;`
(`ns.fn()`, `ns.Type`, `ns.CONST`, `ns.Enum.Member`), `impl Type { fn method(self, ...) }`, generic functions `fn max<T>(a: T, b: T) -> T`
(type arguments are inferred and each instance is compiled separately). **Statements** `if while do for for(i in a..b) for(x in array) for(i, x in array) for(ch in "text") switch match break continue [label] return defer try/catch throw goto label: unsafe { } static n = 0;` (comma lists in `for` headers: `for (var i = 0, j = 9; i < j; i++, j--)`; labeled loops: `outer: for ... { continue outer; }`).
**Expressions** every operator with KingCobra precedence (`>>>`; comparisons bind looser than `& | ^`), `?:`, `as`, `sizeof alignof offsetof`, compound
assignment, `++ --`, struct literals `P { x: 1, y: 2 }`, struct values (copy, pass, return), `x.method()` / `Type.func()`, function pointers and
capture-free lambdas `fn(x: int) -> int { ... }`, default arguments `fn f(a: int, b: int = 2)` (the caller supplies the value), `a ?? b` (b when a is null/zero), f-strings `f"x = {x}, {a + 1}"`, `match (x) { 1 => a, 2 | 3 => { ... }, _ => b }` (statement or value), pointer arithmetic, locals zero-initialised,
any number of arguments (System V and Microsoft x64 ABIs, with the float/integer register split and stack arguments, aligned stacks).
**Floating point** is IEEE double in registers (SSE2); `f32` is a storage and ABI type. Literals are converted exactly (round-to-nearest-even, subnormals, infinity);
`float` follows the C ABI so `extern fn sqrt(x: float) -> float` calls libm. Intrinsics: `fsqrt fabs`. NaN compares false (except `!=`).
**Preprocessor** `#define NAME text`, function-like macros `#define SQ(x) ((x) * (x))` with `#x` stringify, `a ## b` paste, variadic `(f, ...)` + `__VA_ARGS__`, `\` line continuation, `__LINE__` `__FILE__`, `#undef`, `#ifdef #ifndef #if (defined(), !, &&, ||, numbers, macros) #else #endif`, `#include "f"`, `#error`.
**Intrinsics** `syscall(nr, a1..a6)`, `inb/inw/inl outb/outw/outl cli sti hlt pause rdtsc int3 ud2 mfence`, `atomic_xchg/add/cas`, `fnaddr(f)` + `callp(addr, args…)`.

Conventions that differ from the interpreter-hosted `kcc`: `self` in a struct's method is a *pointer* (mutations are visible); a struct passed or returned by value
travels through hidden pointers (kcs-internal convention, not the C struct ABI — pass pointers to C); `throw` carries an `int`/pointer and does not run
pending `defer`s while unwinding; `*u8[4]` is a *pointer to an array* (as in `kcc`), use `int[N]` plus casts for tables of addresses.

**Closures** `fn(x: int) -> int { return x + n; }` capture the variables of the enclosing function **by value** (copied when the closure is created, like C++ `[=]`; changes the closure makes to its own copies are kept between its calls, the outer variable is not touched). A closure is an ordinary function pointer (a 32-byte stub built at run time that loads the environment into `r10`, so it fits any `fn(...) -> ...` parameter); the environment and the stub are never freed. Only integers, bools, floats, pointers and functions can be captured. They need `builtins.kc`.
**`...rest` parameters** `fn sum(first: int, ...rest: int)`: `rest` is a `*int` with a hidden count; `len(rest)`, `for (x in rest)`, `print(rest)` and `rest[a..b]` know it. The caller needs no array: `sum(1, 2, 3)`.
**Slices** `s[lo..hi]`, `s[..hi]`, `s[lo..]` on strings, arrays and pointers return a **copy** on the heap (a string for text, a `*T` for arrays; a pointer needs `hi`).
**Destructuring** `let [a, b, ...rest] = array;` `let [x, y] = [1, 2.5];` `let {x, y: renamed} = struct;` (scalar elements and fields).
**Generic structs** `struct Pair<T> { a: T, b: T }`, `impl Pair<T> { fn sum(self) -> T { ... } }`, `Pair<int>`, `Pair<float> { a: 1.5, b: 2.0 }`, `Pair<int>.make(1, 2)`, `fn first<T>(p: *Pair<T>) -> T`. Each distinct `Pair<X>` is a separate struct (`print` shows `Pair<int> { ... }`); the methods of an instance are compiled only when called. (A generic struct imported with `import ... as ns` is not supported.)

**Not in kcs** (the interpreter-hosted `kcc` still has them): the `std.*` modules, object literals / maps / dynamic arrays as language values, closures that share variables by reference with the enclosing function, `x in "text"` membership tests, 128-bit/`long double`.
`goto` is function-wide but does not run pending `defer`s or leave `try` blocks forward (that is reported as an error; backward jumps unwind correctly).
There is no register allocator and no inlining (except under `-O1`, x86-64 only).

## RISC-V and AArch64: microcontrollers and microcomputers (kcs 2.2.0+)

kcs generates **RISC-V** and **AArch64** code besides x86-64, still with no C compiler, assembler or linker.

| target | for | output |
|---|---|---|
| `--target=riscv32` (`-march=rv32im[a][f]`) | microcontrollers: ESP32-C3/C6, GD32V, CH32V, FE310, RP2350 (Hazard3), QEMU `virt` | `.bin`, `.hex` (Intel HEX), `.elf` |
| `--target=riscv64-elf` (`-march=rv64im[a][fd]`) | 64-bit RISC-V cores without an OS | `.bin`, `.hex`, `.elf` |
| `--target=riscv64` | microcomputers running Linux (VisionFive, Milk-V, ...) | static ELF64 executable |
| `--target=aarch64-elf` | ARMv8-A bare metal at EL1 (Raspberry Pi 3/4/5, QEMU `virt`) | `.bin` (kernel8.img), `.hex`, `.elf` |
| `--target=aarch64` | microcomputers running Linux (Raspberry Pi OS, ...) | static ELF64 executable |

```
kcs blink.kc --target=riscv32 -I lib -o blink.elf                  # QEMU: qemu-system-riscv32 -M virt -bios none -kernel blink.elf -nographic
kcs app.kc  --target=riscv32 --base 0x08000000 --ram 0x20000000 --ram-size 0x8000 -o app.hex    # flash at 0x08000000, RAM at 0x20000000
kcs tool.kc --target=riscv64 -o tool                                # Linux: print, alloc, closures, printf ... all work
kcs kernel.kc --target=aarch64-elf --base 0x80000 -o kernel8.img    # Raspberry Pi: copy to the SD card
```
* **Language**: everything except the items below works on every target, including `print`/`printf`/f-strings, `alloc`, closures, `try`/`catch`/`throw`,
  generics, floating point and the maths library. The built-in runtime (`builtins.kc`) runs on Linux (raw system calls) and on **64-bit bare metal**
  (UART + a static heap: `-DKCS_UART=addr` `-DKCS_HEAP=bytes` `-DKCS_EXIT=addr`; 16550 UART on RISC-V, PL011 on AArch64).
* **Bare metal**: the boot code sets `sp` (`--stack`, default `--ram + --ram-size` or base + 2 MiB), copies `.data` from ROM and clears `.bss` when `--ram` is given,
  installs `trap_handler` in `mtvec` (RISC-V) / a vector table in `VBAR_EL1` (AArch64), calls `main` (`--entry` to change) and sleeps in a `wfi` loop. Default `--base`:
  `0x80000000` (RISC-V virt), `0x40000000` (AArch64 virt; use `0x80000` for a Raspberry Pi kernel8.img). AArch64 expects EL1, parks cores 1..n and enables the FPU.
* **Interrupts**: a function named `isr_*` or `trap_handler` saves every caller-saved register and returns with `mret` / `eret` (AArch64: floating-point registers are not saved).
* **Word size**: on riscv32 `int`, `usize` and pointers are 32 bits (`i64`/`u64` do not exist) and `float` is single precision (`-march=...f`); riscv64 and AArch64 are 64-bit with
  double precision (`-march=...d` on bare-metal RISC-V; always on for Linux targets and AArch64). Memory-mapped I/O is plain pointer access
  (`*(0x10000000 as *u8) = 'A';`); every access really happens because kcs keeps values in memory, not in registers.
* **Intrinsics**: RISC-V `csr_read/write/set/clear(n[, v])` `wfi nop ecall ebreak fence fence_i irq_enable irq_disable rdtsc`; AArch64 `sysreg_read(id)` `sysreg_write(id, v)`
  (id = o0:op1:CRn:CRm:op2 as 16 bits, e.g. `0xC600` = VBAR_EL1) `wfi wfe nop isb fence irq_enable irq_disable rdtsc`; both: `icache_sync(p)`, `atomic_xchg/add/cas`
  (RISC-V needs `a` in `-march`), `fnaddr`/`callp`, `fsqrt`/`fabs`. `lib/mcu.kc` has MMIO and UART helpers. Macros: `__RISCV__` `__RISCV_XLEN__` `__AARCH64__` `__BAREMETAL__` `__LINUX__`.
* **Helper libraries** (`-I lib`, then `import "rv.kc";` or `import "mcu.kc";`):
  `lib/rv.kc` - CSR numbers and bits, `hart_id`, `cycle_count`, `trap_vector_set`, `trap_cause/pc/value`, `trap_is_interrupt`, `trap_code`, `irq_unmask/mask`,
  `irq_save/irq_restore` (critical sections), CLINT timer (`ticks`, `ticks_since`, `timer_after`, `timer_stop`, `timer_irq_start`, `delay_ticks/us/ms`; set `clint_base`, `mtime_hz`),
  PLIC (`plic_enable/claim/complete`; set `plic_base`) and spin locks with `-march=...a`.
  `lib/mcu.kc` - MMIO and GPIO bit helpers, UART printing (`print_int/uint/int_pad/hex/hex_pad/bin/hexdump`), memory and string functions (`mem_copy/move/set/cmp`, `str_len/cmp/copy/eq/to_int`),
  bit tools, `crc32`, `crc16_ccitt`, a byte ring buffer for UART interrupts, and Q16.16 fixed point (`fx_mul/div`, `print_fx`) for chips without an FPU.
* **Peripheral drivers** (all pure KingCobra; `-I lib`; RISC-V and AArch64):
  `lib/hal.kc` - pin / delay layer (`hal_pin_*`, hooks to replace the MMIO GPIO default).
  `lib/i2c.kc` - bit-banged I2C master (start/stop/restart, clock stretching, arbitration check, 7- and 10-bit addresses, register and 16-bit-address helpers, `i2c_scan`,
  bus recovery, SMBus PEC) and an OpenCores I2C controller driver (`oci2c_*`).
  `lib/spi.kc` - bit-banged SPI master (modes 0-3, MSB/LSB first, 1-32 bit words), a hook for hardware SPI controllers, and 25-series NOR flash commands (id, read, page program,
  sector/chip erase, wait).
  `lib/uart.kc` - 16550 driver (baud divisor, formats, FIFOs, errors, polled + interrupt receive into a ring, `readline`), PL011 driver (Raspberry Pi) and a bit-banged soft UART (parity, 1-2 stop bits).
  `lib/can.kc` - classic CAN frames (11/29 bit, RTR), bit-timing calculator, CRC-15, stuffed frame length and bus load, acceptance filters, J1939 helpers and an MCP2515 (SPI) driver
  (bit rate, modes, filters/masks, send with three buffers, receive, error counters).
  `lib/usb.kc` - a USB 2.0 full-speed device stack: endpoint-0 control state machine with all standard requests, descriptor builders, CDC-ACM serial port and HID boot keyboard.
  It needs a small controller driver (five hooks) for your chip: kcs cannot ship drivers for every USB core, so only the chip-independent stack is included. The same holds for the
  vendor-specific hardware blocks of UART / SPI / I2C / CAN in a given microcontroller: use the hooks (`spi_hw_hook`, `hal_*_hook`) or the register-level drivers above for standard cores.
  `tests/rv/periph.py` simulates the devices these drivers are tested against (I2C EEPROM, OpenCores I2C, SPI NOR flash, MCP2515, 16550, a UART peer): `tests/run.sh` runs 18 driver checks.
* `-O1` is x86-64 only: on RISC-V / AArch64 targets the one-pass generator is used. RISC-V code uses 32-bit instructions only (no compressed output). Division by zero does not trap.
* **Not done yet**: ARM Cortex-M (Thumb-2: STM32, RP2040), AVR, Xtensa (ESP32 classic/S3); software floating point (riscv32 without `f`); `extern fn` imports and `.o`/`.so` output
  on these targets; the built-in runtime on riscv32 (use `lib/mcu.kc`); Intel HEX / ELF carry no symbol table. Stack slots are 8 bytes even on riscv32 (more RAM than C).
* **Verification**: nothing was run on real hardware or in QEMU. `tests/rv/rvemu.py` is a small RISC-V (RV32/RV64 IMAFD) and AArch64 emulator written for this (UART, timer
  interrupt, Linux system calls, ROM/RAM images); `tests/run.sh` runs ~60 checks on it. The AArch64 back end in particular should be tried on real hardware or QEMU before you rely on it
  (cache maintenance for closures, FP enable and exception levels are not modelled by the emulator).
* Adding an ISA: write `src/<isa>.kc` with the `<xx>p_*` primitives of rv.kc / a64.kc, add it to `src/native.kc` (`contrib/gen-native.py`), a boot stub and an ELF machine number.

## Built-in functions (`src/builtins.kc`)

The functions every KingCobra program expects exist here too. `builtins.kc` is compiled into `kcs` (no support files) and added to a program when it
calls one of them; `import "builtins.kc";` adds it explicitly; `-ffreestanding`, `-nostdlib`, `-fno-builtin` and `--target=flat` never add it.
Only the functions a program really uses are emitted (a `println("hi")` program is 4 KB). Linux uses raw system calls, Windows `msvcrt.dll`/`kernel32.dll`
(the macOS variant was run only in the CPU emulator described under Verification, not on a real Mac).

| built-in | notes |
|---|---|
| `print(a, b, ...)` `println(...)` | values separated by a space, then a newline, one `write` per call. The **static type** of each argument picks the format: integers (`u64` unsigned), `bool`, floats (`%g`, six digits, like the interpreter), `*u8`/`string` raw (`null` prints `null`), other pointers `0x...`, `u8[N]` as text, other arrays `[1, 2, 3]`, structs `P { x: 1, y: 2.5 }` (nested; struct and array arguments must be variables) |
| `str(x)` | any printable value as a new string; a string stays itself |
| `f"x = {x}, {a + 1}"` | the same formatting; any expression in `{...}`, `{{` `}}` for braces, nesting allowed; the result is a heap string |
| `len(x)` | a fixed array (compile-time) or a string |
| `typeof(x)` | `int float bool string array pointer fn` or the struct's name |
| `int(x)` `float(x)` | from numbers (truncating) or strings (`int("42")`, `float("2.5")`) |
| `assert(c[, msg])` `assert_eq(a, b[, msg])` | failure prints `file:line: assertion failed ...` to stderr, exit status 65 |
| `abs min max clamp` | generic; `idiv` floor division; `sqrt`; `ord chr` (UTF-8); `error(msg)` (`throw error("x")`) |
| `input([prompt])` `clock()` `exit(code)` | a line from standard input (null at the end), seconds, exit |
| `alloc free realloc memcpy memmove memset memcmp align_up align_down is_aligned` | a size-class heap with a free list; `alloc` memory is zeroed |
| `printf(fmt, ...)` `sprintf` / `format` `eprintf` | the interpreter's full format language: `%d %i %u %x %X %o %b %B %c %s %f %F %e %E %g %G %a %A %p %%`, flags `- + space # 0`, width, `.precision`, `*`. Arguments are pushed by static type; floats are formatted from the exact binary value (round half even), identical to C's `printf` on 1,700 test conversions. Too few arguments: runtime error, exit 70 |
| `puts putchar getchar fflush printn putnumb itoa` | `putchar` writes bytes 128-255 raw, larger codes as UTF-8; `itoa(n[, base])` returns a new string |
| `strlen strcmp strncmp strcasecmp strchr strrchr strstr strcat strdup` | NUL-terminated `*u8`; compare results are -1/0/1; `strchr`/`strrchr`/`strstr` return an **index** (-1 = not found) and accept a character code or a one-character string; `strcat`/`strdup` return new strings |
| `atoi atol atof strtol strtod` | `strtol(s, base)` any base 0/2..36 with C's saturation; `strtod`/`atof` are correctly rounded (exact big-integer fallback), `inf`/`nan` accepted |
| `isalpha isdigit isalnum isspace isupper islower ispunct isxdigit iscntrl isprint isgraph toupper tolower` | ASCII; a one-character string is accepted where a code is (`toupper("abc")` returns a string) |
| `floor ceil round trunc fabs fmod` | exact (`round`: halves away from zero) |
| `pow exp log log2 log10 sin cos tan asin acos atan atan2 cbrt hypot` | pure KingCobra, no libm: within 1 ulp of glibc on 51,000 random inputs (sines of arguments up to 1e300 use exact big-integer reduction by pi/2); `pow`, `log2`, `log10`, `cbrt`, `hypot` use double-double arithmetic |
| `rand srand time abort` | `rand`/`srand` are the interpreter's xorshift64*: the same seed gives the same numbers; `time()` seconds since the epoch |
| `char(s, i)` `lchar(s, i, c)` `getvec(n)` `rlsevec(v)` `buffer(n)` `buffer_from(s)` | B-language helpers; `getvec(n)` is n+1 zeroed words |
| `qsort(a, cmp)` `bsearch(a, key, cmp)` | a **fixed array** (or `qsort(ptr, n, cmp)`); `qsort` is a stable merge sort, `bsearch` returns an index or -1 (`cmp(key, element)`) |
| `sum(a)` `any(a, f)` `all(a, f)` `find(a, f)` `find_index(a, f)` `each(a, f)` `reduce(a, f[, init])` | on fixed arrays (or pointer + count); `find` returns the element (zeroed when none), `find_index` the index or -1 |
| `free_deep is_freed mem_stats mem_quarantine mem_report` | `free` detects double frees (exit 70) and freed blocks wait in a 4096-block quarantine so `is_freed(p)` stays true; `mem_stats()` returns a `MemStats` struct; `mem_report()` prints leaked blocks. `free_deep` is `free` (a raw block has nothing to follow) |
| constants | `EOF EXIT_SUCCESS EXIT_FAILURE RAND_MAX INT_MAX INT_MIN INT64_MAX INT64_MIN LLONG_MAX LLONG_MIN UINT32_MAX CHAR_BIT NULL M_PI M_E` |

Not provided, because kcs has fixed arrays and no objects: the interpreter's `map filter zip sorted keys values items has push range` and the array/string *methods* (`a.map(f)`, `s.pad_left(8)`): calling one gives a compile error that says so.
`alloc_array`/`ptr_from_addr` need a type given as a string; write `alloc(n * sizeof(T)) as *T` and `addr as *T`. `preprocess`/`pp_define` are interpreter-compile-time and have no meaning in a compiled program.

A function of your own with the same name replaces the built-in (`fn abs(x: int) -> int` wins); the compiler-known ones (`print str len ...`) too.
`__bi_*` names are private. After editing `src/builtins.kc` run `sh contrib/embed-builtins.sh` (regenerates `src/builtins_src.kc`) and `sh bootstrap.sh`.

## Optimizer

Single-pass, no IR: constants and `sizeof`/enum expressions are folded; locals are addressed `[rbp+d]` directly and field/constant-index offsets fold into the
final displacement; literal and local operands skip the push/pop dance; comparisons against literals use `cmp reg, imm`/`test`; shifts, multiplications and
unsigned divisions by powers of two become shifts/masks; `x++`/`x += k` on locals become one `add [mem], imm`; constant, string and last arguments go
straight into their registers; jumps to the next instruction are removed. This shrinks `kcs` itself by 24% (155,648 -> 118,792 bytes at that point) with the
same behaviour (all tests unchanged); it does **not** change run time much because values still live in memory slots rather than registers.

## Files

`src/rv.kc` RISC-V encoder · `src/a64.kc` AArch64 encoder · `src/native.kc` back-end dispatch · `lib/mcu.kc` MCU helpers · `src/o1*.kc` the -O1 optimizer · `src/builtins.kc` the built-in functions (+ generated `builtins_src.kc`) · `src/rt.kc` runtime (syscalls, bump allocator, buffers, interning, maps) · `fp.kc` exact decimal->double · `lex.kc` (incl. preprocessor) · `types.kc` ·
`parse.kc` (AST, constant folding, generics, namespaces) · `x64.kc` encoder (integer + SSE2) · `obj.kc` module model · `gen.kc` checker + code generator ·
`elf.kc` (exe, `.o`, `.so`, flat) · `pe.kc` (exe, dll) · `macho.kc` (exe, dylib) · `main.kc` driver.
`rt.kc` is also usable by your own freestanding programs: `import "…/rt.kc";`.

## Verification (what was run)

`tests/run.sh` (96 checks): language features compared byte-for-byte against the `kcc` build; every feature above has its own program (`structs impl
defer_match fnptr generics ns/ pp try floats`) with a hand-computed expected exit status; `.o` linked by gcc and called from C; `.so` loaded with `dlopen`
(imports, 9-argument stack calls, exported data); floats through libm and `snprintf`; flat-binary entry stub; diagnostics; the self-compilation fixed point;
Windows `.exe`/`.dll` loaded by miniature PE loaders (`tests/harness_exe_win.c`, `tests/harness_dll_win.c`) at a non-preferred base so `.reloc` is exercised,
including Win64 float arguments; Mach-O files parsed and checked with LIEF (`tests/check_macho.py`).
Literal conversion was checked against Python's IEEE doubles on 323 literals (subnormals, overflow, ties, 17-digit random values): 0 mismatches.

The built-ins' float formatting was compared with C's `printf("%g")` on 538 values (subnormals, rounding ties, exponents): 0 differences.
The `print` formats of `tests/bi_main.kc` were checked by hand against the interpreter's output (`tests/bi_main.expected` is a golden copy of kcs's own output).

**Tested on real systems:** Linux x86-64 and Windows x86-64 (the Windows build was also exercised in the loaders above); KTLS was exercised against the real internet by `kcs install https://github.com/DivyanshuSinha136/TarboCharger@1.0.0`.

**Not run:** on wine, on real macOS (static Mach-O executables, including the built-in runtime, run in a unicorn CPU emulator with BSD system calls (`tests/macho_emu.py`); dynamic executables and dylibs are validated structurally only — segments, load commands, bind/rebase/export info — never loaded by dyld, and no code signature is written),
and the flat binary on QEMU/hardware.


## The `-O1` optimizer

`-O1` selects a second code generator that works on a virtual-register IR instead of the accumulator model of the default
level (`-O2`/`-O3`/`-Os` still mean the stock one-pass generator). Per function it lowers the AST to IR, optimizes it,
allocates registers with linear scan and emits x86-64 directly:

- AST peephole and pattern matching before any byte is emitted: algebraic and bitwise identities (`x^x`, `x&~x`, `x|x`, `x-x`,
  double negation, shift combinations, rotates) even when no operand is constant; reassociation and constant merging across
  subtrees (`(x+3)+(y+4)` becomes `x+y+7`); division and modulo by constants via multiplication by a magic number.
- Virtual-register pool and linear-scan register allocation (loop-depth weighted spilling, register hints, parallel moves at calls).
- SIB addressing, LEA address/arithmetic folding (`a + b*8 + c`), multiply by 3/5/9 and shift-add sequences.
- Compare + branch macro-fusion (loops are rotated so `cmp`/`jcc` stay adjacent).
- `if`/`else` and `?:` with side-effect-free arms become `cmov`.
- Calls with constant arguments are folded by interpreting the callee's AST (recursion included, bounded step budget).
- Small callees are inlined at the AST level (a small self-recursive function is expanded two levels deep, `-fno-inline-recursive` for one), so the other passes see through them.
- Loop-invariant memory accesses (globals and frame scalars in call-free loops without pointer stores) live in registers; global-address materializations are hoisted out of loops.
- SSE2 vectorizer for element-wise loops (`int`, `i32`/`u32`, `double`; indexes `i`, `i + inv`, `inv + i`) and integer reductions, with a runtime alias check and a
  scalar remainder loop. `-fno-tree-vectorize` disables it.
- Fused multiply-add (`vfmadd`/`vfmsub`/`vfnmadd`/`vfnmsub`), opt-in with `-mfma` or `-march=native`, because it changes
  floating-point rounding.

`try`/`catch`/`throw` and the `syscall` intrinsic are supported (named locals of a function with `try` live in memory). A function using something outside the `-O1` subset (struct values, `defer`, port-I/O intrinsics, generics, function pointers, `goto`, closures, slices, `...rest`, `for` over collections) keeps the stock code; `-fo1-report` lists what was optimized. `-fo1-limit=N` / `-fo1-only=N` help bisect a suspected miscompile.

### AVX2 vectorizer (`-mavx2`, `-march=native`)

With `-mavx2` (or `-march=native` on a CPU that reports `avx2`), `-O1` vector loops use 256-bit VEX instructions with
4 or 8 lanes and a ×4 unrolled body (SSE2 keeps 2/4 lanes ×2), with a `vzeroupper` after each loop so scalar SSE code
runs at full speed. The vectorizer also handles selects: `c ? a : b` on int32, unsigned and double lanes (SSE2 and AVX2) and on int64 lanes
(AVX2 only, SSE2 has no 64-bit compare) becomes compare + blend (`vpcmpgt`/`vpcmpeq`/`cmppd` + `vpblendvb`/`vblendvpd`,
or and/xor masks on SSE2; unsigned compares flip the sign bit first). Small int64 callees made of `if (c) { v = e; }`
or `if (c) { v = e; } else { v = e2; }` statements ending in `return v;` (a `clamp`, an absolute difference) are
expanded into such selects. Not covered: u8/u16 lanes, `else if` chains, early `return` inside the callee. `-mno-avx2` turns it off. Run the result only on AVX2 hardware.

### Tensor optimizer (`-ftensor-opt`, on with `-O1`)

A pass aimed at dense tensor kernels (GEMM, axpy, batched row updates). A `k` loop of the form

    for (k in lo..hi) { let a = E(k); for (j in ..) { C[x] = C[x] + a * B[k*n + j]; } }

is *unrolled and jammed* four deep: the `j` loop applies four `k` steps per pass,
`C[x] = (((C[x] + a0*B0[j]) + a1*B1[j]) + a2*B2[j]) + a3*B3[j]`, which cuts the loads and stores of `C` to a quarter.
Each element still receives its terms in the original order, so the result is bit-identical (no fast-math needed).
`C`, `B` and the arrays read by `E` must be distinct global arrays (otherwise the loop is left alone), and the
leftover `k` iterations run through the original loop. The vectorizer then handles the jammed loop; it also keeps one
hoisted base pointer per array (`&arr[invariant part]`), so the vector loop addresses `[base + i*8]` only.
`-fno-tensor-opt` turns the jam off.

### More `-O1` passes

Beyond the list above, `-O1` also inlines small calls (including one level of self-recursion), hoists loop-invariant
pure operations, folds loads/stores into x86 memory operands (`add reg,[mem]`, `add [mem],reg`), unrolls the SSE2
vector loops ×2, turns self tail calls into loops (`return f(args)`, and the accumulator forms `E + f(args)`, `f(args) + E`, `f(args) - E`, `E * f(args)`, `f(args) * E`; operands of the call-first forms must be side-effect free and read only register locals),
shrink-wraps a leading `if (cond) { return e; }` over the parameters (the early-return path runs before the frame and the callee-saved saves exist; `-fno-shrink-wrap`), coalesces `t = a op b; x = t` copies, treats never-assigned `let n = <constant>` as a constant,
folds `test reg, imm` into branches, merges `lea`+`lea`/`add imm`, and removes duplicate hoisted values (local CSE).
