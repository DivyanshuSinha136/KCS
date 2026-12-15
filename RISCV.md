<p align="center">
  <img src="docs/assets/riscv/hero.svg" alt="KingCobra on RISC-V: bare metal, your own kernel, Linux userspace" width="900">
</p>

<p align="center">
  <a href="README.md">README</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="GRAMMAR.md">Grammar</a> ·
  <a href="FUNCTION.md">Functions</a> ·
  <a href="kcs.toml.md">kcs.toml</a> ·
  <a href="#bare-metal">Bare metal</a> ·
  <a href="#kernel">Your own kernel</a> ·
  <a href="#linux">Linux</a> ·
  <a href="#limits">Limits</a>
</p>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

`kcs` generates RISC-V machine code itself — **no assembler, no linker, no C library** — for 32- and 64-bit cores. This page shows how to write and build programs for three situations:

| You want to write… | Target | Result |
|---|---|---|
| firmware for a **microcontroller** (ESP32-C3, GD32V, CH32V, …) | `riscv32` | `.bin` / `.hex` / `.elf` |
| a **bare-metal 64-bit program or your own kernel** (QEMU virt, boards) | `riscv64-elf` | `.bin` / `.hex` / `.elf` |
| an ordinary **program for Linux on RISC-V** (VisionFive, Milk-V, a Linux VM, `qemu-user`) | `riscv64` | static ELF executable |

<table>
<tr>
<td width="64"><img src="docs/assets/riscv/icon-warn.svg" width="56" alt=""></td>
<td><b>What "Linux kernel" means here.</b> <code>kcs</code> builds <b>Linux programs</b> for RISC-V (a static ELF that talks to the kernel through system calls). It does <b>not</b> build Linux kernel modules (<code>.ko</code>), and it does not compile the Linux kernel itself: <code>.o</code> and <code>.so</code> output is not available for RISC-V yet (<i>"shared libraries and object files are not produced for RISC-V targets yet"</i>). To write <b>a kernel</b>, you write <b>your own</b> — <a href="#kernel">section 3</a> builds a small one that boots in machine mode.</td>
</tr>
</table>

<p align="center"><img src="docs/assets/riscv/targets.svg" alt="riscv32 and riscv64-elf are bare metal, riscv64 is a Linux ELF executable" width="900"></p>

> **How this was checked.** Every program on this page was built with `kcs` 2.6.0 and run in the RISC-V emulator that ships with the compiler source (`tests/rv/rvemu.py`: RV32/RV64, machine mode, a 16550 UART, the machine timer, the QEMU test finisher and the Linux `write`/`exit`/`mmap` calls). They have **not** been run on real RISC-V silicon or under full-system QEMU by the author of this page; the QEMU command lines below are the standard ones for the `virt` machine. Please report anything that behaves differently on your board.

## Contents

1. [Common ground: sizes, `-march`, and what is different](#common)
2. [Bare metal](#bare-metal) — hello, memory map, boot, flash + RAM, interrupts, peripherals
3. [Your own kernel](#kernel) — a complete mini kernel
4. [Linux on RISC-V](#linux)
5. [Running and debugging](#run)
6. [Limits and honest gaps](#limits)
7. [Cheat sheet](#cheat)

<a id="common"></a>
## <img src="docs/assets/riscv/icon-chip.svg" width="34" align="top" alt=""> Common ground

The language is the same on every target; only the register width and the system layer change.

| | `riscv32` | `riscv64-elf` / `riscv64` |
|---|---|---|
| `int`, `usize`, pointers | 32 bit | 64 bit |
| `float` | single precision, needs `f` in `-march` | double precision, needs `d` in `-march` |
| default `-march` | `rv32im` | `rv64im` (Linux: `rv64gc`: atomics and floating point on) |
| atomics (`atomic_*`, `spin_lock`) | need `a`, e.g. `-march=rv32ima` | need `a`, e.g. `-march=rv64ima` |
| built-in `print`, `alloc`, … | not available (write your own output with `mcu.kc`) | available (UART or Linux syscalls) |

`-march` is `rv32im[a][f]` or `rv64im[a][d]`; the **M** extension (multiply/divide) is always required. A missing extension is a clear error:

```text
kcs: error: floating point needs the F extension: add 'f' to -march (e.g. -march=rv32imf); `float` is single precision on riscv32
at.kc:3:24: error: atomic instructions need the A extension (add 'a' to -march, e.g. -march=rv32ima) [KC0606]
```

The optimizer (`-O1`) works on RISC-V, and a [`kcs.toml`](kcs.toml.md) works too: put `target = "riscv32"` (or `riscv64-elf`, `riscv64`) under `[package]` — `kind = "flat"` is *not* needed. See the project example in the [cheat sheet](#cheat).

**Target-specific intrinsics** (they exist only where the hardware has them; elsewhere you get `KC0606`):

| Intrinsic | Meaning |
|---|---|
| `csr_read(n)`, `csr_write(n, v)`, `csr_set(n, v)`, `csr_clear(n, v)` | read / write / set bits / clear bits of control register `n`; `csr_set` / `csr_clear` return the old value |
| `wfi()`, `nop()`, `fence()`, `fence_i()` | wait for interrupt, no-op, memory fence, instruction fence |
| `irq_enable()`, `irq_disable()` | set / clear `mstatus.MIE` |
| `ecall()` | raise an environment call (no arguments) |
| `rdtsc()` | cycle counter (`cycle` CSR) |
| `atomic_xchg`, … | atomic operations (need `a`) |
| `syscall(n, a, b, …)` | **Linux target only**: a system call |

<a id="bare-metal"></a>
## <img src="docs/assets/riscv/icon-boot.svg" width="34" align="top" alt=""> Bare metal

### Hello, UART

```kc
// examples/riscv/hello32.kc
import "mcu.kc";                       // putc, puts, putln, print_int, print_hex, mmio_*, crc32, ring buffers…
fn main() -> int {
    putln("hello from riscv32");
    print_hex(0xBEEF); putc('\n');
    return 0;
}
```

```bash
kcs hello32.kc --target=riscv32 -I lib -o hello32.bin     # lib/ holds mcu.kc, rv.kc, …
```

```text
hello from riscv32
beef
```

`-o` decides the format: `.bin` (raw image), `.hex` (Intel HEX) or `.elf`; `--format=bin|hex|elf` overrides. The image starts at `--base` (default `0x80000000`, where QEMU's `virt` machine has RAM) and `pc` starts there.

### Using the built-ins on 64-bit bare metal

On `riscv64-elf` the usual built-ins (`println`, f-strings, `printf`, `alloc`, `exit`, …) work: output goes to a 16550 UART at `0x10000000`, the heap is a static 64 KiB array, and `exit` stops the CPU. The built-ins use floating point, so build with the **D** extension:

```kc
// examples/riscv/hello64.kc
fn main() -> int {
    println("hello from riscv64 bare metal");
    let xs: int[3] = [3, 1, 2];
    var s = 0;
    for (x in xs) { s += x; }
    println(f"sum = {s}");
    let p = alloc(16);
    printf("heap at %s\n", p != null ? "ok" : "null");
    return 0;
}
```

```bash
kcs hello64.kc --target=riscv64-elf -march=rv64imafd -o hello64.bin
```

```text
hello from riscv64 bare metal
sum = 6
heap at ok
```

| Define (`-D…`) | Default | Meaning |
|---|---|---|
| `KCS_UART` | `0x10000000` | UART base address (a 16550: data at +0, line status at +5) |
| `KCS_HEAP` | `65536` | size of the static heap in bytes |
| `KCS_EXIT` | *(none)* | address of the QEMU test finisher (`0x100000`): `exit(0)` then powers the VM off, `exit(n)` reports failure `n` |
| `KCS_HZ` | `10000000` | the tick rate used by `clock()` |

Only the built-ins you call are emitted. A function you define yourself with the same name (`print`, `alloc`, …) replaces the built-in.

<p align="center"><img src="docs/assets/riscv/memmap.svg" alt="QEMU virt memory map: RAM 0x80000000, UART 0x10000000, PLIC 0x0C000000, CLINT 0x02000000, test finisher 0x100000" width="900"></p>

### What runs before `main`

<p align="center"><img src="docs/assets/riscv/boot.svg" alt="reset, sp, optional .data copy and .bss clear, optional mtvec, main, wfi loop" width="900"></p>

The compiler writes a tiny start-up routine in front of your code:

1. `sp` is loaded with `--stack` (default: `--ram` + `--ram-size`, or `--base` + 2 MiB).
2. With `--ram`: `.data` is copied from flash to RAM and `.bss` is cleared (see below). Without `--ram`, everything lives in the loaded image and `.bss` is **part of the image**, so it starts as zero.
3. If you define `trap_handler`, its address is written to `mtvec`.
4. Your entry function is called — `main` by default, or the one named by `--entry` (`kmain` is also tried).
5. When it returns, the core sits in a `wfi` loop.

The registers `a0`/`a1` are **not** touched before the call (unless you use `--ram`, which uses them for the copy), so a loader that passes values there reaches your entry function's first two parameters.

> **One hart only.** The start-up code does **not** park other harts. If your machine starts several harts at the same address (QEMU `-smp 2` or more with `-bios none`), they would all run the same code on the same stack. Run with `-smp 1`, or let your boot ROM / OpenSBI pick one hart before your image starts.

### Flash + RAM (microcontrollers)

<p align="center"><img src="docs/assets/riscv/ramsplit.svg" alt="Code in flash; with --ram the boot code copies .data to RAM and clears .bss" width="900"></p>

On a chip where the program runs from flash and variables live in RAM:

```bash
kcs prog.kc --target=riscv32 -march=rv32ima \
    --base 0x08000000 --ram 0x20000000 --ram-size 0x8000 -I lib -o prog.hex
```

`--ram-size` places the stack at the top of RAM. Global variables with initial values (`var counter: int = 7;`) are copied from flash to RAM at boot; uninitialized ones (`var buf: u8[256];`) are cleared to zero. This was run for `.bin`, `.hex` and `.elf` output.

### Interrupts and traps

`rv.kc` wraps the machine-mode CSRs, the CLINT timer and the PLIC. Define a function called **`trap_handler`**: every trap enters it, and all registers are saved and restored for you (it ends in `mret`).

<p align="center"><img src="docs/assets/riscv/traps.svg" alt="main loop, timer interrupt, trap_handler, return to main" width="900"></p>

```kc
// examples/riscv/tick.kc — a periodic machine-timer interrupt
import "rv.kc";

var ticks_seen: int;
const PERIOD: usize = 2000;

fn trap_handler() {                                            // installed in mtvec by the boot code
    let cause = trap_cause();
    if (trap_is_interrupt(cause) && trap_code(cause) == 7) {   // 7 = machine timer
        ticks_seen++;
        timer_after(PERIOD);              // re-arm: moving mtimecmp also clears the interrupt
    }
}

fn main() -> int {
    putln("timer demo");
    timer_irq_start(PERIOD);
    while (ticks_seen < 3) { }            // on real hardware: { wfi(); } sleeps until the next interrupt
    irq_disable();
    puts("ticks: "); print_int(ticks_seen); putc('\n');
    return 0;
}
```

```bash
kcs tick.kc --target=riscv32    -march=rv32ima -I lib -o tick.bin     # also --target=riscv64-elf -march=rv64ima
```

```text
timer demo
ticks: 3
```

Useful pieces of `rv.kc`:

| Function | Meaning |
|---|---|
| `hart_id()`, `cycle_count()` | `mhartid`, `mcycle` |
| `trap_cause()`, `trap_pc()`, `trap_value()` | `mcause`, `mepc`, `mtval` |
| `trap_is_interrupt(c)`, `trap_code(c)` | split `mcause` into the interrupt flag and the code |
| `trap_return_next()` | skip the instruction that trapped (`mepc += 4`), e.g. after an `ecall` |
| `trap_vector_set(addr)` | install a handler yourself (`mtvec`, direct mode) |
| `irq_unmask(MIE_MTIE \| MIE_MEIE \| MIE_MSIE)`, `irq_mask(…)` | enable / disable single sources in `mie` |
| `irq_save()`, `irq_restore(s)` | critical sections |
| `timer_after(n)`, `timer_irq_start(n)`, `timer_stop()` | arm / stop the CLINT timer (`clint_base`, `mtime_hz`) |
| `ticks()`, `delay_ticks(n)`, `delay_us(n)`, `delay_ms(n)` | time and busy-wait delays |
| `plic_set_priority(src, p)`, `plic_enable(src)`, `plic_claim()`, `plic_complete(id)` | external interrupts through the PLIC (`plic_base`) |
| `spin_lock(&l)`, `spin_unlock(&l)`, `spin_trylock(&l)` | spin locks (need `-march=…a`) |

Functions named **`isr_*`** are also compiled as interrupt handlers (all registers saved, `mret`); install one yourself with `csr_write(0x305, fnaddr(isr_timer) as int)`.

> Handlers return with `mret`, i.e. they are **machine-mode** handlers. A software `ecall` handler (`cause == 11`, then `trap_return_next()`) follows the same shape, but the bundled emulator does not model `ecall` traps, so it is not among the verified programs.

### Peripherals and helper libraries

The `lib/` folder of the compiler holds plain KingCobra libraries; import them with `-I lib`. Change the variables at the top (`mcu_uart`, `clint_base`, `plic_base`, `mtime_hz`) for your chip.

| File | What it gives you |
|---|---|
| `mcu.kc` | UART output, `mmio_r8/16/32`, `mmio_w8/16/32`, `mmio_set32`/`clr32`, GPIO bit helpers, `crc32`, `crc16_ccitt`, ring buffers, fixed-point maths, string and memory helpers |
| `rv.kc` | CSR numbers, traps, interrupts, CLINT timer, PLIC, spin locks |
| `hal.kc` | the pin and delay layer under the bit-banged drivers |
| `uart.kc`, `i2c.kc`, `spi.kc`, `can.kc`, `usb.kc` | UART (16550, PL011, soft UART), I²C master, SPI master, CAN frames and bit timing, a USB full-speed device stack |

Memory-mapped I/O is plain pointer access, so there is nothing special to learn:

```kc
const GPIO_OUT = 0x10012000;                   // an example address
fn led(on: bool) { if (on) { mmio_set32(GPIO_OUT, 1 << 5); } else { mmio_clr32(GPIO_OUT, 1 << 5); } }
```

<a id="kernel"></a>
## <img src="docs/assets/riscv/icon-kernel.svg" width="34" align="top" alt=""> Your own kernel

A kernel here is just a bare-metal program that owns the machine: it sets up traps and a timer, keeps a table of work, and decides what runs next. The example below boots, enables a timer tick, runs three tasks one after another and powers the (virtual) machine off. It uses a **function-pointer task table**, `struct`s, and the QEMU test finisher.

```kc
// examples/riscv/minikernel.kc
import "rv.kc";

const MAX_TASKS = 4;
const QEMU_FINISHER = 0x100000;                 // QEMU virt "test finisher": write 0x5555 to power off

struct Task { name: string, run: fn(int) -> int, arg: int, done: bool }

var tasks: Task[4];
var n_tasks: int;
var ticks_seen: int;

fn trap_handler() {                             // every trap lands here (mtvec)
    let c = trap_cause();
    if (trap_is_interrupt(c) && trap_code(c) == 7) { ticks_seen++; timer_after(5000); return; }
    puts("trap "); print_hex(c as usize); puts(" at "); print_hex(trap_pc() as usize); putc('\n');
    while (true) { }
}

fn spawn(name: string, f: fn(int) -> int, arg: int) -> bool {
    if (n_tasks >= MAX_TASKS) { return false; }
    tasks[n_tasks] = Task { name: name, run: f, arg: arg, done: false };
    n_tasks++;
    return true;
}

fn count_to(n: int) -> int { var s = 0; for (i in 1..n + 1) { s += i; } return s; }
fn fact(n: int) -> int { var r = 1; for (i in 2..n + 1) { r *= i; } return r; }
fn crc_of(n: int) -> int { var b: u8[8]; for (i in 0..8) { b[i] = (i * n) as u8; } return crc32(&b[0], 8) as int & 0xFFFF; }

fn schedule() {
    var left = n_tasks;
    while (left > 0) {
        for (i in 0..n_tasks) {
            if (!tasks[i].done) {
                let r = tasks[i].run(tasks[i].arg);
                puts("  task "); puts(tasks[i].name); puts(" -> "); print_int(r); putc('\n');
                tasks[i].done = true; left--;
            }
        }
    }
}

fn main() -> int {
    putln("minikernel 0.1 booting");
    puts("hart "); print_int(hart_id()); putc('\n');
    timer_irq_start(5000);
    spawn("sum", count_to, 100);
    spawn("fact", fact, 10);
    spawn("crc", crc_of, 3);
    schedule();
    puts("ticks seen: "); print_int(ticks_seen > 0 ? 1 : 0); putc('\n');
    irq_disable();
    putln("power off");
    *(QEMU_FINISHER as *u32) = 0x5555;
    while (true) { wfi(); }
    return 0;
}
```

```bash
kcs minikernel.kc --target=riscv64-elf -march=rv64ima -I lib -o minikernel.elf     # 16 KB
kcs minikernel.kc --target=riscv32    -march=rv32ima -I lib -o minikernel.bin     # 16 KB, same source
```

```text
minikernel 0.1 booting
hart 0
  task sum -> 5050
  task fact -> 3628800
  task crc -> 10277
ticks seen: 1
power off
```

Both builds printed exactly this in the emulator.

### Growing it into a real kernel

| Next step | How, with what `kcs` offers |
|---|---|
| **Drivers** | memory-mapped registers through `mmio_*` or typed pointers (`*(addr as *u32) = v`); copy the pattern of `uart.kc` and `i2c.kc` |
| **External interrupts** | `plic_enable(src)`, `irq_unmask(MIE_MEIE)`, and in `trap_handler`: `let id = plic_claim(); … plic_complete(id);` |
| **Memory allocation** | a bump or free-list allocator over a region you reserve (`var heap: u8[65536];`), or `alloc` from the built-ins on `riscv64-elf` |
| **System calls** | an `ecall` from your own code should land in `trap_handler` (cause 11 from M-mode; not run in the emulator); pass arguments in your own variables, since the intrinsic carries none |
| **Locks and several harts** | `-march=…a`, `spin_lock`; park the other harts in your boot ROM first (see the note above) |
| **Real tasks (preemption)** | switching stacks needs register save/restore code that the language cannot express yet (there is no inline assembly), so the scheduler above runs tasks *to completion* |

<a id="linux"></a>
## <img src="docs/assets/riscv/icon-penguin.svg" width="34" align="top" alt=""> Linux on RISC-V

`--target=riscv64` produces a **static ELF executable** (`rv64gc`, no libc, no dynamic loader) that runs on any 64-bit RISC-V Linux. The built-ins use raw Linux system calls (`write`, `read`, `exit_group`, `mmap`, `clock_gettime`), so `println`, `printf`, f-strings, `alloc` and `input` all work as on x86-64.

```kc
// examples/riscv/lin.kc
struct Point { x: int, y: int }
fn dist2(p: Point) -> int { return p.x * p.x + p.y * p.y; }

fn main(argc: int, argv: **u8) -> int {
    println(f"{argc} argument(s)");
    for (i in 0..argc) { println(argv[i]); }
    let p = Point { x: 3, y: 4 };
    printf("dist2 = %d, sqrt = %f\n", dist2(p), sqrt(dist2(p) as float));
    let msg = "raw write\n";
    syscall(64, 1, msg, len(msg));          // write(1, msg, n): the riscv64 Linux system-call numbers
    return 7;
}
```

```bash
kcs lin.kc --target=riscv64 -o lin          # -O1 works too
file lin
# lin: ELF 64-bit LSB executable, UCB RISC-V, double-float ABI, version 1 (SYSV), statically linked
./lin a b                                   # on a RISC-V Linux machine
```

```text
3 argument(s)
lin
a
b
dist2 = 25, sqrt = 5.000000
raw write
```

and the process exit status is `7`.

* **`main(argc, argv, envp)`** receives the standard values; `return n` ends the process with status `n`.
* **`syscall(nr, a0, …)`** is a raw call using the RISC-V Linux numbers (`write` 64, `read` 63, `exit_group` 94, `mmap` 222, `clock_gettime` 113, `openat` 56, `close` 57, …). The return value is the kernel's, so a result between −4095 and −1 is `-errno`.
* **Cross-compiling** from x86-64 Linux or Windows works: the compiler is the same binary, you only add `--target=riscv64`. `kcs` can also build it from a `kcs.toml` with `target = "riscv64"`.
* **No dynamic libraries.** The program cannot call into libc or other `.so` files; everything it needs is compiled in.

### Running a RISC-V Linux program without a board

| Way | Command |
|---|---|
| On RISC-V hardware | copy `lin`, `chmod +x lin`, `./lin` |
| Emulate one program (Linux host with QEMU user mode) | `qemu-riscv64 ./lin a b` |
| A full RISC-V Linux VM | boot it with `qemu-system-riscv64 -M virt …`, then copy the binary in |
| The compiler's own test emulator | `python3 tests/rv/rvemu.py --xlen 64 --linux lin a b` |

<a id="run"></a>
## <img src="docs/assets/riscv/icon-uart.svg" width="34" align="top" alt=""> Running and debugging bare-metal images

**Emulator that ships with the compiler** (what the examples above used):

```bash
python3 tests/rv/rvemu.py --xlen 32 hello32.bin                 # raw image: loaded at 0x80000000
python3 tests/rv/rvemu.py --xlen 64 minikernel.elf              # ELF and Intel HEX are detected
python3 tests/rv/rvemu.py --xlen 32 --base 0x08000000 prog.hex  # when you used --base
```

The emulator prints what the program writes to the UART and stops when the program powers off, or reaches `wfi` with no interrupt pending (so `while (…) { wfi(); }` loops that wait for a timer stop it early — spin with an empty body, as `tick.kc` does, or run under QEMU).

**QEMU** (the standard command lines for the `virt` machine; not run by the author of this page):

```bash
qemu-system-riscv64 -M virt -bios none -nographic -smp 1 -kernel minikernel.elf
qemu-system-riscv32 -M virt -bios none -nographic -smp 1 -kernel hello32.elf
# a raw .bin: load it at the base address
qemu-system-riscv64 -M virt -bios none -nographic -smp 1 -device loader,file=hello64.bin,addr=0x80000000
```

`-bios none` makes QEMU start your image directly in machine mode, which is what the generated start-up code expects. Press <kbd>Ctrl</kbd>+<kbd>A</kbd> then <kbd>X</kbd> to quit when the program does not power off by itself (add `-DKCS_EXIT=0x100000` for the built-ins, or write `0x5555` to `0x100000` as the mini kernel does).

**Flashing a microcontroller:** `.hex` goes to any vendor tool that takes Intel HEX; `.bin` to a flasher at the `--base` address; `.elf` to OpenOCD/GDB. Set `--base` to the chip's flash address and `--ram` / `--ram-size` to its RAM.

**Debugging tips**

* Print early: `putc` / `puts` from `mcu.kc` need no setup beyond the UART address.
* In `trap_handler`, print `trap_cause()` and `trap_pc()` for unexpected traps; `mcause` 2 is an illegal instruction (often a missing `-march` extension on a real chip), 5/7 are bad load/store addresses.
* `csr_read(0xF14)` is the hart id; `csr_read(0x301)` (`misa`) tells which extensions the chip really has.

<a id="limits"></a>
## <img src="docs/assets/riscv/icon-warn.svg" width="34" align="top" alt=""> Limits and honest gaps

| Limit | What to do |
|---|---|
| **No Linux kernel modules, no kernel build.** | Write a user-space program (`riscv64`) or your own kernel (`riscv64-elf`). |
| `.o` and `.so` output are not produced for RISC-V. | Build an executable or a flat image; for libraries, import `.kc` sources. |
| No inline assembly; the only privileged instructions are the intrinsics above. No `sret`, and `ecall` takes no arguments. | Machine mode only: use `-bios none`. A supervisor-mode payload under OpenSBI (SBI calls need `a7`/`a0` set before `ecall`) cannot be written with the current intrinsics. |
| The boot code does not park other harts and does not set up `mstatus` beyond what the intrinsics do. | One hart (`-smp 1`), or your own boot ROM. |
| `isr_*` / `trap_handler` return with `mret`. | Machine-mode handlers only. |
| `--check` (checked arithmetic, see [TOOLS.md](TOOLS.md)) and `async`/`await` are x86-64 only. | `--check` is refused with an error on RISC-V and AArch64; use `assert` instead. |
| `riscv32` has no built-ins (`print`, `alloc`, …) and 4-byte `int`. | Use `mcu.kc` for output and your own allocator. |
| Built-ins on `riscv64-elf` need `-march=…d`. | `-march=rv64imafd`. |
| Tested in the bundled emulator, not on real RISC-V hardware by the author of this page. | Treat board-specific addresses (UART, CLINT, PLIC, GPIO) as yours to set. |

<a id="cheat"></a>
## Cheat sheet

```bash
# microcontroller (RV32), flash + RAM, HEX for the flasher
kcs fw.kc --target=riscv32 -march=rv32ima -O1 --base 0x08000000 --ram 0x20000000 --ram-size 0x8000 -I lib -o fw.hex

# 64-bit bare metal with the built-ins (UART, static heap), QEMU virt
kcs app.kc --target=riscv64-elf -march=rv64imafd -DKCS_EXIT=0x100000 -o app.elf
qemu-system-riscv64 -M virt -bios none -nographic -smp 1 -kernel app.elf

# your own kernel: entry named kmain, loaded at 0x80200000
kcs kernel.kc --target=riscv64-elf --entry kmain --base 0x80200000 -I lib -o kernel.bin

# a Linux program for RISC-V boards
kcs tool.kc --target=riscv64 -O1 -o tool
```

```toml
# the same, as a project: kcs.toml
[package]
name   = "fw"
entry  = "src/main.kc"
target = "riscv32"
[build]
include = ["lib"]
flags   = ["-march=rv32ima", "--base", "0x08000000", "--format=hex"]
```

`kcs build` then writes `build/debug/fw` (no extension; the format comes from `--format`), and `target = "riscv64"` builds a Linux executable the same way. Both were built and run.

| Option | Meaning |
|---|---|
| `--target=riscv32 \| riscv64-elf \| riscv64` | choose the machine |
| `-march=rv32im[a][f]`, `-march=rv64im[a][d]` | extensions |
| `--base <addr>` | where the image lives (flash address) — default `0x80000000` |
| `--ram <addr> --ram-size <n>` | keep `.data`/`.bss` in RAM; stack at the top |
| `--stack <addr>` | stack pointer at reset |
| `--entry <name>` | entry function (default `main`, then `kmain`) |
| `-o x.bin \| x.hex \| x.elf`, `--format=…` | output format |
| `-DKCS_UART=…  -DKCS_HEAP=…  -DKCS_EXIT=…` | built-ins on `riscv64-elf` |

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<p align="center"><sub>← <a href="README.md">README</a> · <a href="GRAMMAR.md">Grammar</a> · <a href="FUNCTION.md">Functions</a> · <a href="kcs.toml.md">kcs.toml</a> · <a href="docs/REFERENCE.md">Reference</a></sub></p>
