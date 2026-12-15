# 9. Systems programming

KingCobra can write kernels, boot loaders, drivers and firmware. The compiler produces freestanding code (no libc, no loader), and the language has the low-level pieces C programmers expect.

## volatile

`volatile *p`, `volatile a[i]` and `volatile dev->reg` are accesses that **always happen, in the order written**, for memory-mapped registers and flags changed by hardware.

```kc run
var device_flag: int;

fn wait_for_device(flag: *int) -> int {
    var spins = 0;
    loop {
        if volatile *flag != 0 { break; }          // this load really happens every time
        spins++;
        if spins == 5 { volatile *flag = 1; }      // "the device answers"
    }
    return spins;
}
fn main() -> int { return wait_for_device(&device_flag) == 5 ? 0 : 1; }
```

A function that uses `volatile` (or `asm`) is never optimized by `-O1`; the one-pass generator already performs every access exactly as written. Only the marked accesses are guaranteed: another function that reads the same variable without `volatile` may still be optimized.

Memory-mapped I/O is plain pointer access: `*(0x10000000 as *u8) = 'A';`. On the bare-metal targets kcs keeps values in memory rather than registers, so such accesses really happen.

## asm

| Form | Meaning |
|---|---|
| `asm("nop; hlt");` | fixed, operand-less instructions of the target |
| `asm { 0x0F, 0x05 }` | raw machine code: bytes on x86-64, 32-bit words on RISC-V and AArch64 |

Instruction names: x86-64 `nop cli sti hlt pause int3 ud2 ret leave cpuid rdtsc rdtscp rdmsr wrmsr syscall sysret iretq swapgs wbinvd invd lfence sfence mfence clc stc cmc cld std pushfq popfq xgetbv`, `int N`; RISC-V `nop ecall ebreak wfi mret sret fence fence.i pause ret`; AArch64 `nop yield wfe wfi sev sevl isb dsb dmb eret ret`; plus the directives `.byte .short .word .long .quad .zero`. `asm` is not an assembler: anything else is written as bytes. An asm block may clobber every caller-saved register and cannot name KingCobra variables.

```kc run
fn raw_machine_code() -> int {              // x86-64: mov eax, 42 ; leave ; ret
    asm { 0xB8, 0x2A, 0x00, 0x00, 0x00 }
    asm("leave; ret");
    return 0;
}
fn main() -> int { return raw_machine_code() == 42 ? 0 : 1; }
```

## Intrinsics

| Intrinsic | |
|---|---|
| `syscall(nr, a1..a6)` | raw system call (Linux; on macOS the BSD numbers) |
| `inb inw inl outb outw outl` | x86 port I/O |
| `cli sti hlt pause rdtsc int3 ud2 mfence` | x86 instructions |
| `atomic_xchg(p, v)`, `atomic_add(p, v)`, `atomic_cas(p, old, new)` | atomics (RISC-V needs `a` in `-march`) |
| `fnaddr(f)`, `callp(addr, args...)` | address of a function; indirect call (up to 16 arguments) |
| `fsqrt`, `fabs` | floating point |
| `csr_read/write/set/clear`, `wfi`, `ecall`, `ebreak`, `fence`, `irq_enable/disable` | RISC-V |
| `sysreg_read(id)`, `sysreg_write(id, v)`, `isb`, `wfe`, `icache_sync(p)` | AArch64 (`id` = o0:op1:CRn:CRm:op2 as 16 bits, e.g. `0xC600` = VBAR_EL1) |
| `exc_swap(v)` | installs a new head of the try-handler chain and returns the old one (used by the task scheduler) |

### x86-64 hardware control (2.10.2)

All of these compile to one or a few instructions. Privileged ones need ring 0: a `--target=flat` kernel, a boot loader, or an emulator.

| Group | Intrinsics |
|---|---|
| CPU identification | `cpuid(leaf[, sub[, out: *u32]])` (returns eax; `out` receives eax, ebx, ecx, edx), `rdtscp([aux])`, `rdrand(p) -> bool`, `rdseed(p) -> bool`, `xgetbv(n)`, `rdpmc(n)` |
| MSRs and control registers | `rdmsr(n)`, `wrmsr(n, v)`, `read_cr0/2/3/4/8()`, `write_cr0/2/3/4/8(v)`, `read_flags()`, `write_flags(v)`, `read_rsp()` |
| Descriptor tables | `lgdt(p)`, `lidt(p)`, `sgdt(p)`, `sidt(p)`, `ltr(sel)`, `lldt(sel)` (`p` points to 10 bytes: u16 limit, u64 base), `swapgs()` |
| Caches and memory | `lfence sfence mfence`, `clflush(p)`, `prefetch(p)`, `invlpg(p)`, `wbinvd()`, `monitor(p)`, `mwait()` |
| String and port I/O | `rep_movsb(dst, src, n)`, `rep_stosb(dst, byte, n)`, `insb/insw/insl(port, buf, n)`, `outsb/outsw/outsl(port, buf, n)` |
| Bits and atomics | `popcnt bswap ctz clz` (`ctz`/`clz` of 0 give 64), `rotl(x, n)`, `rotr(x, n)`, `atomic_or/and/xor(p, v)` (return the old value) |
| Raw code | `emit(0x0F, 0x05, ...)` inserts constant bytes at that point |

**Interrupt handlers.** A function named `isr_*` saves every general-purpose register, receives a pointer to the CPU's interrupt frame (`frame[0]` rip, `[1]` cs, `[2]` rflags, `[3]` rsp, `[4]` ss; writing `frame[0]` changes where `iretq` returns) and returns with `iretq`. `isr_err_*` is for exceptions that push an error code (`fn isr_err_pf(frame: *int, code: int)`); the code is removed before `iretq`. Register a handler with `fnaddr(isr_x)` in an IDT. SSE state is not saved, so use no floating point in a handler. Handlers always use the stock code generator, also under `-O1`.

**`lib/x86.kc`** (`-I lib`): CPU feature tests (`cpu_vendor cpu_brand cpu_signature cpu_has(CPU_AVX2)`), GDT/IDT/TSS builders and loaders (`gdt_flat64 gdt_load gdt_reload_segments idt_set idt_load`), 8259 PIC, 8254 PIT, TSC calibration and `delay_us`, 16550 serial, VGA text console, PCI configuration space (`pci_scan pci_bar pci_enable`), CMOS clock, PS/2 reset, local APIC and I/O APIC, 4-level paging (`paging_identity_2m page_map page_translate`), `fpu_sse_enable`. See `examples/kernel_x86.kc`.

**`lib/hw.kc`** (`-I lib`; x86-64, AArch64 and RISC-V Linux; no libc): readers for sysfs and procfs (CPU count and frequency, governor, thermal zones, battery, backlight, DMI, memory, PCI and USB lists), `hw_iopl`/`hw_ioperm` (raw x86 ports), `hw_map_phys` (`/dev/mem`), I2C (`hw_i2c_*`, SMBus, scan), SPI (`hw_spi_*`), GPIO uAPI v2 (`hw_gpio_*`), serial ports with termios (`hw_serial_*`, `hw_pty_open`), RTC.

`kcs cpu` prints the processor's vendor, brand, family and features and says whether `-O1 -mavx2` and `-march=native` can run on it.

## Attributes

| Attribute | Effect |
|---|---|
| `@align(N)` | N a power of two up to 4096. Before a `struct`/`union`: size is rounded up and arrays keep the alignment. Before a global `let`/`var`: the section start honours it (executables, flat images, PE, Mach-O, ELF objects). Locals are not over-aligned |
| `@packed` | same as `packed struct` |
| `@used` | keep a function even if `-fgc-functions` would drop it (interrupt vectors referenced only from assembly) |
| `@inline @noinline @cold @hot` | accepted as hints; they do not change the code today |

```kc run
@align(64) struct CacheLine { data: int }
@packed struct Header { tag: u8, len: u32, crc: u8 }
@align(4096) var page: u8[4096];
static_assert(sizeof(CacheLine) == 64 && sizeof(Header) == 6, "layout");

@used fn interrupt_stub() -> int { return 1; }

fn main() -> int { return ((&page[0] as int) % 4096 == 0 && interrupt_stub() == 1) ? 0 : 1; }
```

## Targets

`kcs targets` lists them. Code generation is native for all of them.

| `--target=` | Produces | For |
|---|---|---|
| `linux` (default on Linux) | static ELF64 executable, `.o`, `.so` | x86-64 Linux, no libc, no loader |
| `windows` | `.exe`, `.dll` | imports only `msvcrt.dll` and `kernel32.dll` (and `ws2_32.dll` with async) |
| `macos` | Mach-O executable, `.dylib` | x86-64 macOS (BSD system calls) |
| `flat` | flat binary | x86-64 kernels and boot loaders (`--base 0x10000 --stack 0x90000 --entry kmain`) |
| `riscv32` | `.bin`, `.hex`, `.elf` | microcontrollers (ESP32-C3/C6, GD32V, CH32V, FE310, RP2350 Hazard3, QEMU `virt`) |
| `riscv64-elf` | `.bin`, `.hex`, `.elf` | 64-bit RISC-V without an OS |
| `riscv64` | static ELF64 | RISC-V Linux boards |
| `aarch64-elf` | `.bin` (kernel8.img), `.hex`, `.elf` | Raspberry Pi bare metal at EL1, QEMU `virt` |
| `aarch64` | static ELF64 | ARM64 Linux (Raspberry Pi OS) |

```
$ kcs blink.kc --target=riscv32 -I lib -o blink.elf
$ kcs app.kc  --target=riscv32 --base 0x08000000 --ram 0x20000000 --ram-size 0x8000 -o app.hex
$ kcs tool.kc --target=riscv64 -o tool
$ kcs kernel.kc --target=aarch64-elf --base 0x80000 -o kernel8.img
```

Linux triples such as `x86_64-w64-mingw32` are also accepted.

### Bare metal

* The boot code sets the stack pointer (`--stack`, default `--ram + --ram-size`, or base + 2 MiB), copies `.data` from ROM and clears `.bss` when `--ram` is given, installs the trap handler (`mtvec` / `VBAR_EL1`), calls `main` (`--entry` to change) and sleeps in a `wfi` loop. Default `--base`: `0x80000000` (RISC-V virt), `0x40000000` (AArch64 virt; use `0x80000` for a Raspberry Pi `kernel8.img`). AArch64 expects EL1, parks cores 1..n and enables the FPU.
* **Interrupts**: a function named `isr_*` or `trap_handler` saves every caller-saved register and returns with `mret` / `eret` (floating-point registers are not saved on AArch64).
* **Word size**: on `riscv32` `int`, `usize` and pointers are 32 bits (`i64`/`u64` do not exist) and `float` is single precision (`-march=...f`). riscv64 and AArch64 have double precision.
* **Runtime**: the built-ins run on 64-bit bare metal with a UART and a static heap: `-DKCS_UART=addr -DKCS_HEAP=bytes -DKCS_EXIT=addr` (16550 on RISC-V, PL011 on AArch64). On `riscv32` use `lib/mcu.kc` instead.
* **Flags for freestanding code**: `-ffreestanding`, `-nostdlib`, `-fno-builtin`, `--target=flat` never add the built-ins.
* `-O1` is x86-64 only; RISC-V and AArch64 use the one-pass generator. RISC-V output uses 32-bit instructions (no compressed code).
* **Not done**: Cortex-M (Thumb-2: STM32, RP2040), AVR, Xtensa (ESP32 classic/S3), software floating point on `riscv32` without `f`, `extern fn` imports and `.o`/`.so` output on these targets.

### Helper libraries and drivers

Import with `-I lib` (or from the installed standard library):

| File | Content |
|---|---|
| `lib/rv.kc` | RISC-V CSR numbers, `hart_id`, `cycle_count`, trap helpers, `irq_save/restore`, the CLINT timer (`delay_us/ms`, `timer_after`), PLIC, spin locks |
| `lib/mcu.kc` | MMIO and GPIO bit helpers, UART printing, `mem_*`/`str_*` functions, `crc32`, `crc16_ccitt`, a byte ring buffer, Q16.16 fixed point for chips without an FPU |
| `lib/hal.kc` | pin and delay layer with hooks to replace the MMIO GPIO default |
| `lib/i2c.kc` | bit-banged I2C master (clock stretching, arbitration, 7- and 10-bit addresses, `i2c_scan`, bus recovery, SMBus PEC) and an OpenCores controller driver |
| `lib/spi.kc` | bit-banged SPI master (modes 0-3, 1-32 bit words) and 25-series NOR flash commands |
| `lib/uart.kc` | 16550 and PL011 drivers, polled and interrupt receive into a ring, a soft UART |
| `lib/can.kc` | classic CAN frames, bit-timing calculator, filters, J1939 helpers, an MCP2515 driver |
| `lib/usb.kc` | a USB 2.0 full-speed device stack (control endpoint, CDC-ACM, HID keyboard); you supply a small controller driver |

## Shared libraries and C interop

* `extern fn name(a: int, b: *u8) -> int [from "lib"];` imports a C function. Executables with imports are written as dynamically linked PIE files (`/lib64/ld-linux-x86-64.so.2`), so every system library is reachable; without imports the executable stays static.
* `kcs lib.kc -c` writes an ELF object you can link with `gcc`/`ld`; `-shared` writes `.so` / `.dll` / `.dylib`. Exported functions follow the C calling convention of the target (System V or Microsoft x64). Pass **pointers** to structs when calling C; struct values use a kcs-internal convention.
* `-l<name>` records a shared-library dependency.

## Unreachable code removal

`-fgc-functions` (default for executables) leaves out functions `main` cannot reach, together with the built-ins and strings only they used. Library code is pruned the same way, so importing a large package costs only what you call. Shared libraries, objects and flat/bare-metal images are never pruned (interrupt handlers are reached by hardware). `-fno-gc-functions` keeps everything, `-fgc-report` lists what was removed.
