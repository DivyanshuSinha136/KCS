#!/usr/bin/env python3
"""Generates the animated SVGs used by kcs.toml.md (banner, file anatomy, flag pipeline, profiles, dependency sources,
publish checklist, section icons).   Run:  python3 docs/assets/generate_struct.py

Pure SMIL animation, no JavaScript, so GitHub renders every file inside <img>.  Output: docs/assets/struct/.
"""
import os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "struct")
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



def bytes_row(x0, y, spans, total, cw, c_pad=DIM):
    """spans: list of (offset, size, label, colour); the rest is padding."""
    out = []
    used = [None] * total
    for off, sz, lab, c in spans:
        for i in range(off, off + sz):
            used[i] = (lab, c)
    for i in range(total):
        x = x0 + i * cw
        if used[i] is None:
            out.append(f'<rect x="{x}" y="{y}" width="{cw-2}" height="34" rx="4" fill="none" stroke="{c_pad}" stroke-dasharray="3 3"/>')
        else:
            out.append(f'<rect x="{x}" y="{y}" width="{cw-2}" height="34" rx="4" fill="{used[i][1]}" fill-opacity=".2" stroke="{used[i][1]}" stroke-opacity=".8"/>')
        out.append(f'<text x="{x+cw/2-1}" y="{y+48}" text-anchor="middle" font-size="9" class="m" style="fill:{DIM}">{i}</text>')
    for off, sz, lab, c in spans:
        out.append(f'<text x="{x0+off*cw+sz*cw/2-1}" y="{y+21}" text-anchor="middle" font-size="12" font-weight="700" class="m" style="fill:{c}">{esc(lab)}</text>')
    return "\n".join(out)


def hero():
    W, H = 900, 300
    out = [card(W, H, 18), f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#glow)"/>']
    names = ["x: int", "name: string", "y: float", "ok: bool", "n: int", "tags: int[3]", "next: *Node", "id: u32"]
    for i in range(10):
        t = names[i % len(names)]
        c = [BLUE, PURPLE, GREEN2, AMBER][i % 4]
        x = 28 + i * 87
        for yy in (30 + (i % 3) * 8, 250 - (i % 3) * 8):
            out.append(f'<g opacity=".3"><rect x="{x}" y="{yy}" width="{len(t)*7+16}" height="24" rx="6" fill="{c}" fill-opacity=".12" stroke="{c}"/><text x="{x+8}" y="{yy+16}" font-size="11.5" class="m" style="fill:{c}">{esc(t)}</text>'
                       f'<animate attributeName="opacity" values=".12;.5;.12" dur="{3+i%4}s" begin="{i*.3}s" repeatCount="indefinite"/></g>')
    out.append(f'<rect x="200" y="62" width="500" height="176" rx="18" fill="{BG}" fill-opacity=".94" stroke="{BORDER}"/>')
    out.append(f'<text x="450" y="96" text-anchor="middle" font-size="12" class="m" letter-spacing="3.5" style="fill:{GREEN}">KINGCOBRA · DATA THAT BELONGS TOGETHER</text>')
    out.append(f'<text x="450" y="146" text-anchor="middle" font-size="40" font-weight="800">Structures</text>')
    out.append(f'<text x="450" y="174" text-anchor="middle" font-size="13.5" style="fill:{MUTED}">fields · layout · copies · methods · unions</text>')
    for i, (t, c) in enumerate([("x", BLUE), ("y", GREEN2), ("name", PURPLE), ("ok", AMBER)]):
        x = 285 + i * 83
        out.append(f'<rect x="{x}" y="192" width="72" height="34" rx="8" fill="{c}" fill-opacity=".16" stroke="{c}"><animate attributeName="fill-opacity" values=".1;.4;.1" dur="3.2s" begin="{i*.5}s" repeatCount="indefinite"/></rect><text x="{x+36}" y="214" text-anchor="middle" font-size="13" font-weight="700" class="m" style="fill:{FG}">{t}</text>')
    defs = (f'<radialGradient id="glow" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="{GREEN}" stop-opacity=".15"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>')
    write("hero.svg", svg(W, H, "KingCobra structures", "Animated banner: struct field chips glow in turn behind the title Structures.", "\n".join(out), defs))


def layout():
    W, H = 900, 330
    out = [card(W, H), label(W, "IN MEMORY", "A struct is its fields laid side by side")]
    out.append(f'<text x="30" y="96" font-size="13" class="m" style="fill:{FG}">struct Point {{ x: int, y: int }}      sizeof = 16</text>')
    out.append(bytes_row(30, 110, [(0, 8, "x", BLUE), (8, 8, "y", GREEN2)], 16, 52))
    out.append(f'<text x="30" y="196" font-size="13" class="m" style="fill:{FG}">struct User {{ name: string, age: int, ok: bool }}      sizeof = 24</text>')
    out.append(bytes_row(30, 210, [(0, 8, "name", PURPLE), (8, 8, "age", BLUE), (16, 1, "ok", AMBER)], 24, 34))
    out.append(f'<rect x="30" y="204" width="52" height="46" rx="6" fill="none" stroke="{AMBER}" stroke-width="2"><animate attributeName="x" values="30;98;166;30" keyTimes="0;.4;.8;1" dur="6s" repeatCount="indefinite" calcMode="discrete"/><animate attributeName="width" values="274;274;34;274" keyTimes="0;.4;.8;1" dur="6s" repeatCount="indefinite" calcMode="discrete"/></rect>')
    out.append(f'<text x="30" y="296" font-size="12" style="fill:{MUTED}">fields follow each other in declaration order; a dashed cell is padding. p.y lives at offsetof(Point, y) = 8 bytes after p</text>')
    write("layout.svg", svg(W, H, "Struct memory layout", "Point is two 8-byte ints back to back; User is a pointer, an int and a bool with padding after the bool.", "\n".join(out)))


def padding():
    W, H = 900, 400
    out = [card(W, H), label(W, "PADDING AND ALIGNMENT", "The same fields, three layouts")]
    a = [(0, 1, "a", BLUE), (8, 8, "b  (int)", PURPLE), (16, 1, "c", AMBER), (18, 2, "d", GREEN2), (20, 1, "e", TEAL)]
    out.append(f'<text x="30" y="92" font-size="12.5" class="m" style="fill:{FG}">{{ a: u8, b: int, c: u8, d: u16, e: u8 }}   sizeof = 24, 12 bytes wasted</text>')
    out.append(bytes_row(30, 102, a, 24, 34))
    b = [(0, 8, "b  (int)", PURPLE), (8, 2, "d", GREEN2), (10, 1, "a", BLUE), (11, 1, "c", AMBER), (12, 1, "e", TEAL)]
    out.append(f'<text x="30" y="188" font-size="12.5" class="m" style="fill:{FG}">{{ b: int, d: u16, a: u8, c: u8, e: u8 }}   sizeof = 16 — big fields first</text>')
    out.append(bytes_row(30, 198, b, 16, 34))
    c = [(0, 1, "a", BLUE), (1, 4, "b", PURPLE), (5, 2, "c", GREEN2)]
    out.append(f'<text x="30" y="284" font-size="12.5" class="m" style="fill:{FG}">packed struct {{ a: u8, b: u32, c: u16 }}   sizeof = 7 — no padding, alignment 1</text>')
    out.append(bytes_row(30, 294, c, 7, 34))
    out.append(f'<text x="30" y="370" font-size="12" style="fill:{MUTED}">every field starts at a multiple of its own size; the struct\'s size is rounded up to its largest field. use alignof / offsetof / sizeof to check</text>')
    write("padding.svg", svg(W, H, "Struct padding", "A mixed struct takes 24 bytes, the same fields sorted by size take 16, and packed takes 7.", "\n".join(out)))


def copyptr():
    W, H = 900, 300
    out = [card(W, H), label(W, "COPY OR SHARE", "Assignment copies a struct; a pointer shares it")]
    out.append(f'<text x="30" y="96" font-size="12.5" class="m" style="fill:{BLUE}">var b = a;      b.x = 9;</text>')
    out.append(cell(40, 108, 150, 50, BLUE, "a { x: 1 }", "its own storage"))
    out.append(cell(230, 108, 150, 50, GREEN2, "b { x: 9 }", "a separate copy"))
    out.append(f'<path d="M192 133 H228" stroke="{AMBER}" stroke-width="2.5" stroke-dasharray="6 4"><animate attributeName="stroke-dashoffset" from="20" to="0" dur="1.3s" repeatCount="indefinite"/></path><text x="210" y="124" text-anchor="middle" font-size="10" class="m" style="fill:{AMBER}">copy</text>')
    out.append(f'<text x="480" y="96" font-size="12.5" class="m" style="fill:{PURPLE}">let p = &amp;a;      p.x = 9;</text>')
    out.append(cell(480, 108, 110, 50, PURPLE, "p", "*Point"))
    out.append(cell(690, 108, 170, 50, BLUE, "a { x: 9 }", "the same struct"))
    out.append(f'<path d="M592 133 H686" stroke="{PURPLE}" stroke-width="2.5" stroke-dasharray="7 5"><animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.3s" repeatCount="indefinite"/></path><polygon points="688,133 678,127 678,139" fill="{PURPLE}"/>')
    rows = [("pass to a function", "f(p)  copies the whole struct", "f(&p)  hands over the address"), ("return from a function", "returns a copy", "—"), ("array / struct field", "copied along with the struct", "—")]
    out.append(f'<text x="30" y="200" font-size="12" style="fill:{MUTED}">by value (copy)</text><text x="480" y="200" font-size="12" style="fill:{MUTED}">by pointer (share)</text>')
    out.append(f'<text x="30" y="224" font-size="12.5" class="m" style="fill:{FG}">f(a)  ·  return a  ·  var b = a</text><text x="480" y="224" font-size="12.5" class="m" style="fill:{FG}">f(&amp;a)  ·  self in a method</text>')
    out.append(f'<text x="30" y="266" font-size="12" style="fill:{MUTED}">arrays inside a struct are copied with it · big structs: pass a pointer</text>')
    write("copyptr.svg", svg(W, H, "Copy or share", "Assigning a struct copies it; taking its address shares it.", "\n".join(out)))


def methods():
    W, H = 900, 270
    out = [card(W, H), label(W, "METHODS", "impl adds functions; self is a pointer")]
    out.append(cell(40, 96, 250, 64, BLUE, "p.shift(10, 10)", "method call on a variable"))
    out.append(f'<path d="M292 128 H388" stroke="{AMBER}" stroke-width="2.5" stroke-dasharray="7 5"><animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.3s" repeatCount="indefinite"/></path><polygon points="390,128 380,122 380,134" fill="{AMBER}"/><text x="340" y="118" text-anchor="middle" font-size="10.5" class="m" style="fill:{AMBER}">&amp;p</text>')
    out.append(cell(392, 96, 250, 64, PURPLE, "fn shift(self, dx, dy)", "self == &p, so self.x += dx writes p"))
    out.append(f'<path d="M644 128 H700" stroke="{GREEN2}" stroke-width="2.5"/>')
    out.append(cell(702, 96, 160, 64, GREEN2, "p { 13, 14 }", "changed"))
    out.append(f'<text x="30" y="204" font-size="12.5" class="m" style="fill:{FG}">Point.origin()  ·  no self: called on the type</text>')
    out.append(f'<text x="30" y="228" font-size="12" style="fill:{MUTED}">the receiver must be a variable, a field or an element (an lvalue): P.mk(2).len2() is rejected — store the value first</text>')
    write("methods.svg", svg(W, H, "Methods", "p.shift(10,10) passes the address of p as self, so the method changes p.", "\n".join(out)))


def union():
    W, H = 900, 270
    out = [card(W, H), label(W, "union", "Fields share the same bytes")]
    out.append(f'<text x="30" y="92" font-size="12.5" class="m" style="fill:{FG}">union Word {{ whole: u32, half: u16[2], bytes: u8[4] }}      w.whole = 0x11223344</text>')
    vals = [0x44, 0x33, 0x22, 0x11]
    for i, v in enumerate(vals):
        out.append(cell(30 + i * 110, 104, 104, 40, GREEN2, f"0x{v:02X}", f"byte {i}", 0.14, 14))
    out.append(f'<rect x="30" y="152" width="436" height="26" rx="6" fill="{BLUE}" fill-opacity=".16" stroke="{BLUE}"/><text x="248" y="170" text-anchor="middle" font-size="12" class="m" style="fill:{FG}">whole = 0x11223344</text>')
    out.append(f'<rect x="30" y="184" width="216" height="26" rx="6" fill="{PURPLE}" fill-opacity=".16" stroke="{PURPLE}"/><text x="138" y="202" text-anchor="middle" font-size="12" class="m" style="fill:{FG}">half[0] = 0x3344</text>')
    out.append(f'<rect x="250" y="184" width="216" height="26" rx="6" fill="{PURPLE}" fill-opacity=".16" stroke="{PURPLE}"/><text x="358" y="202" text-anchor="middle" font-size="12" class="m" style="fill:{FG}">half[1] = 0x1122</text>')
    out.append(f'<rect x="30" y="104" width="104" height="40" rx="8" fill="none" stroke="{AMBER}" stroke-width="2.5"><animate attributeName="x" values="30;140;250;360;30" dur="6s" repeatCount="indefinite" calcMode="discrete"/></rect>')
    out.append(f'<text x="500" y="124" font-size="12" style="fill:{MUTED}">the size is the largest member (4)</text><text x="500" y="146" font-size="12" style="fill:{MUTED}">the CPU is little-endian: low byte first</text><text x="500" y="168" font-size="12" style="fill:{MUTED}">nothing records which field is valid —</text><text x="500" y="190" font-size="12" style="fill:{MUTED}">keep a tag field next to the union</text>')
    write("union.svg", svg(W, H, "Union overlay", "A u32, two u16 and four u8 share the same four bytes of a union.", "\n".join(out)))


def icon(kind, c):
    if kind == "struct":
        return "".join(f'<rect x="20" y="{22+i*20}" width="56" height="16" rx="4" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="2.5"><animate attributeName="fill-opacity" values=".15;.8;.15" dur="3s" begin="{i*.5}s" repeatCount="indefinite"/></rect>' for i in range(3))
    if kind == "layout":
        return "".join(f'<rect x="{14+i*17}" y="38" width="15" height="20" rx="3" fill="{c if i%4<3 else BG}" fill-opacity=".25" stroke="{c}" stroke-width="2" {"stroke-dasharray=%s3 3%s" % (chr(34), chr(34)) if i%4==3 else ""}/>' for i in range(4)) + f'<path d="M14 68 H80" stroke="{AMBER}" stroke-width="3" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="2s" repeatCount="indefinite"/></path>'
    if kind == "copy":
        return (f'<rect x="14" y="20" width="36" height="42" rx="6" fill="none" stroke="{c}" stroke-width="3"/><rect x="38" y="36" width="36" height="42" rx="6" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="3"><animateTransform attributeName="transform" type="translate" values="0 0;6 6;0 0" dur="2s" repeatCount="indefinite"/></rect>')
    if kind == "method":
        return (f'<text x="48" y="60" text-anchor="middle" font-size="34" font-weight="800" class="m" style="fill:{c}">.f()</text><path d="M20 72 H76" stroke="{c}" stroke-width="3" stroke-linecap="round" stroke-dasharray="6 5"><animate attributeName="stroke-dashoffset" from="22" to="0" dur="1.4s" repeatCount="indefinite"/></path>')
    if kind == "union":
        return (f'<rect x="14" y="26" width="68" height="18" rx="4" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="2.5"/><rect x="14" y="52" width="32" height="18" rx="4" fill="{AMBER}" fill-opacity=".2" stroke="{AMBER}" stroke-width="2.5"/><rect x="50" y="52" width="32" height="18" rx="4" fill="{AMBER}" fill-opacity=".2" stroke="{AMBER}" stroke-width="2.5"><animate attributeName="fill-opacity" values=".2;.8;.2" dur="2.4s" repeatCount="indefinite"/></rect>')
    if kind == "nest":
        return (f'<rect x="14" y="16" width="68" height="64" rx="8" fill="none" stroke="{c}" stroke-width="3"/><rect x="26" y="30" width="44" height="38" rx="6" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-width="2.5"/><rect x="36" y="42" width="24" height="14" rx="3" fill="{c}"><animate attributeName="opacity" values=".4;1;.4" dur="2s" repeatCount="indefinite"/></rect>')
    if kind == "generic":
        return (f'<text x="48" y="62" text-anchor="middle" font-size="40" font-weight="800" class="m" style="fill:{c}">&lt;T&gt;</text><path d="M20 72 H76" stroke="{c}" stroke-opacity=".5" stroke-width="3" stroke-linecap="round"/>')
    if kind == "list":
        return "".join(f'<rect x="{10+i*28}" y="38" width="22" height="20" rx="5" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="2.5"/>' for i in range(3)) + f'<path d="M32 48 H38 M60 48 H66" stroke="{AMBER}" stroke-width="3" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path>'
    if kind == "warn":
        return (f'<path d="M48 16 L80 72 H16 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><path d="M48 36 V54" stroke="{c}" stroke-width="5" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path><circle cx="48" cy="63" r="3.2" fill="{c}"/>')
    if kind == "enum":
        return f'<circle cx="26" cy="30" r="7" fill="{c}"/><circle cx="26" cy="50" r="7" fill="{c}" fill-opacity=".6"/><circle cx="26" cy="70" r="7" fill="{c}" fill-opacity=".3"/>' + "".join(f'<path d="M42 {30+i*20} H78" stroke="{c}" stroke-width="3" stroke-linecap="round"><animate attributeName="opacity" values=".3;1;.3" dur="2.4s" begin="{i*.5}s" repeatCount="indefinite"/></path>' for i in range(3))
    raise KeyError(kind)


ICONS = [("struct", BLUE), ("layout", AMBER), ("copy", GREEN2), ("method", PURPLE), ("union", TEAL), ("nest", ORANGE), ("generic", BLUE2), ("list", GREEN2), ("warn", RED), ("enum", PURPLE)]


def icons():
    for k, c in ICONS:
        body = (f'<rect x=".5" y=".5" width="95" height="95" rx="22" fill="{PANEL}" stroke="{BORDER}"/><rect x=".5" y=".5" width="95" height="95" rx="22" fill="{c}" opacity=".06"/>' + icon(k, c))
        write(f"icon-{k}.svg", svg(96, 96, f"{k} icon", f"Animated icon: {k}.", body))


if __name__ == "__main__":
    hero(); layout(); padding(); copyptr(); methods(); union(); icons()
