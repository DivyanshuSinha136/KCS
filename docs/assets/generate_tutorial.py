#!/usr/bin/env python3
"""Animated SVGs for LANGUAGE.md.   python3 docs/assets/generate_tutorial.py

Pure SMIL/CSS (no JavaScript), so they animate inside <img> on GitHub. The numbers drawn here (offsets, sizes,
operator orderings, VM trace) were measured or simulated against the real compiler; see examples/tutorial/.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate import *  # palette, svg(), card(), anim_opacity(), dot(), line(), arrow_defs()

OUT = os.path.join(HERE, "tutorial")
os.makedirs(OUT, exist_ok=True)
CW = 0.602  # monospace advance / font-size


def put(name, content):
    p = os.path.join(OUT, name)
    open(p, "w", encoding="utf-8").write(content)
    print("wrote", os.path.relpath(p, ROOT))


def header(kicker, title, W=900, right=""):
    s = (f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">{esc(kicker)}</text>'
         f'<text x="30" y="60" font-size="19" font-weight="700">{esc(title)}</text>')
    if right:
        s += f'<text x="{W-30}" y="34" text-anchor="end" font-size="11.5" class="mut" style="fill:{MUTED}">{esc(right)}</text>'
    return s


def mono(x, y, txt, size=15, fill=FG, anchor="start", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" class="m" text-anchor="{anchor}" style="fill:{fill}" xml:space="preserve" {extra}>{esc(txt)}</text>'


def tl(a, b, total, tag_open, inner, close="</g>"):
    """a group that is visible only between fractions a and b of a looping timeline"""
    return f'{tag_open}<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{a:.4f};{min(a+0.012,b):.4f};{b:.4f};{min(b+0.012,1):.4f};1" dur="{total}s" repeatCount="indefinite"/>{inner}{close}'


def window(a, b, total):
    """opacity animation for an element visible on [a,b) fractions (b may be 1.0)"""
    return anim_opacity(a, b, f"{total}", 0.008)


# ───────────────────────────────────────────── 1. roadmap
def roadmap():
    W, H = 900, 280
    names = ["Hello", "Values", "Operators", "Control", "Functions", "Memory", "Structs",
             "Generics", "Errors", "Heap", "Macros", "Systems", "Modules", "A tiny VM"]
    xs = [60 + i * 130 for i in range(7)]
    pos = [(x, 100) for x in xs] + [(x, 190) for x in reversed(xs)]
    path = "M60 100 H840 C905 100 905 190 840 190 H60"
    total, dur = 15.0, 15.0
    L1, CURVE = 780, 150
    dist = [i * 130 for i in range(7)] + [L1 + CURVE + j * 130 for j in range(7)]
    L = dist[-1]
    out = [card(W, H), header("LEARNING PATH", "Fourteen short chapters, one runnable program each", W, "examples/tutorial/NN_*.kc")]
    out.append(f'<path d="{path}" fill="none" stroke="{BORDER}" stroke-width="3" stroke-dasharray="2 7" stroke-linecap="round"/>')
    out.append(f'<path d="{path}" fill="none" stroke="{GREEN3}" stroke-width="3" stroke-linecap="round" pathLength="1000" stroke-dasharray="1000" stroke-dashoffset="1000">'
               f'<animate attributeName="stroke-dashoffset" values="1000;1000;0;0" keyTimes="0;0.01;0.94;1" dur="{dur}s" repeatCount="indefinite"/></path>')
    for i, ((x, y), nm) in enumerate(zip(pos, names)):
        a = (dist[i] / L) * 0.93 + 0.01
        out.append(f'<circle cx="{x}" cy="{y}" r="15" fill="{PANEL}" stroke="{BORDER}" stroke-width="1.5"/>')
        out.append(f'<g opacity="0"><circle cx="{x}" cy="{y}" r="15" fill="{GREEN3}" stroke="{GREEN2}" stroke-width="2"/>{window(a, 1.0, total)}</g>')
        out.append(f'<text x="{x}" y="{y+5}" text-anchor="middle" font-size="13" font-weight="700" class="m">{i+1}</text>')
        out.append(f'<text x="{x}" y="{y+34}" text-anchor="middle" font-size="12.5" class="mut" style="fill:{MUTED}">{esc(nm)}</text>')
    out.append(f'<circle r="7" fill="{AMBER}"><animateMotion dur="{dur}s" repeatCount="indefinite" path="{path}" keyPoints="0;1;1" keyTimes="0;0.94;1" calcMode="linear"/></circle>')
    out.append(f'<text x="30" y="{H-18}" font-size="12" class="mut" style="fill:{MUTED}">Each chapter ends with a program you can compile and run; <tspan class="m" style="fill:{GREEN2}">sh examples/tutorial/check.sh</tspan> proves they all still work.</text>')
    put("roadmap.svg", svg(W, H, "Learning path", "A cobra travels through the fourteen tutorial chapters, from Hello to a tiny virtual machine.", "\n".join(out)))


# ───────────────────────────────────────────── 2. anatomy
def anatomy():
    W, H = 900, 330
    lines = ["// Every program starts at main().", "fn main() -> int {", '    println("Hello, KingCobra!");', "    return 0;", "}"]
    x0, y0, lh, fs = 40, 118, 34, 19
    cw = CW * fs
    parts = [  # (line, col, length, callout title, callout text)
        (1, 0, 2, "fn", "declares a function"),
        (1, 3, 4, "main", "the entry point: execution starts here"),
        (1, 8, 6, "-> int", "the return type"),
        (2, 4, 28, "println(…)", "a built-in: prints its arguments and a newline"),
        (3, 4, 9, "return 0;", "the value becomes the exit status (0 = success)"),
    ]
    total = 5 * 2.6
    out = [card(W, H), header("CHAPTER 1 · HELLO", "The smallest program, taken apart", W)]
    out.append(f'<rect x="24" y="84" width="470" height="{lh*5+22}" rx="10" fill="{PANEL}" stroke="{BORDER}"/>')
    for i, t in enumerate(lines):
        col = MUTED if t.startswith("//") else FG
        out.append(mono(x0, y0 + i * lh, t, fs, col))
    for k, (ln, col, n, title, text) in enumerate(parts):
        a, b = k / 5, (k + 1) / 5
        hx, hy = x0 + col * cw - 3, y0 + ln * lh - fs - 1
        g = (f'<g opacity="0">{window(a, b, total)}'
             f'<rect x="{hx:.1f}" y="{hy}" width="{n*cw+6:.1f}" height="{fs+9}" rx="5" fill="{GREEN}" fill-opacity=".22" stroke="{GREEN2}"/>'
             f'<path d="M{x0+len(lines[ln])*cw+14:.1f} {hy+(fs+9)/2} H520" stroke="{GREEN2}" stroke-width="1.4" stroke-dasharray="3 4" fill="none"/>'
             f'<rect x="520" y="{hy+(fs+9)/2-22}" width="340" height="62" rx="10" fill="{PANEL2}" stroke="{GREEN2}"/>'
             f'<text x="536" y="{hy+(fs+9)/2-2}" font-size="15" font-weight="700" class="m" style="fill:{GREEN2}">{esc(title)}</text>'
             f'<text x="536" y="{hy+(fs+9)/2+20}" font-size="13">{esc(text)}</text></g>')
        out.append(g)
    out.append(mono(40, H - 22, "$ kcs 01_hello.kc -o hello && ./hello   →   Hello, KingCobra!", 13, MUTED))
    put("anatomy.svg", svg(W, H, "Anatomy of hello world", "Each token of the hello-world program is highlighted in turn and explained.", "\n".join(out)))


# ───────────────────────────────────────────── 3. types
def types():
    W, H = 900, 350
    rows = [("u8  i8  bool", 1), ("u16  i16", 2), ("i32  u32  f32", 4), ("int  u64  float  *T", 8)]
    out = [card(W, H), header("CHAPTER 2 · VALUES", "Integer types are exact sizes, and small ones wrap", W)]
    out.append(f'<text x="30" y="96" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">BYTES IN MEMORY (sizeof)</text>')
    total = 9.0
    for r, (nm, n) in enumerate(rows):
        y = 112 + r * 48
        out.append(f'<text x="30" y="{y+22}" font-size="13" class="m">{esc(nm)}</text>')
        for c in range(8):
            x = 262 + c * 22
            on = c < n
            out.append(f'<rect x="{x}" y="{y+4}" width="19" height="26" rx="4" fill="{PANEL}" stroke="{BORDER}"/>')
            if on:
                a = (0.03 * c + 0.12 * r) / 1.0
                out.append(f'<rect x="{x}" y="{y+4}" width="19" height="26" rx="4" fill="{GREEN if n<8 else TEAL}" opacity="0">'
                           f'<animate attributeName="opacity" values="0;0;.95;.95;0;0" keyTimes="0;{a:.3f};{a+0.03:.3f};0.9;0.93;1" dur="{total}s" repeatCount="indefinite"/></rect>')
        out.append(f'<text x="{262+8*22+10}" y="{y+22}" font-size="13" font-weight="700" style="fill:{GREEN2}">{n} B</text>')
    out.append(f'<text x="30" y="{H-22}" font-size="12" class="mut" style="fill:{MUTED}">usize and double are the same sizes as u64 and float. f32 is a storage type. A pointer is 8 bytes on 64-bit targets.</text>')
    # u8 wrap track
    tx0, tx1 = 520, 860
    k = (tx1 - tx0) / 255
    out.append(f'<text x="{tx0}" y="96" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">var small: u8 = 250;  small += 10;</text>')
    out.append(f'<rect x="{tx0}" y="146" width="{tx1-tx0}" height="12" rx="6" fill="{PANEL}" stroke="{BORDER}"/>')
    out.append(f'<text x="{tx0}" y="182" text-anchor="middle" font-size="11" class="m" style="fill:{MUTED}">0</text><text x="{tx1}" y="182" text-anchor="middle" font-size="11" class="m" style="fill:{MUTED}">255</text>')
    xs = [tx0 + 250 * k, tx1, tx0, tx0 + 4 * k]
    kt = "0;0.32;0.36;0.80;1"
    vals = ";".join(f"{v:.1f}" for v in [xs[0], xs[1], xs[2], xs[3], xs[3]])
    out.append(f'<g><animateTransform attributeName="transform" type="translate" values="{";".join(f"{v-xs[0]:.1f} 0" for v in [xs[0], xs[1], xs[2], xs[3], xs[3]])}" keyTimes="{kt}" dur="{total}s" repeatCount="indefinite"/>'
               f'<circle cx="{xs[0]}" cy="152" r="10" fill="{AMBER}"/></g>')
    steps = [("250", 0.0, 0.30, FG), ("255 + 1 overflows", 0.30, 0.36, RED), ("0  (wrapped)", 0.36, 0.60, AMBER), ("4  = 260 mod 256", 0.60, 0.92, GREEN2)]
    for t, a, b, c in steps:
        out.append(f'<text x="{(tx0+tx1)/2}" y="124" text-anchor="middle" font-size="22" font-weight="800" class="m" style="fill:{c}" opacity="0">{window(a, b, total)}{esc(t)}</text>')
    out.append(f'<rect x="{tx0}" y="206" width="{tx1-tx0}" height="64" rx="10" fill="{PANEL2}" stroke="{BORDER}"/>')
    out.append(f'<text x="{tx0+14}" y="232" font-size="13">Arithmetic is done at the variable’s width,</text>')
    out.append(f'<text x="{tx0+14}" y="254" font-size="13">like C: no checks, no exceptions.</text>')
    put("types.svg", svg(W, H, "Types and wrap-around", "Byte sizes of KingCobra's types, and a u8 counter wrapping from 255 back to 0.", "\n".join(out)))


# ───────────────────────────────────────────── 4. precedence
def precedence():
    W, H = 900, 470
    rows = [("unary", "-  !  ~", "-3 * 2 → -6"), ("multiplicative", "*  /  %", "2 + 3 * 4 → 14"), ("additive", "+  -", "8 >> 1 + 1 → 2"),
            ("shifts", "<<  >>  >>>", "1 + 2 << 3 → 24"), ("bit and", "&", "6 ^ 3 & 1 → 7"), ("bit xor", "^", "1 | 2 ^ 3 → 1"),
            ("bit or", "|", "4 | 1 == 5 → true"), ("relational", "<  <=  >  >=", "2 == 2 < 3 → false"), ("equality", "==  !=", "n & 1 == 0"),
            ("logical and", "&&", ""), ("logical or", "||", "1 || 0 && 0 → true"), ("default", "??", "5 ?? 0 == 7 → 5"),
            ("conditional / assign", "?:   =  +=  …", "")]
    rh, y0 = 27, 84
    total = 13 * 1.1
    out = [card(W, H), header("CHAPTER 3 · OPERATORS", "Precedence, tightest first — and where KingCobra differs from C", W, "every example verified with kcs 2.5.0")]
    out.append(f'<rect x="24" y="{y0-6}" width="560" height="{rh*len(rows)+10}" rx="10" fill="{PANEL}" stroke="{BORDER}"/>')
    # amber bracket: bitwise tighter than comparisons
    out.append(f'<rect x="600" y="{y0+4*rh-4}" width="276" height="{3*rh+8}" rx="10" fill="none" stroke="{AMBER}" stroke-dasharray="4 4"><animate attributeName="stroke-opacity" values="1;.25;1" dur="2.4s" repeatCount="indefinite"/></rect>')
    out.append(f'<text x="614" y="{y0+4*rh+16}" font-size="12.5" font-weight="700" style="fill:{AMBER}">&amp; ^ |  bind tighter than == &lt;</text>')
    out.append(f'<text x="614" y="{y0+4*rh+38}" font-size="12.5">so  <tspan class="m" style="fill:{GREEN2}">n &amp; 1 == 0</tspan>  means</text>')
    out.append(f'<text x="614" y="{y0+4*rh+58}" font-size="12.5"><tspan class="m" style="fill:{GREEN2}">(n &amp; 1) == 0</tspan>   (in C it does not)</text>')
    for i, (nm, ops, ex) in enumerate(rows):
        y = y0 + i * rh
        out.append(f'<text x="40" y="{y+17}" font-size="11" class="m dim" style="fill:{DIM}">{i+1:>2}</text>')
        out.append(f'<text x="72" y="{y+17}" font-size="13" class="mut" style="fill:{MUTED}">{esc(nm)}</text>')
        out.append(mono(230, y + 17, ops, 14, GREEN2))
        if ex:
            out.append(mono(380, y + 17, ex, 12, FG))
    ys = ";".join(str(y0 + i * rh - 1) for i in range(len(rows)))
    kts = ";".join(f"{i/len(rows):.4f}" for i in range(len(rows)))
    out.append(f'<rect x="28" y="{y0}" width="552" height="{rh-2}" rx="6" fill="{GREEN}" fill-opacity=".16" stroke="{GREEN2}" stroke-opacity=".6">'
               f'<animate attributeName="y" values="{ys}" keyTimes="{kts}" dur="{total}s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    out.append(f'<text x="30" y="{H-14}" font-size="11.5" class="mut" style="fill:{MUTED}">Mixing <tspan class="m">??</tspan> with other logical operators? Use parentheses. Otherwise: when in doubt, add them.</text>')
    put("precedence.svg", svg(W, H, "Operator precedence", "A ladder of operators from tightest to loosest binding, with a scanner highlighting each level.", "\n".join(out)))


# ───────────────────────────────────────────── 5. loop flow
def flow():
    W, H = 900, 372
    A, B, C = (250, 130), (450, 130), (650, 130)
    pts = [(110, 130), A]
    for _ in range(5):
        pts += [B, C, (650, 70), (250, 70), A]
    pts += [(250, 250)]
    d = "M" + " L".join(f"{x} {y}" for x, y in pts)
    seg = [abs(pts[i+1][0] - pts[i][0]) + abs(pts[i+1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    Ltot = sum(seg)
    dur = 13.0
    cum = [0]
    for s in seg:
        cum.append(cum[-1] + s)
    visits = [cum[i] / Ltot for i, p in enumerate(pts) if p == A and i > 0 and (i == 1 or pts[i-1] == (250, 70))]
    out = [card(W, H), header("CHAPTER 4 · CONTROL FLOW", "for (i in 0..5)  — the end is exclusive", W)]
    out.append(f'<path d="{d}" fill="none" stroke="{BORDER}" stroke-width="2" stroke-dasharray="3 6"/>')
    def box(c, w, h, t, sub, col):
        return (f'<rect x="{c[0]-w/2}" y="{c[1]-h/2}" width="{w}" height="{h}" rx="10" fill="{PANEL}" stroke="{col}" stroke-width="1.5"/>'
                f'<text x="{c[0]}" y="{c[1]-2}" text-anchor="middle" font-size="14" font-weight="700" class="m">{esc(t)}</text>'
                f'<text x="{c[0]}" y="{c[1]+16}" text-anchor="middle" font-size="11" class="mut" style="fill:{MUTED}">{esc(sub)}</text>')
    out.append(box((110, 130), 120, 54, "i = 0", "start", BLUE))
    out.append(f'<path d="M250 92 L318 130 L250 168 L182 130 Z" fill="{PANEL}" stroke="{AMBER}" stroke-width="1.5"/>'
               f'<text x="250" y="135" text-anchor="middle" font-size="14" font-weight="700" class="m" style="fill:{AMBER}">i &lt; 5 ?</text>')
    out.append(box(B, 150, 54, "sum += i", "the loop body", GREEN))
    out.append(box(C, 120, 54, "i++", "next value", BLUE))
    out.append(box((250, 250), 120, 54, "done", "falls out", RED))
    out.append(f'<text x="330" y="122" font-size="11" class="m" style="fill:{GREEN2}">yes</text><text x="262" y="196" font-size="11" class="m" style="fill:{RED}">no</text>')
    out.append(f'<circle r="8" fill="{GREEN2}"><animateMotion dur="{dur}s" repeatCount="indefinite" path="{d}" calcMode="linear"/></circle>')
    # variables panel
    out.append(f'<rect x="560" y="196" width="310" height="140" rx="12" fill="{PANEL2}" stroke="{BORDER}"/>')
    out.append(f'<text x="578" y="222" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">VARIABLES</text>')
    sums = [0, 0, 1, 3, 6, 10]
    for k in range(6):
        a = visits[k] if k < len(visits) else 0.9
        b = visits[k + 1] if k + 1 < len(visits) else 0.985
        a = a if k else 0.0
        out.append(f'<g opacity="0">{window(a, b, dur)}'
                   f'<text x="578" y="262" font-size="22" font-weight="800" class="m">i   = <tspan style="fill:{AMBER}">{k}</tspan></text>'
                   f'<text x="578" y="298" font-size="22" font-weight="800" class="m">sum = <tspan style="fill:{GREEN2}">{sums[k]}</tspan></text>'
                   + (f'<text x="578" y="324" font-size="12" style="fill:{RED}">5 &lt; 5 is false → leave the loop</text>' if k == 5 else "") + '</g>')
    out.append(f'<text x="30" y="{H-14}" font-size="12" class="mut" style="fill:{MUTED}">for (i in a..b) runs a, a+1, … b-1.  while, do … while, labeled break/continue and for (x in array) follow the same shape.</text>')
    put("flow.svg", svg(W, H, "Loop control flow", "A token travels through the for loop: test, body, increment, test again, until the test fails.", "\n".join(out)))


# ───────────────────────────────────────────── 6. call stack
def callstack():
    W, H = 900, 372
    n = 4
    total = 12.0
    step = 1.0 / 11
    out = [card(W, H), header("CHAPTER 5 · FUNCTIONS", "Recursion: fact(4) on the call stack", W)]
    out.append(mono(30, 100, "fn fact(n: int) -> int {", 14, MUTED))
    out.append(mono(30, 122, "    return n <= 1 ? 1 : n * fact(n - 1);", 14, FG))
    out.append(mono(30, 144, "}", 14, MUTED))
    base, fh = 340, 50
    out.append(f'<text x="470" y="84" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">STACK (grows upward here)</text>')
    out.append(f'<rect x="470" y="{base+4}" width="400" height="4" rx="2" fill="{BORDER}"/>')
    rets = {4: "= 24", 3: "= 6", 2: "= 2", 1: "= 1"}
    waits = {4: "4 * fact(3)  …waiting", 3: "3 * fact(2)  …waiting", 2: "2 * fact(1)  …waiting", 1: "n <= 1  → base case"}
    for i, nn in enumerate((4, 3, 2, 1)):
        y = base - (i + 1) * (fh + 6)
        born = (0.5 + i) * step
        ret = (4.5 + (3 - i)) * step            # frame 1 returns first
        dead = ret + step * 0.95
        grp = (f'<g opacity="0">{window(born, dead, total)}'
               f'<rect x="470" y="{y}" width="400" height="{fh}" rx="10" fill="{PANEL}" stroke="{[GREEN, TEAL, BLUE, AMBER][i]}" stroke-width="1.6"/>'
               f'<text x="486" y="{y+22}" font-size="15" font-weight="700" class="m">fact({nn})</text>'
               f'<text x="486" y="{y+40}" font-size="12" class="mut" style="fill:{MUTED}">n = {nn}</text>')
        grp += f'<g opacity="0">{window(born, ret, total)}<text x="700" y="{y+31}" font-size="13" class="m" style="fill:{MUTED}">{esc(waits[nn])}</text></g>'
        grp += f'<g opacity="0">{window(ret, dead, total)}<text x="700" y="{y+33}" font-size="18" font-weight="800" class="m" style="fill:{GREEN2}">returns {esc(rets[nn][2:])}</text></g></g>'
        out.append(grp)
    out.append(f'<g opacity="0">{window(9.3*step, 0.98, total)}<text x="30" y="250" font-size="64" font-weight="800" class="m" style="fill:{GREEN2}">24</text>'
               f'<text x="30" y="282" font-size="13" class="mut" style="fill:{MUTED}">fact(4) — each call has its own n</text></g>')
    out.append(f'<text x="30" y="{H-14}" font-size="12" class="mut" style="fill:{MUTED}">Calls pile up until the base case; then every frame returns to the one below it.</text>')
    put("callstack.svg", svg(W, H, "Recursion and the call stack", "Four stack frames for fact(4) are pushed, then return 1, 2, 6 and 24 in turn.", "\n".join(out)))


# ───────────────────────────────────────────── 7. memory: array + pointer
def memory():
    W, H = 900, 372
    vals = [10, 20, 99, 40, 50]
    total = 14.0
    x0, cwid, y = 70, 150, 130
    out = [card(W, H), header("CHAPTER 6 · MEMORY", "An array is cells in a row; a pointer is an address you can move", W, "var a: int[5];  let p = &a[0];")]
    for i, v in enumerate(vals):
        x = x0 + i * cwid
        out.append(f'<text x="{x+cwid/2-5}" y="{y-14}" text-anchor="middle" font-size="11" class="m" style="fill:{DIM}">0x{0x1000 + 8*i:04x}</text>')
        out.append(f'<rect x="{x}" y="{y}" width="{cwid-10}" height="64" rx="10" fill="{PANEL}" stroke="{BORDER}" stroke-width="1.5"/>')
        if i == 3:
            out.append(f'<text x="{x+cwid/2-5}" y="{y+42}" text-anchor="middle" font-size="26" font-weight="800" class="m">40<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;0.40;0.42;0.97;1" dur="{total}s" repeatCount="indefinite"/></text>')
            out.append(f'<text x="{x+cwid/2-5}" y="{y+42}" text-anchor="middle" font-size="26" font-weight="800" class="m" style="fill:{AMBER}" opacity="0">7{window(0.42, 0.97, total)}</text>')
        else:
            out.append(f'<text x="{x+cwid/2-5}" y="{y+42}" text-anchor="middle" font-size="26" font-weight="800" class="m">{v}</text>')
        out.append(f'<text x="{x+cwid/2-5}" y="{y+86}" text-anchor="middle" font-size="12" class="m mut" style="fill:{MUTED}">a[{i}]</text>')
    # pointer
    ks = [0, 1, 3, 4]
    centers = [x0 + k * cwid + cwid / 2 - 5 for k in ks]
    kt = "0;0.22;0.42;0.70;1"
    tv = ";".join(f"{c - centers[0]:.1f} 0" for c in [centers[0], centers[1], centers[2], centers[3], centers[3]])
    out.append(f'<g><animateTransform attributeName="transform" type="translate" values="{tv}" keyTimes="{kt}" dur="{total}s" repeatCount="indefinite" calcMode="spline" keySplines="0 0 1 1;.4 0 .2 1;.4 0 .2 1;0 0 1 1"/>'
               f'<path d="M{centers[0]} 226 l-12 20 h24 z" fill="{GREEN2}"/><rect x="{centers[0]-28}" y="246" width="56" height="26" rx="6" fill="{GREEN3}"/>'
               f'<text x="{centers[0]}" y="264" text-anchor="middle" font-size="14" font-weight="700" class="m">p</text></g>')
    labels = [("*(p + 0)  reads 10", 0.0, 0.22, FG), ("*(p + 1)  reads 20  — one step = 8 bytes", 0.22, 0.42, FG),
              ("*(p + 3) = 7   writes the cell", 0.42, 0.70, AMBER), ("p[4]  reads 50   (p[i] is *(p + i))", 0.70, 0.97, FG)]
    for t, a, b, c in labels:
        out.append(f'<text x="450" y="312" text-anchor="middle" font-size="16" font-weight="700" class="m" style="fill:{c}" opacity="0">{window(a, b, total)}{esc(t)}</text>')
    out.append(f'<text x="30" y="{H-14}" font-size="12" class="mut" style="fill:{MUTED}">Addresses are illustrative. Pointer arithmetic scales by the element size, so p + 1 is the next int, not the next byte.</text>')
    put("memory.svg", svg(W, H, "Arrays and pointers", "A pointer steps along an array of five ints, reading, then writing the fourth cell.", "\n".join(out)))


# ───────────────────────────────────────────── 8. struct layouts
def structs():
    W, H = 900, 390
    total = 12.0
    out = [card(W, H), header("CHAPTER 7 · STRUCTS", "Layouts you can count: struct, packed struct, union", W, "sizes from sizeof / offsetof")]
    def panel(x, title, sub, a, b):
        out.append(f'<rect x="{x}" y="84" width="276" height="250" rx="12" fill="{PANEL}" stroke="{BORDER}"/>')
        out.append(f'<rect x="{x}" y="84" width="276" height="250" rx="12" fill="none" stroke="{GREEN2}" stroke-width="1.6" opacity="0">{window(a, b, total)}</rect>')
        out.append(f'<text x="{x+16}" y="110" font-size="15" font-weight="700" class="m">{esc(title)}</text>')
        out.append(f'<text x="{x+16}" y="130" font-size="11.5" class="mut" style="fill:{MUTED}">{esc(sub)}</text>')
    bw = 29  # px per byte
    # struct Point
    px = 24
    panel(px, "struct Point", "{ x: int, y: int }", 0.0, 0.33)
    for i, (nm, c) in enumerate((("x", GREEN), ("y", BLUE))):
        out.append(f'<rect x="{px+16+i*8*bw/2*1.0}" y="160" width="{8*bw/2-2}" height="44" rx="6" fill="{c}" fill-opacity=".3" stroke="{c}"/>')
        out.append(f'<text x="{px+16+i*4*bw+ (4*bw-2)/2}" y="188" text-anchor="middle" font-size="15" font-weight="700" class="m">{nm}</text>')
    out.append(f'<text x="{px+16}" y="224" font-size="11" class="m" style="fill:{DIM}">offset 0</text><text x="{px+16+4*bw}" y="224" font-size="11" class="m" style="fill:{DIM}">offset 8</text>')
    out.append(f'<text x="{px+16}" y="262" font-size="13">sizeof(Point) = <tspan font-weight="700" style="fill:{GREEN2}">16</tspan></text>')
    out.append(f'<text x="{px+16}" y="284" font-size="12" class="mut" style="fill:{MUTED}">each int field is 8 bytes</text>')
    out.append(f'<text x="{px+16}" y="306" font-size="12" class="mut" style="fill:{MUTED}">p.shift(1, 2) mutates p: self is a pointer</text>')
    # packed Header
    px = 312
    panel(px, "packed struct Header", "{ kind: u8, len: u16, flags: u8 }", 0.33, 0.66)
    cells = [("kind", 1, GREEN), ("len", 2, BLUE), ("flags", 1, AMBER)]
    cx = px + 16
    for nm, n, c in cells:
        out.append(f'<rect x="{cx}" y="160" width="{n*bw*1.9-2:.0f}" height="44" rx="6" fill="{c}" fill-opacity=".3" stroke="{c}"/>')
        out.append(f'<text x="{cx+(n*bw*1.9-2)/2:.0f}" y="188" text-anchor="middle" font-size="12" font-weight="700" class="m">{nm}</text>')
        cx += n * bw * 1.9
    off = 0
    cx = px + 16
    for nm, n, c in cells:
        out.append(f'<text x="{cx:.0f}" y="224" font-size="11" class="m" style="fill:{DIM}">+{off}</text>')
        cx += n * bw * 1.9; off += n
    out.append(f'<text x="{px+16}" y="262" font-size="13">sizeof(Header) = <tspan font-weight="700" style="fill:{GREEN2}">4</tspan>   offsetof(len) = <tspan font-weight="700" style="fill:{GREEN2}">1</tspan></text>')
    out.append(f'<text x="{px+16}" y="284" font-size="12" class="mut" style="fill:{MUTED}">packed: no padding, for wire formats</text>')
    out.append(f'<text x="{px+16}" y="306" font-size="12" class="mut" style="fill:{MUTED}">and hardware registers</text>')
    # union
    px = 600
    panel(px, "union Bits", "{ whole: u32, bytes: u8[4] }", 0.66, 1.0)
    bytes_ = ["04", "03", "02", "01"]
    for i, bv in enumerate(bytes_):
        x = px + 16 + i * 62
        out.append(f'<rect x="{x}" y="160" width="58" height="44" rx="6" fill="{PANEL2}" stroke="{TEAL}"/>')
        out.append(f'<text x="{x+29}" y="188" text-anchor="middle" font-size="16" font-weight="700" class="m">{bv}</text>')
        out.append(f'<text x="{x+29}" y="224" text-anchor="middle" font-size="11" class="m" style="fill:{DIM}">bytes[{i}]</text>')
    out.append(f'<path d="M{px+16} 238 H{px+16+4*62-4}" stroke="{GREEN2}" stroke-width="3"/>')
    out.append(f'<text x="{px+16+2*62-2}" y="256" text-anchor="middle" font-size="12" class="m" style="fill:{GREEN2}">whole = 0x01020304</text>')
    out.append(f'<text x="{px+16}" y="284" font-size="12" class="mut" style="fill:{MUTED}">same memory, two views;</text>')
    out.append(f'<text x="{px+16}" y="306" font-size="12" class="mut" style="fill:{MUTED}">little-endian: low byte first</text>')
    out.append(f'<text x="30" y="{H-24}" font-size="12" class="mut" style="fill:{MUTED}">Structs copy and pass by value. Print one by putting it in a variable: println(p) → <tspan class="m">Point {{ x: 3, y: -4 }}</tspan></text>')
    out.append(f'<text x="30" y="{H-8}" font-size="12" class="mut" style="fill:{MUTED}">(the highlight cycles through the three layouts)</text>')
    put("structs.svg", svg(W, H, "Struct, packed struct and union layouts", "Byte-level layouts: Point is 16 bytes, Header is 4 packed bytes, Bits overlays a u32 on four bytes.", "\n".join(out)))


# ───────────────────────────────────────────── 9. defer + try/catch
def errors():
    W, H = 900, 440
    total = 16.0
    out = [card(W, H), header("CHAPTER 9 · CLEANUP & ERRORS", "defer runs backwards; throw jumps to the nearest catch", W)]
    # defer
    out.append(f'<text x="30" y="92" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">defer — LAST IN, FIRST OUT</text>')
    out.append(f'<rect x="24" y="102" width="430" height="150" rx="10" fill="{PANEL}" stroke="{BORDER}"/>')
    code = [('defer println("closed the file");', 0.04), ('defer println("flushed the buffer");', 0.14), ('println("working...");', 0.26), ("}   // scope ends", 0.38)]
    for i, (t, a) in enumerate(code):
        out.append(f'<rect x="30" y="{114+i*30}" width="418" height="26" rx="6" fill="{GREEN}" fill-opacity=".18" opacity="0">'
                   f'<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;{a:.3f};{a+0.005:.3f};{a+0.10:.3f};1" dur="{total}s" repeatCount="indefinite"/></rect>')
        out.append(mono(40, 132 + i * 30, t, 13.5))
    # stack
    out.append(f'<text x="480" y="92" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">PENDING DEFERS</text>')
    for slot, (txt, born, dead, col) in enumerate((("“closed the file”", 0.06, 0.62, BLUE), ("“flushed the buffer”", 0.16, 0.50, AMBER))):
        y = 206 - slot * 40
        out.append(f'<g opacity="0">{window(born, dead, total)}<rect x="480" y="{y}" width="230" height="34" rx="8" fill="{PANEL2}" stroke="{col}" stroke-width="1.5"/>'
                   f'<text x="494" y="{y+22}" font-size="13" class="m">{txt}</text></g>')
    # output
    out.append(f'<text x="740" y="92" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">OUTPUT</text>')
    for i, (t, a) in enumerate((("working...", 0.30), ("flushed the buffer", 0.44), ("closed the file", 0.56))):
        out.append(f'<text x="740" y="{116+i*24}" font-size="13" class="m" style="fill:{GREEN2}" opacity="0">{window(a, 0.97, total)}{t}</text>')
    # try / catch
    ty = 296
    out.append(f'<text x="30" y="{ty-14}" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">try / throw / catch</text>')
    boxes = [(30, "try {", "sum_digits(\"20x4\")", BLUE), (260, "parse_digit('x')", "throw 1000 + c", RED), (490, "not reached", "println(…)", DIM), (700, "catch (e)", "e = 1120", GREEN)]
    for x, a, b, c in boxes:
        w = 170
        out.append(f'<rect x="{x}" y="{ty}" width="{w}" height="64" rx="10" fill="{PANEL}" stroke="{c}" stroke-width="1.5" {"stroke-dasharray=\"4 4\"" if c==DIM else ""}/>')
        out.append(f'<text x="{x+w/2}" y="{ty+28}" text-anchor="middle" font-size="13" font-weight="700" class="m" style="fill:{FG if c!=DIM else DIM}">{esc(a)}</text>')
        out.append(f'<text x="{x+w/2}" y="{ty+48}" text-anchor="middle" font-size="11.5" class="m mut" style="fill:{MUTED}">{esc(b)}</text>')
    p1 = f"M200 {ty+32} H260"
    p2 = f"M430 {ty+32} C470 {ty-30} 660 {ty-30} 700 {ty+32}"
    out.append(line(p1, GREEN, 1.8)); out.append(line(p2, RED, 2.0, "5 4"))
    out.append(f'<text x="565" y="{ty-18}" text-anchor="middle" font-size="11.5" style="fill:{RED}">the throw skips everything in between</text>')
    out.append(dot(p1, 3.2, 0.0, GREEN2) + dot(p2, 3.2, 1.0, RED, 4))
    out.append(f'<text x="30" y="{H-26}" font-size="12" class="mut" style="fill:{MUTED}">throw carries an int or a pointer. In kcs, throw does not run pending defers while it unwinds — release resources before you throw.</text>')
    out.append(f'<text x="30" y="{H-10}" font-size="12" class="mut" style="fill:{MUTED}">assert(cond, msg) and assert_eq(a, b) stop the program with status 65 when they fail.</text>')
    put("errors.svg", svg(W, H, "defer and try/catch", "Two deferred statements run in reverse order when the scope ends; a throw jumps over code to its catch.", "\n".join(out), arrow_defs(GREEN)))


# ───────────────────────────────────────────── 10. heap list
def heap():
    W, H = 900, 400
    total = 20.0
    vals = [25, 16, 9, 4, 1]           # head ... tail
    nx = [70 + i * 160 for i in range(5)]
    y = 130
    out = [card(W, H), header("CHAPTER 10 · THE HEAP", "alloc, link, free — and the allocator notices what you forgot", W, "examples/tutorial/10_heap.kc")]
    f = 1 / total
    # nodes are created from the tail (value 1) to the head (value 25)
    for i in range(5):
        k = 4 - i
        born = (1.0 + 1.1 * k) * f
        freed = (11.5 + 0.9 * i) * f
        x = nx[i]
        out.append(f'<g opacity="0">{window(born, freed, total)}'
                   f'<rect x="{x}" y="{y}" width="130" height="62" rx="10" fill="{PANEL}" stroke="{GREEN}" stroke-width="1.6"/>'
                   f'<path d="M{x+70} {y} V{y+62}" stroke="{BORDER}"/>'
                   f'<text x="{x+35}" y="{y+37}" text-anchor="middle" font-size="20" font-weight="800" class="m">{vals[i]}</text>'
                   f'<text x="{x+100}" y="{y+37}" text-anchor="middle" font-size="12" class="m mut" style="fill:{MUTED}">{"next" if i < 4 else "null"}</text>'
                   + (f'<path d="M{x+100} {y+50} C{x+100} {y+86} {x+150} {y+86} {x+162} {y+62}" stroke="{GREEN2}" stroke-width="1.5" fill="none"/>' if False else "")
                   + '</g>')
        if i < 4:
            out.append(f'<g opacity="0">{window(born, freed, total)}<path d="M{x+130} {y+31} H{nx[i+1]-2}" stroke="{GREEN2}" stroke-width="2" marker-end="url(#ah)"/></g>')
        # free flash
        out.append(f'<g opacity="0"><animate attributeName="opacity" values="0;0;.9;0;0" keyTimes="0;{freed-0.02:.4f};{freed-0.012:.4f};{freed+0.02:.4f};1" dur="{total}s" repeatCount="indefinite"/>'
                   f'<rect x="{x}" y="{y}" width="130" height="62" rx="10" fill="{RED}" fill-opacity=".35" stroke="{RED}"/>'
                   f'<text x="{x+65}" y="{y-8}" text-anchor="middle" font-size="11" class="m" style="fill:{RED}">free()</text></g>')
    # head pointer moves left as nodes are pushed
    hv = [nx[4] + 65] + [nx[3] + 65, nx[2] + 65, nx[1] + 65, nx[0] + 65]
    ts = [(1.0 + 1.1 * k) * f for k in range(5)]
    kt = ["0"] + [f"{t:.4f}" for t in ts[1:]] + ["1"]
    vals_x = [hv[0]] + hv[1:] + [hv[-1]]
    out.append(f'<g opacity="0">{window(ts[0], 11.5 * f, total)}<g><animateTransform attributeName="transform" type="translate" values="{";".join(f"{v-hv[0]:.0f} 0" for v in vals_x)}" keyTimes="{";".join(kt)}" dur="{total}s" repeatCount="indefinite" calcMode="discrete"/>'
               f'<path d="M{hv[0]} {y-26} l-9 -15 h18 z" fill="{AMBER}"/><text x="{hv[0]}" y="{y-48}" text-anchor="middle" font-size="12" font-weight="700" class="m" style="fill:{AMBER}">list</text></g></g>')
    # traversal cursor
    for i in range(5):
        a = (7.2 + 0.8 * i) * f
        out.append(f'<rect x="{nx[i]-3}" y="{y-3}" width="136" height="68" rx="12" fill="none" stroke="{GREEN2}" stroke-width="2.5" opacity="0">'
                   f'<animate attributeName="opacity" values="0;0;1;0;0" keyTimes="0;{a:.4f};{a+0.002:.4f};{a+0.038:.4f};1" dur="{total}s" repeatCount="indefinite"/></rect>')
    out.append(f'<text x="30" y="250" font-size="13" class="m" style="fill:{GREEN2}" opacity="0">{window(7.0*f, 11.5*f, total)}while (cur != null) {{ printf("%d ", cur.value); … }}   →   25 16 9 4 1</text>')
    out.append(f'<text x="30" y="250" font-size="13" class="m" style="fill:{MUTED}" opacity="0">{window(1.0*f, 7.0*f, total)}list = push(list, i * i);  — each call alloc()s a zeroed node and makes it the new head</text>')
    out.append(f'<text x="30" y="250" font-size="13" class="m" style="fill:{RED}" opacity="0">{window(11.5*f, 15.5*f, total)}while (list != null) {{ let nxt = list.next; free(list); list = nxt; }}</text>')
    out.append(f'<text x="450" y="170" text-anchor="middle" font-size="16" font-weight="700" class="m" style="fill:{GREEN2}" opacity="0">{window(15.5*f, 0.99, total)}all 5 list nodes freed</text>')
    # leak
    out.append(f'<g opacity="0">{window(15.5*f, 0.99, total)}<rect x="30" y="278" width="150" height="60" rx="10" fill="{PANEL}" stroke="{RED}" stroke-width="2"><animate attributeName="stroke-opacity" values="1;.2;1" dur="1.4s" repeatCount="indefinite"/></rect>'
               f'<text x="105" y="304" text-anchor="middle" font-size="13" font-weight="700" class="m">alloc(64)</text><text x="105" y="323" text-anchor="middle" font-size="11" class="m" style="fill:{RED}">never freed</text>'
               f'<rect x="210" y="278" width="660" height="60" rx="10" fill="{PANEL2}" stroke="{BORDER}"/>'
               + mono(226, 303, "kingcobra: memory report", 13, FG) + mono(226, 324, "  leaked blocks (allocated, never freed): 1 block(s), 64 byte(s)", 13, RED) + '</g>')
    out.append(f'<text x="30" y="{H-14}" font-size="12" class="mut" style="fill:{MUTED}">alloc memory is zeroed. Freeing twice is detected (exit 70), and freed blocks wait in a quarantine so use-after-free is caught by is_freed(p).</text>')
    put("heap.svg", svg(W, H, "Heap allocation and leak detection", "Five linked-list nodes are allocated, traversed and freed; one extra 64-byte block is never freed and is reported as a leak.", "\n".join(out), arrow_defs(GREEN2)))


# ───────────────────────────────────────────── 11. VM trace
def vm():
    # real simulation of examples/tutorial/14_vm.kc
    OP = {"Push": 0, "Dup": 1, "Add": 2, "Print": 3, "Jnz": 4, "Halt": 5}
    prog = [OP["Push"], 3, OP["Dup"], OP["Print"], OP["Push"], -1, OP["Add"], OP["Dup"], OP["Jnz"], 2, OP["Halt"], 0, 0]
    names = {v: k for k, v in OP.items()}
    cell = []  # (label, kind) for each program word
    i = 0
    while i < len(prog):
        op = prog[i]
        if i >= 10 and op == 0 and i > 10:
            cell.append((str(op), "data")); i += 1; continue
        cell.append((names.get(op, str(op)), "op"))
        if names.get(op) in ("Push", "Jnz"):
            i += 1; cell.append((str(prog[i]), "arg"))
        i += 1
    stack, pc, steps, out = [], 0, [], []
    while True:
        at = pc; op = prog[pc]; pc += 1; note = ""
        if op == OP["Push"]: stack.append(prog[pc]); pc += 1; note = f"push {stack[-1]}"
        elif op == OP["Dup"]: stack.append(stack[-1]); note = "duplicate the top"
        elif op == OP["Add"]: b, a = stack.pop(), stack.pop(); stack.append(a + b); note = f"{a} + {b}"
        elif op == OP["Print"]: v = stack.pop(); out.append(v); note = f"pops {v} and prints it"
        elif op == OP["Jnz"]:
            t = prog[pc]; pc += 1; v = stack.pop(); note = f"{v} ≠ 0 → jump to 2" if v else "0 → fall through"
            if v: pc = t
        elif op == OP["Halt"]: steps.append((at, list(stack), list(out), "halt")); break
        steps.append((at, list(stack), list(out), note))
    W, H = 900, 400
    n = len(steps); per = 0.85; total = n * per + 2.0
    out_svg = [card(W, H), header("CHAPTER 14 · A TINY VM", "Running the bytecode of 14_vm.kc, one instruction at a time", W, "the trace is simulated from the same program")]
    cw = 62
    x0 = 24
    out_svg.append(f'<text x="30" y="92" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">PROGRAM (int array)</text>')
    for i, (lab, kind) in enumerate(cell[:13]):
        x = x0 + i * (cw + 3)
        col = {"op": GREEN, "arg": BLUE, "data": DIM}[kind]
        out_svg.append(f'<rect x="{x}" y="102" width="{cw}" height="44" rx="7" fill="{PANEL}" stroke="{col}"/>')
        out_svg.append(f'<text x="{x+cw/2}" y="129" text-anchor="middle" font-size="12.5" font-weight="700" class="m" style="fill:{FG if kind!="data" else DIM}">{esc(lab)}</text>')
        out_svg.append(f'<text x="{x+cw/2}" y="162" text-anchor="middle" font-size="10.5" class="m" style="fill:{DIM}">{i}</text>')
    # pc marker: discrete positions
    ps = [x0 + a * (cw + 3) for a, *_ in steps]
    kts = [f"{(0.5 + k * per) / total:.4f}" for k in range(n)]
    out_svg.append(f'<rect x="{ps[0]-3}" y="98" width="{cw+6}" height="52" rx="9" fill="none" stroke="{AMBER}" stroke-width="2.5">'
                   f'<animate attributeName="x" values="{";".join(f"{p-3:.0f}" for p in ps)}" keyTimes="0;{";".join(kts[1:])}" dur="{total}s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    out_svg.append(f'<text x="30" y="198" font-size="12" class="m" letter-spacing="1.5" style="fill:{AMBER}">pc ▲ (the highlighted word)</text>')
    # stack
    out_svg.append(f'<text x="30" y="232" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">STACK (bottom → top)</text>')
    out_svg.append(f'<text x="470" y="232" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">WHAT JUST HAPPENED</text>')
    out_svg.append(f'<text x="720" y="232" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">OUTPUT</text>')
    for k, (at, stk, outs, note) in enumerate(steps):
        a = (0.5 + k * per) / total
        b = (0.5 + (k + 1) * per) / total if k + 1 < n else 0.97
        g = f'<g opacity="0">{window(a, b, total)}'
        for j in range(4):
            x = 30 + j * 82
            g += f'<rect x="{x}" y="244" width="76" height="40" rx="7" fill="{PANEL}" stroke="{BORDER}"/>'
            if j < len(stk):
                g += f'<rect x="{x}" y="244" width="76" height="40" rx="7" fill="{GREEN}" fill-opacity=".22" stroke="{GREEN2}"/><text x="{x+38}" y="271" text-anchor="middle" font-size="18" font-weight="800" class="m">{stk[j]}</text>'
        g += f'<text x="470" y="268" font-size="15" class="m" style="fill:{FG}">{esc(names[prog[at]])}  <tspan style="fill:{GREEN2}">{esc(note)}</tspan></text>'
        for j, v in enumerate(outs):
            g += f'<text x="720" y="{262 + j*24}" font-size="18" font-weight="800" class="m" style="fill:{AMBER}">{v}</text>'
        g += '</g>'
        out_svg.append(g)
    out_svg.append(f'<text x="30" y="{H-34}" font-size="12.5" class="mut" style="fill:{MUTED}">Jnz pops the top and jumps when it is not zero — that is the whole loop: 3, 2, 1, then fall through to Halt.</text>')
    out_svg.append(f'<text x="30" y="{H-14}" font-size="12.5" class="mut" style="fill:{MUTED}">An enum for opcodes, a struct with methods for the machine, match to dispatch, a pointer to the code. About 30 lines.</text>')
    put("vm.svg", svg(W, H, "Bytecode VM trace", "The program counter walks through the bytecode while the stack grows and shrinks and 3, 2, 1 are printed.", "\n".join(out_svg)))
    return len(steps)


# ───────────────────────────────────────────── 12. macros
def macros():
    W, H = 900, 360
    total = 12.0
    out = [card(W, H), header("CHAPTER 11 · THE PREPROCESSOR", "Macros are text substitution that happens before the compiler sees your code", W)]
    stages = [(30, "you write", "SQUARE(3 + 4)", BLUE), (330, "preprocessor emits", "((3 + 4) * (3 + 4))", AMBER), (690, "program prints", "49", GREEN)]
    for x, lab, txt, c in stages:
        w = 200 if x != 330 else 300
        w = 270 if x == 330 else (270 if x == 30 else 170)
        out.append(f'<rect x="{x}" y="96" width="{w}" height="76" rx="12" fill="{PANEL}" stroke="{c}" stroke-width="1.6"/>')
        out.append(f'<text x="{x+14}" y="118" font-size="11.5" class="m" letter-spacing="1" style="fill:{MUTED}">{lab.upper()}</text>')
        out.append(mono(x + 14, 154, txt, 19, FG))
    out.append(line("M302 134 H328", MUTED, 2)); out.append(line("M602 134 H688", MUTED, 2))
    out.append(dot("M302 134 H328", 2.4, 0) + dot("M602 134 H688", 2.4, 1.2))
    out.append(f'<text x="330" y="200" font-size="12.5" class="mut" style="fill:{MUTED}">#define SQUARE(x) ((x) * (x))   — the extra parentheses are why 3 + 4 is safe</text>')
    # conditional
    out.append(f'<text x="30" y="242" font-size="12" class="m" letter-spacing="1.5" style="fill:{MUTED}">#if — ONE BRANCH SURVIVES</text>')
    out.append(f'<rect x="30" y="254" width="130" height="46" rx="10" fill="{PANEL}" stroke="{BLUE}"/><text x="95" y="283" text-anchor="middle" font-size="14" font-weight="700" class="m">#if DEBUG</text>')
    out.append(f'<rect x="300" y="250" width="250" height="26" rx="8" fill="{PANEL}" stroke="{GREEN}"/>' + mono(312, 268, 'println("debug build");', 12.5, GREEN2))
    out.append(f'<rect x="300" y="282" width="250" height="26" rx="8" fill="{PANEL}" stroke="{DIM}" stroke-dasharray="4 4"/>' + mono(312, 300, 'println("release build");', 12.5, DIM))
    out.append(f'<path d="M160 277 C230 277 230 263 300 263" fill="none" stroke="{GREEN2}" stroke-width="2"/>')
    out.append(f'<path d="M160 277 C230 277 230 295 300 295" fill="none" stroke="{DIM}" stroke-width="1.5" stroke-dasharray="4 4"/>')
    out.append(dot("M160 277 C230 277 230 263 300 263", 2.0, 0.3))
    out.append(f'<text x="580" y="268" font-size="13" style="fill:{GREEN2}">#define DEBUG 1  → kept</text><text x="580" y="298" font-size="13" class="mut" style="fill:{DIM}">#else branch → never compiled</text>')
    out.append(f'<text x="30" y="{H-16}" font-size="12" class="mut" style="fill:{MUTED}">Also: function-like macros, #x stringify, a ## b paste, variadic (…, __VA_ARGS__), __LINE__ / __FILE__, #include, #error.</text>')
    put("macros.svg", svg(W, H, "Macro expansion and conditional compilation", "SQUARE(3 + 4) expands to ((3 + 4) * (3 + 4)) and prints 49; an #if keeps one branch.", "\n".join(out), arrow_defs(MUTED)))


# ───────────────────────────────────────────── 13. syscall
def syscall():
    W, H = 900, 330
    out = [card(W, H), header("CHAPTER 12 · SYSTEMS", "No libc in the middle: a system call goes straight to the kernel", W, "Linux x86-64")]
    out.append(f'<rect x="30" y="100" width="230" height="110" rx="12" fill="{PANEL}" stroke="{GREEN}" stroke-width="1.6"/>')
    out.append(f'<text x="46" y="126" font-size="12" class="m" letter-spacing="1.2" style="fill:{MUTED}">YOUR PROGRAM</text>')
    out.append(mono(46, 156, "syscall(1, 1, msg,", 13.5)); out.append(mono(46, 178, "        len);", 13.5))
    # registers
    out.append(f'<rect x="330" y="100" width="230" height="110" rx="12" fill="{PANEL}" stroke="{AMBER}" stroke-width="1.6"/>')
    out.append(f'<text x="346" y="126" font-size="12" class="m" letter-spacing="1.2" style="fill:{MUTED}">CPU REGISTERS</text>')
    for i, (r, v) in enumerate((("rax", "1   (write)"), ("rdi", "1   (stdout)"), ("rsi", "msg"), ("rdx", "len"))):
        out.append(mono(346 + (i % 2) * 112, 156 + (i // 2) * 24, f"{r}={v}" if False else r, 13, AMBER))
        out.append(mono(346 + (i % 2) * 112 + 34, 156 + (i // 2) * 24, v.split()[0], 13, FG))
    out.append(f'<rect x="630" y="100" width="240" height="110" rx="12" fill="{PANEL}" stroke="{BLUE}" stroke-width="1.6"/>')
    out.append(f'<text x="646" y="126" font-size="12" class="m" letter-spacing="1.2" style="fill:{MUTED}">LINUX KERNEL</text>')
    out.append(mono(646, 156, "sys_write(fd, buf, n)", 13.5, FG)); out.append(mono(646, 180, "→ terminal / file / pipe", 12.5, MUTED))
    p1, p2 = "M262 155 H328", "M562 155 H628"
    out.append(line(p1, GREEN, 2) + line(p2, BLUE, 2))
    out.append(dot(p1, 2.2, 0) + dot(p2, 2.2, 1.1, BLUE2))
    out.append(f'<text x="295" y="146" text-anchor="middle" font-size="11" class="m" style="fill:{GREEN2}">load</text><text x="595" y="146" text-anchor="middle" font-size="11" class="m" style="fill:{BLUE2}">syscall</text>')
    # crossed-out libc
    out.append(f'<rect x="330" y="244" width="230" height="40" rx="10" fill="none" stroke="{DIM}" stroke-dasharray="4 4"/>' + mono(445, 269, "libc  ·  loader  ·  runtime", 12.5, DIM, "middle"))
    out.append(f'<path d="M340 250 L550 278" stroke="{RED}" stroke-width="2" stroke-linecap="round" opacity="0"><animate attributeName="opacity" values="0;1;1" keyTimes="0;.3;1" dur="1.2s" fill="freeze"/></path>')
    out.append(f'<text x="30" y="260" font-size="13">Output: <tspan class="m" style="fill:{GREEN2}">written by a raw system call</tspan></text>')
    out.append(f'<text x="30" y="{H-14}" font-size="12" class="mut" style="fill:{MUTED}">Also: atomic_add / atomic_xchg / atomic_cas, fnaddr + callp, inb/outb, rdtsc, and raw pointers for memory-mapped hardware.</text>')
    put("syscall.svg", svg(W, H, "A raw system call", "The program loads registers and executes syscall; the kernel performs the write, with no libc in between.", "\n".join(out), arrow_defs(GREEN)))


if __name__ == "__main__":
    roadmap(); anatomy(); types(); precedence(); flow(); callstack(); memory(); structs(); errors(); heap(); n = vm(); macros(); syscall()
    print("vm steps:", n)
