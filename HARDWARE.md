<p align="center">
  <a href="README.md">README</a> ·
  <a href="CLI.md">CLI</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="GRAMMAR.md">Grammar</a>
</p>

# Hardware control (x86-64)

> Compiled with `kcs` 2.10.2. User-mode instructions (cpuid, rdtsc, bit operations, string moves, atomics) were run natively. **Privileged** instructions (`lgdt`, `wrmsr`, control registers, interrupt handlers) were run **only inside a CPU emulator**; nothing was run on physical hardware. Try it in QEMU first.

## What runs where

User-mode intrinsics work in any x86-64 program. Privileged ones need ring 0: a `--target=flat` kernel, a boot loader or an emulator.

<!-- sync: examples/tutorial/19_hardware.kc -->
```rust
// x86-64 hardware intrinsics that run in user mode (privileged ones such as lgdt or wrmsr need ring 0)
fn main() -> int {
    var regs: u32[4];
    let top = cpuid(0, 0, &regs[0]);                  // highest basic leaf; eax, ebx, ecx, edx go to regs
    println("cpuid works:", top > 0, "vendor id is 12 bytes:", regs[1] != 0);

    let t1 = rdtsc();
    let t2 = rdtsc();
    println("time stamp counter advances:", t2 >= t1);

    println("popcnt(0xF0F0):", popcnt(0xF0F0), " ctz(8):", ctz(8), " clz(1):", clz(1), " ctz(0):", ctz(0));
    println("rotl:", rotl(1, 63) < 0, " bswap(0x0102):", bswap(0x0102) >> 48);

    var a: u8[16];
    var b: u8[16];
    for (i in 0..16) { a[i] = i * 3; }
    rep_movsb(&b[0], &a[0], 16);
    rep_stosb(&a[0], 7, 8);
    println("rep movsb copy:", b[5], " rep stosb fill:", a[0], a[7], a[8]);

    var n = 5;
    let old = atomic_or(&n, 8);
    println("atomic_or old/new:", old, n);
    return 0;
}
```

## Intrinsics

| Group | Intrinsics |
|---|---|
| CPU identification | `cpuid(leaf[, sub[, out: *u32]])` (returns eax; `out` gets eax, ebx, ecx, edx), `rdtsc()`, `rdtscp([aux])`, `rdrand(p) -> bool`, `rdseed(p) -> bool`, `xgetbv(n)`, `rdpmc(n)` |
| MSRs and control registers | `rdmsr(n)`, `wrmsr(n, v)`, `read_cr0/2/3/4/8()`, `write_cr0/2/3/4/8(v)`, `read_flags()`, `write_flags(v)`, `read_rsp()` |
| Descriptor tables | `lgdt(p)`, `lidt(p)`, `sgdt(p)`, `sidt(p)`, `ltr(sel)`, `lldt(sel)` (`p` → 10 bytes: u16 limit, u64 base), `swapgs()` |
| Caches and memory | `lfence sfence mfence`, `clflush(p)`, `prefetch(p)`, `invlpg(p)`, `wbinvd()`, `monitor(p)`, `mwait()` |
| String and port I/O | `rep_movsb(dst, src, n)`, `rep_stosb(dst, byte, n)`, `insb/insw/insl`, `outsb/outsw/outsl` |
| Bits and atomics | `popcnt bswap ctz clz` (`ctz`/`clz` of 0 give 64), `rotl`, `rotr`, `atomic_or/and/xor(p, v)` (return the old value) |
| Raw code | `emit(0x0F, 0x05, ...)` inserts constant bytes |

## Interrupt handlers

A function named `isr_*` saves every general-purpose register, receives a pointer to the interrupt frame (`frame[0]` rip, `[1]` cs, `[2]` rflags, `[3]` rsp, `[4]` ss; writing `frame[0]` changes where `iretq` returns) and returns with `iretq`. `isr_err_*` is for exceptions that push an error code:

```rust
fn isr_err_pf(frame: *int, code: int) {      // page fault
    frame[0] = frame[0] + 2;                 // skip the faulting instruction
}
// idt_set(idt, 14, fnaddr(isr_err_pf));
```

SSE state is not saved: use no floating point inside a handler. Handlers always use the stock code generator, also under `-O1`. On RISC-V and AArch64 `isr_*` and `trap_handler` return with `mret` / `eret` instead.

## `lib/x86.kc` and `lib/hw.kc`

`import "x86.kc";` with `-I lib` (`as x86` keeps names apart): feature tests (`cpu_vendor cpu_brand cpu_has(CPU_AVX2)`), GDT/IDT/TSS, 8259 PIC, 8254 PIT, TSC calibration, 16550 serial, VGA text, PCI configuration space, CMOS clock, local and I/O APIC, 4-level paging, `fpu_sse_enable`. Tested against device **models**, not real devices.

`hw.kc` (Linux; x86-64, AArch64, RISC-V; no libc): sysfs and procfs readers, `hw_iopl`/`hw_ioperm`, `hw_map_phys`, I2C, SPI, GPIO (uAPI v2), serial ports with termios, RTC. Tested on procfs/sysfs and a pseudo-terminal; I2C, SPI and GPIO only on absent devices.

## `kcs cpu`

Prints vendor, brand, family/model, features and whether `-O1 -mavx2` and `-march=native` can run on this CPU.
