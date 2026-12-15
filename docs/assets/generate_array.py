#!/usr/bin/env python3
"""Generates the animated SVGs used by ARRAY.md (banner, memory layout, element sizes, initializers, grids, decay,
bounds, slices, icons).   Run:  python3 docs/assets/generate_array.py

Pure SMIL animation, no JavaScript, so GitHub renders every file inside <img>.  Output: docs/assets/cli/.
"""
import os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "array")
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



def cell(x, y, w, h, c, top, bot=None, fill=0.13, fs=13):
    t = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{c}" fill-opacity="{fill}" stroke="{c}" stroke-opacity=".85"/>'
    t += f'<text x="{x+w/2}" y="{y+h/2+(4 if bot is None else -2)}" text-anchor="middle" font-size="{fs}" font-weight="700" class="m" style="fill:{FG}">{esc(top)}</text>'
    if bot:
        t += f'<text x="{x+w/2}" y="{y+h/2+13}" text-anchor="middle" font-size="10.5" class="m" style="fill:{MUTED}">{esc(bot)}</text>'
    return t




def arrow(x1, y1, x2, y2, c, w=2.2):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    hx, hy = x2 - 9 * math.cos(a), y2 - 9 * math.sin(a)
    px, py = -math.sin(a) * 5, math.cos(a) * 5
    return (f'<path d="M{x1} {y1} L{hx:.1f} {hy:.1f}" stroke="{c}" stroke-width="{w}" fill="none" stroke-dasharray="7 5"><animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.4s" repeatCount="indefinite"/></path>'
            f'<path d="M{x2} {y2} L{hx+px:.1f} {hy+py:.1f} L{hx-px:.1f} {hy-py:.1f} Z" fill="{c}"/>')



def arrow(x1, y1, x2, y2, c, w=2.2):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    hx, hy = x2 - 9 * math.cos(a), y2 - 9 * math.sin(a)
    px, py = -math.sin(a) * 5, math.cos(a) * 5
    return (f'<path d="M{x1} {y1} L{hx:.1f} {hy:.1f}" stroke="{c}" stroke-width="{w}" fill="none" stroke-dasharray="7 5"><animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.4s" repeatCount="indefinite"/></path>'
            f'<path d="M{x2} {y2} L{hx+px:.1f} {hy+py:.1f} L{hx-px:.1f} {hy-py:.1f} Z" fill="{c}"/>')



def arrow(x1, y1, x2, y2, c, w=2.2):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    hx, hy = x2 - 9 * math.cos(a), y2 - 9 * math.sin(a)
    px, py = -math.sin(a) * 5, math.cos(a) * 5
    return (f'<path d="M{x1} {y1} L{hx:.1f} {hy:.1f}" stroke="{c}" stroke-width="{w}" fill="none" stroke-dasharray="7 5"><animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.4s" repeatCount="indefinite"/></path>'
            f'<path d="M{x2} {y2} L{hx+px:.1f} {hy+py:.1f} L{hx-px:.1f} {hy-py:.1f} Z" fill="{c}"/>')



def cells(x, y, n, w, h, c, labels=None, idx=True, fs=13, fill=.14, anim=True, dur=6):
    out = []
    for i in range(n):
        cx = x + i * w
        t = labels[i] if labels else str(i)
        out.append(f'<rect x="{cx}" y="{y}" width="{w-4}" height="{h}" rx="8" fill="{c}" fill-opacity="{fill}" stroke="{c}" stroke-opacity=".9">'
                   + (f'<animate attributeName="fill-opacity" values="{fill};.5;{fill};{fill}" keyTimes="0;.1;.2;1" dur="{dur}s" begin="{i*dur/max(n,1)/1.2:.2f}s" repeatCount="indefinite"/>' if anim else '') + '</rect>')
        out.append(f'<text x="{cx+(w-4)/2}" y="{y+h/2+5}" text-anchor="middle" font-size="{fs}" font-weight="700" class="m">{esc(str(t))}</text>')
        if idx:
            out.append(f'<text x="{cx+(w-4)/2}" y="{y+h+16}" text-anchor="middle" font-size="11" class="m" style="fill:{MUTED}">[{i}]</text>')
    return "".join(out)


def hero():
    W, H = 900, 300
    out = [card(W, H, 18), f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#g)"/>']
    vals = [3, 1, 4, 1, 5, 9, 2, 6]
    for i, v in enumerate(vals):
        x = 62 + i * 98
        c = [BLUE, PURPLE, GREEN2, AMBER][i % 4]
        for yy in (34, 232):
            out.append(f'<g opacity=".38"><rect x="{x}" y="{yy}" width="86" height="34" rx="9" fill="{c}" fill-opacity=".14" stroke="{c}"/><text x="{x+43}" y="{yy+22}" text-anchor="middle" font-size="14" font-weight="700" class="m" style="fill:{c}">{v}</text><animate attributeName="opacity" values=".15;.6;.15" dur="4s" begin="{i*.35}s" repeatCount="indefinite"/></g>')
    out.append(f'<rect x="150" y="68" width="600" height="164" rx="18" fill="{BG}" fill-opacity=".95" stroke="{BORDER}"/>')
    out.append(f'<text x="450" y="100" text-anchor="middle" font-size="12" class="m" letter-spacing="3.5" style="fill:{GREEN}">KINGCOBRA · FIXED-SIZE SEQUENCES</text>')
    out.append(f'<text x="450" y="148" text-anchor="middle" font-size="40" font-weight="800">Arrays</text>')
    out.append(f'<text x="450" y="176" text-anchor="middle" font-size="13.5" style="fill:{MUTED}">declare · index · pass · slice · multi-dimensional · memory</text>')
    out.append(f'<text x="450" y="212" text-anchor="middle" font-size="15" class="m" style="fill:{BLUE2}">var a: int[5] = [10, 20, 30, 40, 50];</text>')
    defs = f'<radialGradient id="g" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="{BLUE}" stop-opacity=".14"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>'
    write("hero.svg", svg(W, H, "KingCobra arrays", "Animated banner: a row of array cells lights up above and below the declaration of an int array.", "\n".join(out), defs))


def memory():
    W, H = 900, 330
    out = [card(W, H), label(W, "ONE BLOCK OF MEMORY", "var a: int[5] — five 8-byte cells, side by side")]
    x0 = 50
    for i in range(5):
        x = x0 + i * 160
        out.append(f'<rect x="{x}" y="100" width="152" height="64" rx="10" fill="{BLUE}" fill-opacity=".14" stroke="{BLUE}"><animate attributeName="fill-opacity" values=".12;.55;.12;.12" keyTimes="0;.08;.18;1" dur="7s" begin="{i*1.2:.1f}s" repeatCount="indefinite"/></rect>')
        out.append(f'<text x="{x+76}" y="140" text-anchor="middle" font-size="20" font-weight="800" class="m">{(i+1)*10}</text>')
        out.append(f'<text x="{x+76}" y="186" text-anchor="middle" font-size="13" class="m" style="fill:{BLUE2}">a[{i}]</text>')
        out.append(f'<text x="{x+76}" y="206" text-anchor="middle" font-size="11.5" class="m" style="fill:{MUTED}">base + {i*8}</text>')
    out.append(f'<path d="M50 224 H850" stroke="{BORDER}"/><path d="M50 218 V230 M850 218 V230" stroke="{BORDER}"/>')
    out.append(f'<text x="450" y="248" text-anchor="middle" font-size="14" font-weight="700" class="m" style="fill:{GREEN2}">sizeof(int[5]) = 5 × 8 = 40 bytes</text>')
    out.append(f'<text x="30" y="290" font-size="12.5" style="fill:{MUTED}">address of a[i] = address of a[0] + i × sizeof(element) · the size is part of the type · len(a) is 5, known at compile time</text>')
    out.append(f'<text x="30" y="312" font-size="12.5" style="fill:{MUTED}">measured: &amp;a[1] − &amp;a[0] = 8 bytes</text>')
    write("memory.svg", svg(W, H, "Array memory layout", "An int[5] is five consecutive 8-byte cells; element i sits at base plus 8 times i.", "\n".join(out)))


def sizes():
    W, H = 900, 344
    out = [card(W, H), label(W, "ELEMENT SIZES", "The element type decides the bytes per cell")]
    rows = [("u8 · bool", 1, BLUE2), ("u16", 2, TEAL), ("i32", 4, GREEN2), ("int · float · pointer", 8, AMBER)]
    for i, (n, b, c) in enumerate(rows):
        y = 88 + i * 50
        w = b * 60
        out.append(f'<text x="30" y="{y+22}" font-size="13.5" font-weight="700" class="m" style="fill:{c}">{n}</text>')
        out.append(f'<rect x="250" y="{y}" width="{w}" height="32" rx="8" fill="{c}" fill-opacity=".2" stroke="{c}"><animate attributeName="width" values="0;{w};{w}" keyTimes="0;.3;1" dur="5s" repeatCount="indefinite"/></rect>')
        out.append(f'<text x="{260+w}" y="{y+22}" font-size="13" class="m">{b} byte{"s" if b>1 else ""}</text>')
    out.append(f'<text x="30" y="300" font-size="12.5" style="fill:{MUTED}">measured: sizeof(u8[5]) = 5 · u16[3] = 6 · i32[2] = 8 · bool[3] = 3 · float[2] = 16 · int[5] = 40 · P[3] = 48 (P has two ints)</text>')
    out.append(f'<text x="30" y="320" font-size="12.5" style="fill:{MUTED}">float is a 64-bit double; int is the register width (8 bytes on 64-bit targets)</text>')
    write("sizes.svg", svg(W, H, "Element sizes", "u8 and bool take 1 byte, u16 takes 2, i32 takes 4, int, float and pointers take 8.", "\n".join(out)))


def init():
    W, H = 900, 380
    out = [card(W, H), label(W, "FIVE WAYS TO FILL AN ARRAY", "Every cell always has a value")]
    rows = [("[10, 20, 30]", "all given", ["10", "20", "30", "·", "·"], BLUE), ("[7, 8]  (for int[3])", "rest is zero", ["7", "8", "0", "·", "·"], GREEN2),
            ("[0; 5]", "repeat one value", ["0", "0", "0", "0", "0"], PURPLE), ("(no initializer)", "zero-filled", ["0", "0", "0", "0", "0"], AMBER), ("\"hi\"  (for u8[8])", "text + zeros", ["h", "i", "\\0", "\\0", "\\0"], TEAL)]
    for i, (a, b, vals, c) in enumerate(rows):
        y = 84 + i * 56
        out.append(f'<text x="30" y="{y+16}" font-size="13.5" font-weight="700" class="m" style="fill:{c}">{esc(a)}</text><text x="30" y="{y+34}" font-size="11.5" style="fill:{MUTED}">{esc(b)}</text>')
        for j, v in enumerate(vals):
            f = .28 if v != "·" else .04
            out.append(f'<rect x="{330+j*78}" y="{y}" width="70" height="40" rx="8" fill="{c}" fill-opacity="{f}" stroke="{c}" stroke-opacity="{".9" if v != "·" else ".25"}"/><text x="{365+j*78}" y="{y+26}" text-anchor="middle" font-size="14" font-weight="700" class="m">{esc(v)}</text>')
    out.append(f'<text x="30" y="368" font-size="12" style="fill:{MUTED}">too many initializers is an error (KC0901) · a literal needs a declared type: let a = [1, 2, 3]; is rejected</text>')
    write("init.svg", svg(W, H, "Initializers", "A full literal, a short literal padded with zeros, a repeat literal, no initializer and a string in a u8 array.", "\n".join(out)))


def grid():
    W, H = 900, 360
    out = [card(W, H), label(W, "int[3][4]", "A table is rows laid end to end (row-major)")]
    gx, gy, cw, ch = 70, 92, 62, 44
    n = 0
    for r in range(3):
        for c_ in range(4):
            col = [BLUE, GREEN2, AMBER][r]
            out.append(f'<rect x="{gx+c_*cw}" y="{gy+r*ch}" width="{cw-4}" height="{ch-4}" rx="7" fill="{col}" fill-opacity="{.45 if (r,c_)==(1,1) else .14}" stroke="{col}"/><text x="{gx+c_*cw+(cw-4)/2}" y="{gy+r*ch+(ch-4)/2+4}" text-anchor="middle" font-size="12" class="m">{r*10+c_}</text>')
        out.append(f'<text x="{gx-12}" y="{gy+r*ch+24}" text-anchor="end" font-size="11" class="m" style="fill:{MUTED}">m[{r}]</text>')
    out.append(f'<text x="{gx+124}" y="{gy+3*ch+14}" text-anchor="middle" font-size="12" class="m" style="fill:{AMBER}">m[1][1] = 11</text>')
    # flat strip
    fx, fy, fw = 356, 92, 42
    for k in range(12):
        r = k // 4
        col = [BLUE, GREEN2, AMBER][r]
        out.append(f'<rect x="{fx+(k%6)*fw*2/2 if False else fx+(k%6)*fw}" y="{fy+(k//6)*60}" width="{fw-4}" height="40" rx="6" fill="{col}" fill-opacity="{.5 if k==5 else .14}" stroke="{col}"/><text x="{fx+(k%6)*fw+(fw-4)/2}" y="{fy+(k//6)*60+25}" text-anchor="middle" font-size="11" class="m">{ (k//4)*10+(k%4) }</text><text x="{fx+(k%6)*fw+(fw-4)/2}" y="{fy+(k//6)*60+56}" text-anchor="middle" font-size="9.5" class="m" style="fill:{MUTED}">{k}</text>')
    out.append(f'<circle r="6" fill="{RED}"><animateMotion dur="8s" repeatCount="indefinite" path="M{fx+19} {fy-10} H{fx+5*fw+19}"/></circle>')
    out.append(f'<text x="640" y="{fy+14}" font-size="13" class="m" style="fill:{BLUE2}">flat memory (index below)</text>')
    out.append(f'<text x="640" y="{fy+44}" font-size="12.5" style="fill:{MUTED}">&amp;m[0][0] as *int</text>')
    out.append(f'<text x="640" y="{fy+66}" font-size="12.5" class="m">flat[5] == m[1][1] == 11</text>')
    out.append(f'<text x="640" y="{fy+88}" font-size="12.5" style="fill:{MUTED}">row i starts at flat[i × 4]</text>')
    out.append(f'<text x="30" y="322" font-size="12.5" style="fill:{MUTED}">measured: len(m) = 3 · len(m[0]) = 4 · sizeof(int[3][4]) = 96 · &amp;m[1][0] − &amp;m[0][0] = 32 bytes</text>')
    write("grid.svg", svg(W, H, "Two-dimensional arrays", "A 3 by 4 table stored row after row; element m[1][1] is the sixth cell of the flat memory.", "\n".join(out)))


def decay():
    W, H = 900, 320
    out = [card(W, H), label(W, "PASSING TO A FUNCTION", "An array turns into a pointer — and forgets its length")]
    out.append(f'<rect x="30" y="92" width="300" height="112" rx="14" fill="{PANEL}" stroke="{GREEN2}"/><text x="48" y="120" font-size="14" font-weight="800" style="fill:{GREEN2}">in the caller</text>')
    out.append(f'<text x="48" y="148" font-size="13" class="m">var a: int[4]</text><text x="48" y="172" font-size="13" class="m">len(a)  → <tspan style="fill:{GREEN2}">4</tspan></text><text x="48" y="194" font-size="12" style="fill:{MUTED}">size is in the type</text>')
    out.append(arrow(332, 148, 470, 148, AMBER))
    out.append(f'<text x="401" y="138" text-anchor="middle" font-size="12" class="m" style="fill:{AMBER}">f(a, len(a))</text>')
    out.append(f'<rect x="472" y="92" width="398" height="112" rx="14" fill="{PANEL}" stroke="{RED}"/><text x="490" y="120" font-size="14" font-weight="800" style="fill:{RED}">in the callee</text>')
    out.append(f'<text x="490" y="148" font-size="13" class="m">fn f(p: *int, n: int)</text><text x="490" y="172" font-size="13" class="m">len(p)  → <tspan style="fill:{RED}">error</tspan></text><text x="490" y="194" font-size="12" style="fill:{MUTED}">a pointer does not know its length</text>')
    out.append(f'<text x="30" y="240" font-size="13" class="m" style="fill:{BLUE2}">fn sum(p: *int, n: int) -&gt; int {{ … p[i] … }}      sum(a, len(a))</text>')
    out.append(f'<text x="30" y="270" font-size="12.5" style="fill:{MUTED}">the callee sees the same cells, not a copy — writes through p change the caller\'s array</text>')
    out.append(f'<text x="30" y="292" font-size="12.5" style="fill:{MUTED}">a parameter written as int[3] does not accept an array; declare it *int and pass the length</text>')
    write("decay.svg", svg(W, H, "Arrays decay to pointers", "Passing an array gives the function a pointer to the first cell and the length must be passed separately.", "\n".join(out)))


def bounds():
    W, H = 900, 330
    out = [card(W, H), label(W, "NO BOUNDS CHECK", "The compiler does not stop you at the end")]
    for i in range(3):
        x = 50 + i * 100
        out.append(f'<rect x="{x}" y="104" width="94" height="52" rx="9" fill="{GREEN2}" fill-opacity=".16" stroke="{GREEN2}"/><text x="{x+47}" y="136" text-anchor="middle" font-size="16" font-weight="800" class="m">{i+1}</text><text x="{x+47}" y="176" text-anchor="middle" font-size="11.5" class="m" style="fill:{MUTED}">a[{i}]</text>')
    for i in range(3, 8):
        x = 50 + i * 100
        out.append(f'<rect x="{x}" y="104" width="94" height="52" rx="9" fill="{RED}" fill-opacity=".06" stroke="{RED}" stroke-dasharray="5 4" stroke-opacity=".7"><animate attributeName="fill-opacity" values=".04;.2;.04" dur="3s" begin="{i*.2}s" repeatCount="indefinite"/></rect><text x="{x+47}" y="136" text-anchor="middle" font-size="16" class="m" style="fill:{DIM}">?</text><text x="{x+47}" y="176" text-anchor="middle" font-size="11.5" class="m" style="fill:{MUTED}">a[{i}]</text>')
    out.append(f'<text x="200" y="90" text-anchor="middle" font-size="12" style="fill:{GREEN2}">int[3] — the only valid cells</text>')
    out.append(f'<text x="600" y="90" text-anchor="middle" font-size="12" style="fill:{RED}">other memory</text>')
    out.append(f'<text x="30" y="214" font-size="13" class="m"><tspan style="fill:{AMBER}">a[3]</tspan>  → read as 0 here, no message          (what you get depends on the stack)</text>')
    out.append(f'<text x="30" y="240" font-size="13" class="m"><tspan style="fill:{AMBER}">a[-1]</tspan> → read a neighbouring variable (777 in the test)</text>')
    out.append(f'<text x="30" y="266" font-size="13" class="m"><tspan style="fill:{RED}">a[100000000]</tspan> → Segmentation fault, exit 139</text>')
    out.append(f'<text x="30" y="306" font-size="12.5" style="fill:{MUTED}">guard it yourself:  if (i &gt;= 0 &amp;&amp; i &lt; len(a)) {{ … }}</text>')
    write("bounds.svg", svg(W, H, "Out-of-bounds access", "Only cells 0 to 2 of an int[3] are valid; reading past the end gives other memory, and far past it crashes.", "\n".join(out)))


def slices():
    W, H = 900, 330
    out = [card(W, H), label(W, "SLICES ARE COPIES", "a[1..4] makes a new block on the heap")]
    vals = [10, 20, 30, 40, 50, 60]
    for i, v in enumerate(vals):
        c = BLUE if 1 <= i < 4 else DIM
        out.append(f'<rect x="{50+i*92}" y="92" width="86" height="46" rx="9" fill="{c}" fill-opacity=".16" stroke="{c}"/><text x="{93+i*92}" y="122" text-anchor="middle" font-size="15" font-weight="700" class="m">{v}</text><text x="{93+i*92}" y="156" text-anchor="middle" font-size="11" class="m" style="fill:{MUTED}">a[{i}]</text>')
    out.append(f'<path d="M142 140 V190 M326 140 V190" stroke="{AMBER}" stroke-dasharray="4 4"/>')
    out.append(f'<text x="350" y="178" font-size="12" class="m" style="fill:{AMBER}">a[1..4]  (end excluded)</text>')
    for i, v in enumerate([20, 30, 40]):
        out.append(f'<rect x="{142+i*92}" y="200" width="86" height="46" rx="9" fill="{GREEN2}" fill-opacity=".16" stroke="{GREEN2}"><animate attributeName="fill-opacity" values=".1;.5;.1" dur="4s" begin="{i*.5}s" repeatCount="indefinite"/></rect><text x="{185+i*92}" y="230" text-anchor="middle" font-size="15" font-weight="700" class="m">{v}</text>')
    out.append(f'<text x="480" y="228" font-size="13" class="m" style="fill:{GREEN2}">s : *int   — heap copy</text>')
    out.append(f'<text x="30" y="282" font-size="12.5" style="fill:{MUTED}">writing s[0] does not change a · a slice is a pointer, so len(s) is an error · free(s) when done</text>')
    out.append(f'<text x="30" y="304" font-size="12.5" style="fill:{MUTED}">forms: a[lo..hi]  a[..hi]  a[lo..]  — on strings, arrays and pointers</text>')
    write("slices.svg", svg(W, H, "Slices", "Slicing an array creates an independent copy of the chosen cells on the heap.", "\n".join(out)))


def icon(kind, c):
    if kind == "array":
        return "".join(f'<rect x="{12+i*18}" y="36" width="16" height="26" rx="4" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="3"><animate attributeName="fill-opacity" values=".15;.7;.15" dur="2.4s" begin="{i*.3}s" repeatCount="indefinite"/></rect>' for i in range(4))
    if kind == "grid":
        return "".join(f'<rect x="{18+j*22}" y="{18+i*22}" width="18" height="18" rx="4" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="2.5"><animate attributeName="fill-opacity" values=".12;.7;.12" dur="3s" begin="{(i*3+j)*.2:.1f}s" repeatCount="indefinite"/></rect>' for i in range(3) for j in range(3))
    if kind == "ruler":
        return f'<rect x="12" y="34" width="72" height="28" rx="5" fill="{c}" fill-opacity=".14" stroke="{c}" stroke-width="3"/>' + "".join(f'<path d="M{22+i*12} 34 v{12 if i%2==0 else 8}" stroke="{c}" stroke-width="2.5"/>' for i in range(6)) + f'<circle r="4" cy="68" fill="{c}"><animate attributeName="cx" values="14;82;14" dur="3s" repeatCount="indefinite"/></circle>'
    if kind == "copy":
        return f'<rect x="14" y="14" width="46" height="46" rx="8" fill="none" stroke="{c}" stroke-width="3.5"/><rect x="36" y="36" width="46" height="46" rx="8" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="3.5"><animate attributeName="fill-opacity" values=".1;.5;.1" dur="2s" repeatCount="indefinite"/></rect>'
    if kind == "slice":
        return f'<rect x="12" y="38" width="72" height="22" rx="5" fill="none" stroke="{c}" stroke-width="3"/><rect x="34" y="38" width="30" height="22" rx="3" fill="{c}" fill-opacity=".35"><animate attributeName="x" values="14;54;14" dur="3s" repeatCount="indefinite"/></rect><path d="M20 24 L28 38 M76 24 L68 38" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
    if kind == "sort":
        return "".join(f'<rect x="{16+i*18}" y="{70-h}" width="14" height="{h}" rx="3" fill="{c}" fill-opacity=".25" stroke="{c}" stroke-width="2.5"><animate attributeName="height" values="{h};{[40,24,50,16][i]};{h}" dur="4s" begin="{i*.4}s" repeatCount="indefinite"/></rect>' for i, h in enumerate([20, 44, 30, 56]))
    if kind == "warn":
        return f'<path d="M48 16 L80 72 H16 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><path d="M48 36 V54" stroke="{c}" stroke-width="5" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path><circle cx="48" cy="63" r="3.2" fill="{c}"/>'
    if kind == "chip":
        return f'<rect x="26" y="26" width="44" height="44" rx="6" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-width="3.5"/>' + "".join(f'<path d="M{34+i*14} 26 V14 M{34+i*14} 70 V82 M26 {34+i*14} H14 M70 {34+i*14} H82" stroke="{c}" stroke-width="3" stroke-linecap="round"/>' for i in range(3)) + f'<circle cx="48" cy="48" r="7" fill="{c}"><animate attributeName="r" values="5;9;5" dur="2s" repeatCount="indefinite"/></circle>'
    raise KeyError(kind)


ICONS = [("array", BLUE), ("grid", GREEN2), ("ruler", AMBER), ("copy", PURPLE), ("slice", TEAL), ("sort", ORANGE), ("warn", RED), ("chip", BLUE2)]


def icons():
    for k, c in ICONS:
        body = (f'<rect x=".5" y=".5" width="95" height="95" rx="22" fill="{PANEL}" stroke="{BORDER}"/><rect x=".5" y=".5" width="95" height="95" rx="22" fill="{c}" opacity=".06"/>' + icon(k, c))
        write(f"icon-{k}.svg", svg(96, 96, f"{k} icon", f"Animated icon: {k}.", body))


if __name__ == "__main__":
    hero(); memory(); sizes(); init(); grid(); decay(); bounds(); slices(); icons()
