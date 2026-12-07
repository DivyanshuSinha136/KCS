#!/usr/bin/env python3
"""Generates the animated SVGs used by kcs.toml.md (banner, file anatomy, flag pipeline, profiles, dependency sources,
publish checklist, section icons).   Run:  python3 docs/assets/generate_riscv.py

Pure SMIL animation, no JavaScript, so GitHub renders every file inside <img>.  Output: docs/assets/riscv/.
"""
import os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "riscv")
os.makedirs(OUT, exist_ok=True)

BG, PANEL, BORDER = "#0d1117", "#161b22", "#30363d"
FG, MUTED, DIM = "#e6edf3", "#8b949e", "#6e7681"
GREEN, GREEN2, TEAL = "#3fb950", "#7ee787", "#2dd4bf"
AMBER, BLUE, BLUE2, RED, PURPLE, ORANGE = "#f0b429", "#58a6ff", "#a5d6ff", "#ff7b72", "#d2a8ff", "#f0883e"
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace'
SANS = '-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif'
CSS = f"text{{font-family:{SANS};fill:{FG}}}.m{{font-family:{MONO}}}.mut{{fill:{MUTED}}}"
SPLINE = 'calcMode="spline" keySplines=".4 0 .2 1"'


def svg(w, h, title, desc, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">\n'
            f'<title id="t">{esc(title)}</title>\n<desc id="d">{esc(desc)}</desc>\n<defs>{defs}</defs>\n<style>{CSS}</style>\n{body}\n</svg>\n')


def write(name, content):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print("wrote", name)


def card(w, h, r=16):
    return f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="{r}" fill="{BG}" stroke="{BORDER}"/>'


def label(w, text, sub):
    return (f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">{esc(text)}</text>'
            f'<text x="30" y="60" font-size="19" font-weight="700">{esc(sub)}</text>')



def box(x, y, w, h, c, title, sub=None, fs=13, op=1):
    t = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{PANEL}" stroke="{c}" stroke-opacity=".85"/>'
    ty = y + (h / 2 + 5 if sub is None else h / 2 - 2)
    t += f'<text x="{x+w/2}" y="{ty}" text-anchor="middle" font-size="{fs}" font-weight="700" class="m" style="fill:{c}">{esc(title)}</text>'
    if sub:
        t += f'<text x="{x+w/2}" y="{y+h/2+15}" text-anchor="middle" font-size="11" class="mut" style="fill:{MUTED}">{esc(sub)}</text>'
    return t


def hero():
    W, H = 900, 300
    out = [card(W, H, 18), f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#glow)"/>']
    regs = ["x0", "ra", "sp", "gp", "tp", "t0", "a0", "a1", "a2", "a7", "s0", "s1", "pc", "mepc", "mtvec", "mie"]
    for i, r in enumerate(regs * 2):
        x = 24 + (i % 8) * 108
        y = 30 + (i // 8) * 192 + (i % 3) * 8
        c = [BLUE, PURPLE, GREEN2, AMBER][i % 4]
        out.append(f'<g opacity=".28"><rect x="{x}" y="{y}" width="{len(r)*9+18}" height="24" rx="12" fill="{c}" fill-opacity=".12" stroke="{c}" stroke-opacity=".7"/>'
                   f'<text x="{x+9}" y="{y+16}" font-size="12" class="m" style="fill:{c}">{r}</text>'
                   f'<animate attributeName="opacity" values=".12;.5;.12" dur="{3+i%4}s" begin="{(i%7)*.4}s" repeatCount="indefinite"/></g>')
    out.append(f'<rect x="200" y="56" width="500" height="196" rx="18" fill="{BG}" fill-opacity=".93" stroke="{BORDER}"/>')
    out.append(f'<text x="450" y="98" text-anchor="middle" font-size="12" class="m" letter-spacing="3.5" style="fill:{GREEN}">KINGCOBRA · NO ASSEMBLER · NO LINKER</text>')
    out.append(f'<text x="450" y="150" text-anchor="middle" font-size="40" font-weight="800">RISC-V</text>')
    out.append(f'<text x="450" y="178" text-anchor="middle" font-size="13.5" style="fill:{MUTED}">bare metal · your own kernel · Linux userspace</text>')
    for i, (t, c) in enumerate([("rv32", BLUE), ("rv64", PURPLE), ("Linux", GREEN2)]):
        x = 336 + i * 90
        out.append(f'<rect x="{x}" y="198" width="76" height="24" rx="12" fill="{c}" fill-opacity=".15" stroke="{c}"/><text x="{x+38}" y="214.5" text-anchor="middle" font-size="12" class="m" style="fill:{c}">{t}</text>')
    out.append(f'<rect x="250" y="236" width="400" height="3" rx="1.5" fill="{BORDER}"/><rect x="250" y="236" width="90" height="3" rx="1.5" fill="url(#bar)"><animate attributeName="x" values="250;560;250" dur="4s" repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1"/></rect>')
    defs = (f'<radialGradient id="glow" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="{PURPLE}" stop-opacity=".16"/><stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="bar"><stop offset="0" stop-color="{GREEN}" stop-opacity="0"/><stop offset=".5" stop-color="{GREEN2}"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></linearGradient>')
    write("hero.svg", svg(W, H, "KingCobra on RISC-V", "Animated banner with floating register names behind the title RISC-V.", "\n".join(out), defs))


def targets():
    W, H = 900, 330
    out = [card(W, H), label(W, "PICK A TARGET", "Three RISC-V targets, three kinds of program")]
    rows = [("riscv32", "bare metal, RV32", "microcontrollers: ESP32-C3, GD32V, CH32V", "-march=rv32im[a][f]", ".bin  .hex  .elf", BLUE),
            ("riscv64-elf", "bare metal, RV64", "QEMU virt, boards, your own kernel", "-march=rv64im[a][d]", ".bin  .hex  .elf", PURPLE),
            ("riscv64", "Linux, RV64", "static ELF executable, no libc, raw syscalls", "default rv64gc", "run on Linux or qemu-user", GREEN2)]
    for i, (n, k, d, m, o, c) in enumerate(rows):
        y = 82 + i * 78
        out.append(f'<g><rect x="30" y="{y}" width="840" height="66" rx="14" fill="{PANEL}" stroke="{c}" stroke-opacity=".75"/>'
                   f'<rect x="30" y="{y}" width="6" height="66" rx="3" fill="{c}"><animate attributeName="opacity" values=".4;1;.4" dur="{3+i}s" repeatCount="indefinite"/></rect>'
                   f'<text x="56" y="{y+28}" font-size="17" font-weight="800" class="m" style="fill:{c}">{n}</text>'
                   f'<text x="56" y="{y+49}" font-size="12" style="fill:{MUTED}">{esc(k)}</text>'
                   f'<text x="270" y="{y+28}" font-size="13" style="fill:{FG}">{esc(d)}</text>'
                   f'<text x="270" y="{y+49}" font-size="12" class="m" style="fill:{MUTED}">{esc(m)}</text>'
                   f'<text x="860" y="{y+39}" text-anchor="end" font-size="12.5" class="m" style="fill:{c}">{esc(o)}</text></g>')
    write("targets.svg", svg(W, H, "The RISC-V targets", "riscv32 and riscv64-elf are bare metal, riscv64 is a Linux executable.", "\n".join(out)))


def memmap():
    W, H = 900, 410
    out = [card(W, H), label(W, "QEMU virt MEMORY MAP", "The addresses the helper library assumes")]
    segs = [(0x80000000, "RAM / image", "0x80000000", "code, .data, .bss, heap, stack", GREEN2, 70),
            (0x10000000, "UART 16550", "0x10000000", "mcu.kc: putc / puts", AMBER, 40),
            (0x0C000000, "PLIC", "0x0C000000", "external interrupts", PURPLE, 40),
            (0x02000000, "CLINT", "0x02000000", "mtime  mtimecmp (rv.kc)", BLUE, 40),
            (0x00100000, "test finisher", "0x00100000", "write 0x5555 = power off", RED, 40)]
    y = 84
    for i, (a, n, ad, d, c, h) in enumerate(segs):
        out.append(f'<g opacity="0"><rect x="60" y="{y}" width="330" height="{h}" rx="10" fill="{c}" fill-opacity=".13" stroke="{c}"/>'
                   f'<text x="80" y="{y+h/2+5}" font-size="14" font-weight="700" class="m" style="fill:{c}">{n}</text>'
                   f'<text x="420" y="{y+h/2+5}" font-size="13" class="m" style="fill:{FG}">{ad}</text>'
                   f'<text x="570" y="{y+h/2+5}" font-size="12.5" style="fill:{MUTED}">{esc(d)}</text>'
                   f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{.03+i*.1:.2f};{.12+i*.1:.2f};.93;1" dur="8s" repeatCount="indefinite"/></g>')
        y += h + 10
    out.append(f'<text x="30" y="394" font-size="11.5" style="fill:{MUTED}">other boards differ: change mcu_uart, clint_base, plic_base and mtime_hz (variables in mcu.kc / rv.kc), or -DKCS_UART for the built-ins</text>')
    write("memmap.svg", svg(W, H, "QEMU virt memory map", "RAM at 0x80000000, UART 0x10000000, PLIC 0x0C000000, CLINT 0x02000000, test finisher 0x100000.", "\n".join(out)))


def boot():
    W, H = 900, 250
    steps = [("reset", "pc = --base", DIM), ("sp", "--stack", GREEN2), (".data .bss", "only with --ram", AMBER), ("mtvec", "if trap_handler", PURPLE), ("main()", "or --entry", BLUE), ("wfi loop", "after return", RED)]
    out = [card(W, H), label(W, "BOOT SEQUENCE", "What runs before your main — all generated by kcs")]
    for i, (a, b, c) in enumerate(steps):
        x = 30 + i * 143
        out.append(f'<rect x="{x}" y="96" width="125" height="76" rx="12" fill="{PANEL}" stroke="{c}" stroke-opacity=".85"/>'
                   f'<text x="{x+62}" y="130" text-anchor="middle" font-size="14" font-weight="700" class="m" style="fill:{c}">{esc(a)}</text>'
                   f'<text x="{x+62}" y="152" text-anchor="middle" font-size="11" style="fill:{MUTED}">{esc(b)}</text>')
        if i < 5:
            out.append(f'<path d="M{x+127} 134 h14" stroke="{DIM}" stroke-width="2"/>')
    out.append(f'<circle r="6" cy="134" fill="{GREEN2}"><animate attributeName="cx" values="92;808" dur="5s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;1;0" keyTimes="0;.9;1" dur="5s" repeatCount="indefinite"/></circle>')
    out.append(f'<text x="30" y="212" font-size="12" style="fill:{MUTED}">no other hart is parked: run one hart (QEMU -smp 1) — and there is no sret, so the kernel runs in machine mode</text>')
    write("boot.svg", svg(W, H, "Bare-metal boot sequence", "reset, stack pointer, optional .data copy and .bss clear, optional mtvec, main, wfi loop.", "\n".join(out)))


def traps():
    W, H = 900, 270
    out = [card(W, H), label(W, "TRAPS", "An interrupt enters trap_handler; mret resumes")]
    nodes = [(40, "main loop", BLUE), (250, "timer fires", AMBER), (460, "trap_handler", PURPLE), (670, "back to main", GREEN2)]
    for i, (x, t, c) in enumerate(nodes):
        out.append(f'<rect x="{x}" y="96" width="170" height="62" rx="12" fill="{PANEL}" stroke="{c}"/><text x="{x+85}" y="132" text-anchor="middle" font-size="14" font-weight="700" class="m" style="fill:{c}">{t}</text>')
        if i < 3:
            out.append(f'<path d="M{x+172} 127 h36" stroke="{DIM}" stroke-width="2"/><path d="M{x+203} 121 l6 6 l-6 6" fill="none" stroke="{DIM}" stroke-width="2"/>')
    out.append(f'<circle r="6" cy="127" fill="{AMBER}"><animate attributeName="cx" values="120;335;545;755" keyTimes="0;.33;.66;1" dur="6s" repeatCount="indefinite"/></circle>')
    out.append(f'<text x="30" y="200" font-size="12.5" class="m" style="fill:{FG}">trap_cause()  trap_is_interrupt(c)  trap_code(c)  timer_after(n)  trap_return_next()</text>')
    out.append(f'<text x="30" y="224" font-size="12" style="fill:{MUTED}">all registers are saved and restored for you; trap_handler is written into mtvec by the boot code</text>')
    write("traps.svg", svg(W, H, "Interrupt flow", "main loop, timer interrupt, trap_handler, return to main.", "\n".join(out)))


def ramsplit():
    W, H = 900, 270
    out = [card(W, H), label(W, "FLASH + RAM", "--base / --ram: .data copied from flash, .bss cleared")]
    out.append(box(60, 90, 300, 110, BLUE, "FLASH  --base 0x08000000", "code · constants · .data image"))
    out.append(box(540, 90, 300, 110, GREEN2, "RAM  --ram 0x20000000", ".data · .bss · heap · stack"))
    out.append(f'<path d="M362 130 H538" stroke="{AMBER}" stroke-width="3" stroke-dasharray="8 6"><animate attributeName="stroke-dashoffset" from="28" to="0" dur="1.2s" repeatCount="indefinite"/></path>'
               f'<text x="450" y="120" text-anchor="middle" font-size="12" class="m" style="fill:{AMBER}">copy .data</text>'
               f'<path d="M362 170 H538" stroke="{DIM}" stroke-width="2"/><text x="450" y="190" text-anchor="middle" font-size="12" class="m" style="fill:{MUTED}">zero .bss</text>')
    out.append(f'<text x="30" y="240" font-size="12" class="m" style="fill:{MUTED}">kcs prog.kc --target=riscv32 --base 0x08000000 --ram 0x20000000 --ram-size 0x8000 -o prog.hex</text>')
    write("ramsplit.svg", svg(W, H, "Flash and RAM split", "Code in flash; with --ram the boot code copies .data to RAM and clears .bss; the stack is placed at the top of RAM.", "\n".join(out)))


def icon(kind, c):
    if kind == "chip":
        return (f'<rect x="26" y="26" width="44" height="44" rx="6" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3"/>'
                + "".join(f'<path d="M{34+i*14} 26 v-10 M{34+i*14} 70 v10 M26 {34+i*14} h-10 M70 {34+i*14} h10" stroke="{c}" stroke-width="3" stroke-linecap="round"/>' for i in range(3))
                + f'<rect x="38" y="38" width="20" height="20" rx="3" fill="{c}"><animate attributeName="opacity" values=".3;1;.3" dur="2s" repeatCount="indefinite"/></rect>')
    if kind == "boot":
        return (f'<path d="M48 18 V50" stroke="{c}" stroke-width="5" stroke-linecap="round"/><path d="M30 34 a26 26 0 1 0 36 0" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round"><animate attributeName="opacity" values="1;.4;1" dur="2s" repeatCount="indefinite"/></path>')
    if kind == "memory":
        return "".join(f'<rect x="22" y="{22+i*17}" width="52" height="13" rx="3" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="2.5"><animate attributeName="fill-opacity" values=".15;.8;.15" dur="2.4s" begin="{i*.5}s" repeatCount="indefinite"/></rect>' for i in range(4))
    if kind == "trap":
        return (f'<path d="M54 14 L30 52 H46 L40 82 L68 40 H52 Z" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="3" stroke-linejoin="round"><animate attributeName="opacity" values="1;.35;1" dur="1.6s" repeatCount="indefinite"/></path>')
    if kind == "uart":
        return (f'<path d="M16 48 H34 L40 28 L50 68 L58 40 L64 48 H80" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="120" stroke-dashoffset="120"><animate attributeName="stroke-dashoffset" values="120;0;0;120" keyTimes="0;.5;.85;1" dur="3s" repeatCount="indefinite"/></path>')
    if kind == "penguin":
        return (f'<ellipse cx="48" cy="52" rx="20" ry="26" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="3"/><circle cx="41" cy="40" r="3.5" fill="{c}"/><circle cx="55" cy="40" r="3.5" fill="{c}"/><path d="M42 48 L48 55 L54 48 Z" fill="{AMBER}"/>'
                f'<path d="M28 56 q-8 6 -2 16 M68 56 q8 6 2 16" fill="none" stroke="{c}" stroke-width="3" stroke-linecap="round"><animateTransform attributeName="transform" type="rotate" values="-6 48 56;6 48 56;-6 48 56" dur="2s" repeatCount="indefinite"/></path>')
    if kind == "kernel":
        return (f'<circle cx="48" cy="48" r="12" fill="{c}"/><circle cx="48" cy="48" r="26" fill="none" stroke="{c}" stroke-width="3" stroke-dasharray="6 5"><animateTransform attributeName="transform" type="rotate" from="0 48 48" to="360 48 48" dur="10s" repeatCount="indefinite"/></circle>'
                f'<circle cx="48" cy="48" r="36" fill="none" stroke="{c}" stroke-opacity=".4" stroke-width="2"/>')
    if kind == "flash":
        return (f'<path d="M20 30 H76 V70 H20 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3"/><path d="M30 30 V20 M42 30 V20 M54 30 V20 M66 30 V20" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
                f'<rect x="28" y="44" width="40" height="8" rx="2" fill="{c}"><animate attributeName="width" values="6;40;6" dur="2.6s" repeatCount="indefinite"/></rect>')
    if kind == "warn":
        return (f'<path d="M48 16 L80 72 H16 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><path d="M48 36 V54" stroke="{c}" stroke-width="5" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path><circle cx="48" cy="63" r="3.2" fill="{c}"/>')
    raise KeyError(kind)


ICONS = [("chip", BLUE), ("boot", GREEN2), ("memory", AMBER), ("trap", PURPLE), ("uart", TEAL), ("penguin", GREEN2), ("kernel", ORANGE), ("flash", BLUE2), ("warn", RED)]


def icons():
    for k, c in ICONS:
        body = (f'<rect x=".5" y=".5" width="95" height="95" rx="22" fill="{PANEL}" stroke="{BORDER}"/><rect x=".5" y=".5" width="95" height="95" rx="22" fill="{c}" opacity=".06"/>' + icon(k, c))
        write(f"icon-{k}.svg", svg(96, 96, f"{k} icon", f"Animated icon: {k}.", body))


if __name__ == "__main__":
    hero(); targets(); memmap(); boot(); traps(); ramsplit(); icons()
