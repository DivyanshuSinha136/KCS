#!/usr/bin/env python3
"""Generates the animated SVGs used by kcs.toml.md (banner, file anatomy, flag pipeline, profiles, dependency sources,
publish checklist, section icons).   Run:  python3 docs/assets/generate_pointer.py

Pure SMIL animation, no JavaScript, so GitHub renders every file inside <img>.  Output: docs/assets/pointer/.
"""
import os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "pointer")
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




def cell(x, y, w, h, c, top, bot=None, fill=0.13, fs=13):
    t = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{c}" fill-opacity="{fill}" stroke="{c}" stroke-opacity=".85"/>'
    t += f'<text x="{x+w/2}" y="{y+h/2+(4 if bot is None else -2)}" text-anchor="middle" font-size="{fs}" font-weight="700" class="m" style="fill:{FG}">{esc(top)}</text>'
    if bot:
        t += f'<text x="{x+w/2}" y="{y+h/2+13}" text-anchor="middle" font-size="10.5" class="m" style="fill:{MUTED}">{esc(bot)}</text>'
    return t


def arrow(x1, y1, x2, y2, c, dash=True, w=2.2):
    d = ' stroke-dasharray="7 5"' if dash else ''
    anim = '<animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.4s" repeatCount="indefinite"/>' if dash else ''
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    hx, hy = x2 - 9 * math.cos(a), y2 - 9 * math.sin(a)
    px, py = -math.sin(a) * 5, math.cos(a) * 5
    return (f'<path d="M{x1} {y1} L{hx:.1f} {hy:.1f}" stroke="{c}" stroke-width="{w}" fill="none"{d}>{anim}</path>'
            f'<path d="M{x2} {y2} L{hx+px:.1f} {hy+py:.1f} L{hx-px:.1f} {hy-py:.1f} Z" fill="{c}"/>')


def hero():
    W, H = 900, 300
    out = [card(W, H, 18), f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#glow)"/>']
    import random
    random.seed(7)
    for i in range(9):
        x, y = 40 + i * 98, 26 + (i % 3) * 8
        c = [BLUE, PURPLE, GREEN2, AMBER][i % 4]
        out.append(f'<g opacity=".34"><rect x="{x}" y="{y}" width="64" height="26" rx="7" fill="{c}" fill-opacity=".12" stroke="{c}"/><text x="{x+32}" y="{y+17}" text-anchor="middle" font-size="12" class="m" style="fill:{c}">0x{random.randint(0x1000,0xFFFF):04x}</text>'
                   f'<animate attributeName="opacity" values=".15;.55;.15" dur="{3+i%3}s" begin="{i*.3}s" repeatCount="indefinite"/></g>')
        y2 = 256 - (i % 3) * 8
        out.append(f'<g opacity=".34"><rect x="{x}" y="{y2}" width="64" height="26" rx="7" fill="{c}" fill-opacity=".12" stroke="{c}"/><text x="{x+32}" y="{y2+17}" text-anchor="middle" font-size="12" class="m" style="fill:{c}">*p</text></g>')
    out.append(f'<rect x="200" y="62" width="500" height="176" rx="18" fill="{BG}" fill-opacity=".94" stroke="{BORDER}"/>')
    out.append(f'<text x="450" y="96" text-anchor="middle" font-size="12" class="m" letter-spacing="3.5" style="fill:{GREEN}">KINGCOBRA · ADDRESSES, EXPLAINED</text>')
    out.append(f'<text x="450" y="146" text-anchor="middle" font-size="40" font-weight="800">Pointers</text>')
    out.append(f'<text x="450" y="174" text-anchor="middle" font-size="13.5" style="fill:{MUTED}">define · follow · move · cast · free</text>')
    out.append(cell(300, 190, 90, 34, BLUE, "p"))
    out.append(arrow(392, 207, 470, 207, GREEN2))
    out.append(cell(472, 190, 128, 34, GREEN2, "x = 42"))
    defs = (f'<radialGradient id="glow" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="{BLUE}" stop-opacity=".15"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>')
    write("hero.svg", svg(W, H, "KingCobra pointers", "Animated banner: a pointer p with a dashed arrow to the value x, behind the title Pointers.", "\n".join(out), defs))


def anatomy():
    W, H = 900, 330
    out = [card(W, H), label(W, "DECLARATION", "Stars come first, array sizes come last")]
    parts = [("var", PURPLE, 30, 60), ("p", BLUE, 100, 40), (":", MUTED, 148, 20), ("*", AMBER, 176, 30), ("int", GREEN2, 214, 56), ("=", MUTED, 280, 24), ("&", AMBER, 314, 30), ("x", BLUE, 352, 32), (";", MUTED, 392, 18)]
    for t, c, x, w in parts:
        out.append(f'<text x="{x}" y="118" font-size="30" font-weight="700" class="m" style="fill:{c}">{esc(t)}</text>')
    notes = [(114, "name", BLUE, 40), (192, "pointer to …", AMBER, 80), (242, "element type", GREEN2, 150), (329, "address-of", AMBER, 80), (368, "a variable", BLUE, 40)]
    for x, t, c, y in [(120, "name", BLUE, 0), (192, "pointer to", AMBER, 1), (242, "element type", GREEN2, 2), (329, "address of", AMBER, 3)]:
        yy = 146 + y * 0
        out.append(f'<path d="M{x} 128 V{150+(y%2)*26}" stroke="{c}" stroke-width="2"/><circle cx="{x}" cy="128" r="3" fill="{c}"><animate attributeName="r" values="2;5;2" dur="2s" begin="{y*.4}s" repeatCount="indefinite"/></circle>'
                   f'<text x="{x}" y="{166+(y%2)*26}" text-anchor="middle" font-size="12" style="fill:{c}">{t}</text>')
    rows = [("*int", "pointer to int"), ("**int", "pointer to pointer to int"), ("*Node", "pointer to a struct"), ("*u8", "bytes; the same as string"), ("*void", "any address (no *p)"), ("*int[4]", "pointer to an array of 4"), ("fn(int) -> int", "function pointer")][:6]
    for i, (a, b) in enumerate(rows):
        x = 470 + (i % 2) * 210
        y = 70 + (i // 2) * 54 if i < 6 else 70 + 3 * 54
        if i == 6:
            x = 470
        out.append(f'<text x="{x}" y="{y+26}" font-size="13.5" font-weight="700" class="m" style="fill:{BLUE2}">{esc(a)}</text><text x="{x}" y="{y+44}" font-size="11" style="fill:{MUTED}">{esc(b)}</text>')
    out.append(f'<text x="30" y="296" font-size="12" class="m" style="fill:{MUTED}">sizeof(*T) is the register width: 8 bytes on x86-64 / riscv64, 4 on riscv32 · a local pointer starts as null</text>')
    write("anatomy.svg", svg(W, H, "Anatomy of a pointer declaration", "var p: *int = &x; with name, pointer, element type and address-of marked, plus a list of pointer types.", "\n".join(out)))


def indirection():
    W, H = 900, 270
    out = [card(W, H), label(W, "FOLLOWING POINTERS", "Each * follows one arrow; each & makes one")]
    xs = [40, 270, 500, 700]
    names = [("pp", "&p", BLUE2, "**int"), ("p", "&x", BLUE, "*int"), ("x", "42", GREEN2, "int")]
    for i, (n, v, c, t) in enumerate(names):
        x = [60, 330, 600][i]
        out.append(cell(x, 100, 200, 70, c, n + " = " + v, t, 0.14, 16))
    out.append(arrow(262, 135, 328, 135, BLUE2))
    out.append(arrow(532, 135, 598, 135, BLUE))
    out.append(f'<circle r="5" cy="135" fill="{AMBER}"><animate attributeName="cx" values="160;430;700" keyTimes="0;.5;1" dur="5s" repeatCount="indefinite"/></circle>')
    out.append(f'<text x="160" y="206" text-anchor="middle" font-size="12.5" class="m" style="fill:{BLUE2}">pp</text><text x="430" y="206" text-anchor="middle" font-size="12.5" class="m" style="fill:{BLUE}">*pp  =  p</text><text x="700" y="206" text-anchor="middle" font-size="12.5" class="m" style="fill:{GREEN2}">**pp  =  *p  =  x</text>')
    out.append(f'<text x="30" y="250" font-size="12" style="fill:{MUTED}">p->field and p.field are the same for a pointer to a struct; p[i] is *(p + i)</text>')
    write("indirection.svg", svg(W, H, "Following pointers", "pp points to p, p points to x; *pp is p and **pp is x.", "\n".join(out)))


def arith():
    W, H = 900, 320
    out = [card(W, H), label(W, "POINTER ARITHMETIC", "p + 1 moves one ELEMENT, not one byte")]
    # int array: 8-byte cells
    out.append(f'<text x="870" y="96" text-anchor="end" font-size="12.5" class="m" style="fill:{BLUE}">*int  (8 bytes per element)</text>')
    for i in range(5):
        out.append(cell(30 + i * 110, 108, 104, 40, BLUE, f"a[{i}]", f"+{i*8} bytes", 0.12))
    out.append(f'<g><path d="M82 100 L82 90" stroke="{AMBER}" stroke-width="2"/><polygon points="76,100 88,100 82,108" fill="{AMBER}"/><text x="82" y="84" text-anchor="middle" font-size="12" class="m" style="fill:{AMBER}">p</text>'
               f'<animateTransform attributeName="transform" type="translate" values="0 0;0 0;110 0;110 0;220 0;220 0;0 0" keyTimes="0;.15;.3;.45;.6;.8;1" dur="7s" repeatCount="indefinite"/></g>')
    out.append(f'<text x="870" y="184" text-anchor="end" font-size="12.5" class="m" style="fill:{GREEN2}">*u8  (1 byte per element)</text>')
    for i in range(12):
        out.append(cell(30 + i * 36, 196, 34, 34, GREEN2, f"{i}", None, 0.12, 11))
    out.append(f'<g><polygon points="41,190 53,190 47,196" fill="{AMBER}"/><text x="47" y="184" text-anchor="middle" font-size="12" class="m" style="fill:{AMBER}">b</text>'
               f'<animateTransform attributeName="transform" type="translate" values="0 0;36 0;72 0;108 0;0 0" keyTimes="0;.25;.5;.75;1" dur="5s" repeatCount="indefinite"/></g>')
    out.append(f'<text x="30" y="262" font-size="12.5" class="m" style="fill:{FG}">p + n · p - n · p - q (elements between) · p[i] · p++ · p += 2 · p &lt; q · p == null</text>')
    out.append(f'<text x="30" y="286" font-size="12" style="fill:{MUTED}">not allowed: p * 2, p + q, -p · there is no bounds check — a pointer does not know how long its array is</text>')
    write("arith.svg", svg(W, H, "Pointer arithmetic", "A pointer to int steps eight bytes per +1; a pointer to u8 steps one byte per +1.", "\n".join(out)))


def casts():
    W, H = 900, 350
    out = [card(W, H), label(W, "CASTS", "One 8-byte int, seen through three pointer types")]
    bytes_ = [8, 7, 6, 5, 4, 3, 2, 1]
    out.append(f'<text x="30" y="94" font-size="12" class="m" style="fill:{MUTED}">x = 0x0102030405060708   (little endian: the low byte is first)</text>')
    for i, b in enumerate(bytes_):
        out.append(cell(30 + i * 100, 106, 96, 38, GREEN2, f"0x{b:02X}", f"byte {i}", 0.12, 14))
    views = [("p as *u8", 8, 1, "b[i]", GREEN2, "1 byte"), ("p as *u16", 4, 2, "h[i]", BLUE, "2 bytes"), ("p as *u32", 2, 4, "w[i]", PURPLE, "4 bytes")]
    for k, (nm, cnt, step, ex, c, sz) in enumerate(views):
        y = 168 + k * 50
        out.append(f'<text x="30" y="{y+8}" font-size="12.5" class="m" font-weight="700" style="fill:{c}">{nm}</text>')
        for i in range(cnt):
            x = 160 + i * (100 * step) - (0 if True else 0)
            x = 30 + i * 100 * step
            if k >= 0:
                pass
        for i in range(cnt):
            x = 30 + i * 100 * step
            out.append(f'<rect x="{x+4}" y="{y+16}" width="{100*step-8}" height="18" rx="5" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-opacity=".8"/>'
                       f'<text x="{x+50*step}" y="{y+29}" text-anchor="middle" font-size="11" class="m" style="fill:{FG}">{ex.replace("i", str(i))} = {int("".join(f"{bytes_[j]:02x}" for j in range(i*step+step-1, i*step-1, -1)), 16)}</text>')
    out.append(f'<text x="30" y="332" font-size="12" style="fill:{MUTED}">`as` between pointers reinterprets the memory; between int and float it converts the value:  &amp;f as *u64  gives the bits,  f as int  gives 1</text>')
    write("casts.svg", svg(W, H, "Casting pointers", "The same eight bytes read through *u8, *u16 and *u32 views show different values; as reinterprets memory.", "\n".join(out)))


def heap():
    W, H = 900, 260
    out = [card(W, H), label(W, "HEAP LIFE CYCLE", "alloc → use → free; the bugs in between")]
    st = [("alloc(n)", "zeroed bytes", GREEN2), ("p[i] = …", "use it", BLUE), ("free(p)", "back to the heap", AMBER), ("quarantine", "kept for a while", PURPLE)]
    for i, (a, b, c) in enumerate(st):
        x = 30 + i * 215
        out.append(f'<rect x="{x}" y="92" width="190" height="64" rx="12" fill="{PANEL}" stroke="{c}" stroke-opacity=".85"/><text x="{x+95}" y="122" text-anchor="middle" font-size="14" font-weight="700" class="m" style="fill:{c}">{a}</text><text x="{x+95}" y="142" text-anchor="middle" font-size="11" style="fill:{MUTED}">{b}</text>')
        if i < 3:
            out.append(f'<path d="M{x+192} 124 h21" stroke="{DIM}" stroke-width="2"/>')
    out.append(f'<circle r="6" cy="124" fill="{GREEN2}"><animate attributeName="cx" values="125;340;555;770" keyTimes="0;.33;.66;1" dur="6s" repeatCount="indefinite"/></circle>')
    out.append(f'<text x="30" y="190" font-size="12.5" class="m" style="fill:{RED}">free(p) twice   → "double free", the program stops (exit status 70)</text>')
    out.append(f'<text x="30" y="212" font-size="12.5" class="m" style="fill:{RED}">free(&amp;local) → "free of a pointer that alloc did not return"</text>')
    out.append(f'<text x="30" y="234" font-size="12.5" class="m" style="fill:{AMBER}">*p after free → old data, not a crash (the block waits in quarantine) — still a bug</text>')
    write("heap.svg", svg(W, H, "Heap life cycle", "alloc returns zeroed memory, you use it, free returns it to a quarantine; double free and freeing a stack address are caught.", "\n".join(out)))


def icon(kind, c):
    if kind == "arrow":
        return (f'<circle cx="26" cy="48" r="9" fill="{c}"/><path d="M36 48 H64" stroke="{c}" stroke-width="4" stroke-linecap="round" stroke-dasharray="7 6"><animate attributeName="stroke-dashoffset" from="26" to="0" dur="1.2s" repeatCount="indefinite"/></path><path d="M62 38 L74 48 L62 58 Z" fill="{c}"/>')
    if kind == "target":
        return (f'<circle cx="48" cy="48" r="28" fill="none" stroke="{c}" stroke-width="3"/><circle cx="48" cy="48" r="16" fill="none" stroke="{c}" stroke-opacity=".7" stroke-width="3"/><circle cx="48" cy="48" r="6" fill="{c}"><animate attributeName="r" values="4;8;4" dur="2s" repeatCount="indefinite"/></circle>')
    if kind == "ruler":
        return f'<rect x="14" y="36" width="68" height="24" rx="5" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3"/>' + "".join(f'<path d="M{24+i*11} 36 v{10 if i%2==0 else 6}" stroke="{c}" stroke-width="2.5"/>' for i in range(6)) + f'<polygon points="42,24 54,24 48,34" fill="{AMBER}"><animateTransform attributeName="transform" type="translate" values="-22 0;22 0;-22 0" dur="3s" repeatCount="indefinite"/></polygon>'
    if kind == "swap":
        return (f'<path d="M20 36 H70 M58 24 L72 36 L58 48" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><path d="M76 60 H26 M38 48 L24 60 L38 72" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><animate attributeName="opacity" values="1;.35;1" dur="2s" repeatCount="indefinite"/></path>')
    if kind == "heap":
        return "".join(f'<rect x="{18+(i%3)*22}" y="{20+(i//3)*22}" width="18" height="18" rx="4" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="2.5"><animate attributeName="fill-opacity" values=".15;.9;.15" dur="3s" begin="{i*.4}s" repeatCount="indefinite"/></rect>' for i in range(9))
    if kind == "null":
        return (f'<circle cx="48" cy="48" r="26" fill="none" stroke="{c}" stroke-width="4"/><path d="M30 66 L66 30" stroke="{c}" stroke-width="4" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.8s" repeatCount="indefinite"/></path>')
    if kind == "func":
        return (f'<text x="48" y="62" text-anchor="middle" font-size="40" font-style="italic" font-weight="800" class="m" style="fill:{c}">f</text><path d="M20 70 H76" stroke="{c}" stroke-width="3" stroke-linecap="round" stroke-dasharray="6 5"><animate attributeName="stroke-dashoffset" from="22" to="0" dur="1.4s" repeatCount="indefinite"/></path>')
    if kind == "cast":
        return (f'<rect x="14" y="30" width="30" height="36" rx="6" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="3"/><rect x="52" y="30" width="30" height="36" rx="12" fill="none" stroke="{AMBER}" stroke-width="3"><animate attributeName="rx" values="12;4;12" dur="2.4s" repeatCount="indefinite"/></rect><path d="M44 48 H52" stroke="{FG}" stroke-width="3" stroke-linecap="round"/>')
    if kind == "warn":
        return (f'<path d="M48 16 L80 72 H16 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><path d="M48 36 V54" stroke="{c}" stroke-width="5" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path><circle cx="48" cy="63" r="3.2" fill="{c}"/>')
    if kind == "chain":
        return "".join(f'<rect x="{10+i*26}" y="38" width="22" height="20" rx="5" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="2.5"/>' for i in range(3)) + f'<path d="M32 48 H36 M58 48 H62" stroke="{AMBER}" stroke-width="3" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path>'
    raise KeyError(kind)


ICONS = [("arrow", BLUE), ("target", GREEN2), ("ruler", AMBER), ("swap", PURPLE), ("heap", TEAL), ("null", RED), ("func", ORANGE), ("cast", BLUE2), ("warn", RED), ("chain", GREEN2)]


def icons():
    for k, c in ICONS:
        body = (f'<rect x=".5" y=".5" width="95" height="95" rx="22" fill="{PANEL}" stroke="{BORDER}"/><rect x=".5" y=".5" width="95" height="95" rx="22" fill="{c}" opacity=".06"/>' + icon(k, c))
        write(f"icon-{k}.svg", svg(96, 96, f"{k} icon", f"Animated icon: {k}.", body))


if __name__ == "__main__":
    hero(); anatomy(); indirection(); arith(); casts(); heap(); icons()
