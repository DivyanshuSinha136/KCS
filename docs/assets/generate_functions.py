#!/usr/bin/env python3
"""Generates the animated SVGs used by FUNCTION.md.  Run:  python3 docs/assets/generate_functions.py

Pure SMIL + CSS animation (no JavaScript), so GitHub renders them inside <img>.  Output goes to docs/assets/functions/.
"""
import math, os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "functions")
os.makedirs(OUT, exist_ok=True)

BG, PANEL, BORDER = "#0d1117", "#161b22", "#30363d"
FG, MUTED, DIM = "#e6edf3", "#8b949e", "#6e7681"
GREEN, GREEN2, TEAL = "#3fb950", "#7ee787", "#2dd4bf"
AMBER, BLUE, BLUE2, RED, PURPLE, ORANGE = "#f0b429", "#58a6ff", "#a5d6ff", "#ff7b72", "#d2a8ff", "#f0883e"
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace'
SANS = '-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif'
CSS = f"text{{font-family:{SANS};fill:{FG}}}.m{{font-family:{MONO}}}.mut{{fill:{MUTED}}}@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}"


def svg(w, h, title, desc, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">\n'
            f'<title id="t">{esc(title)}</title>\n<desc id="d">{esc(desc)}</desc>\n<defs>{defs}</defs>\n<style>{CSS}</style>\n{body}\n</svg>\n')


def write(name, content):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print("wrote", name)


def card(w, h, r=16):
    return f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="{r}" fill="{BG}" stroke="{BORDER}"/>'


def anim(attr, values, dur, extra=""):
    return f'<animate attributeName="{attr}" values="{values}" dur="{dur}s" repeatCount="indefinite" {extra}/>'


# ───────────────────────────────────────────────────────────────── category icons (96×96)
def icon_body(kind, c):
    """The glyph of one icon, drawn in a 96×96 box, in colour c."""
    if kind == "output":  # terminal with blinking cursor
        return (f'<rect x="16" y="22" width="64" height="52" rx="8" fill="none" stroke="{c}" stroke-width="3"/>'
                f'<path d="M26 40 L38 48 L26 56" fill="none" stroke="{c}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<rect x="44" y="53" width="16" height="4" rx="2" fill="{c}">{anim("opacity", "1;1;0;0", 1.2)}</rect>'
                f'<rect x="44" y="40" width="26" height="4" rx="2" fill="{c}" opacity=".5">{anim("width", "0;26;26;0", 3.6)}</rect>')
    if kind == "convert":  # two arrows swapping
        return (f'<path d="M20 38 H68 M60 28 L70 38 L60 48" fill="none" stroke="{c}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<path d="M76 58 H28 M36 48 L26 58 L36 68" fill="none" stroke="{GREEN2}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<circle r="3.5" fill="{FG}"><animateMotion dur="2.4s" repeatCount="indefinite" path="M20 38 H68"/></circle>'
                f'<circle r="3.5" fill="{FG}"><animateMotion dur="2.4s" begin="1.2s" repeatCount="indefinite" path="M76 58 H28"/></circle>')
    if kind == "assert":  # shield with check
        return (f'<path d="M48 14 L76 24 V46 C76 62 64 74 48 82 C32 74 20 62 20 46 V24 Z" fill="none" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/>'
                f'<path d="M34 48 L44 58 L63 36" fill="none" stroke="{GREEN2}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="50" stroke-dashoffset="50">'
                f'<animate attributeName="stroke-dashoffset" values="50;0;0;50" keyTimes="0;.35;.85;1" dur="3s" repeatCount="indefinite"/></path>')
    if kind == "math":  # plus / minus / times / divide in a 2×2 grid, pulsing in turn
        cells = [(22, 22, "M30 28 V44 M22 36 H38"), (54, 22, "M54 36 H70"), (22, 54, "M28 58 L40 70 M40 58 L28 70"), (54, 54, "M54 66 H70 M62 58 V58.1 M62 74 V74.1")]
        out = []
        for i, (x, y, d) in enumerate(cells):
            out.append(f'<g><rect x="{x}" y="{y}" width="26" height="26" rx="6" fill="none" stroke="{c}" stroke-width="2.5"/>'
                       f'<path d="{d}" fill="none" stroke="{c}" stroke-width="3.5" stroke-linecap="round"/>'
                       f'<rect x="{x}" y="{y}" width="26" height="26" rx="6" fill="{c}" opacity="0">'
                       f'<animate attributeName="opacity" values="0;.28;0;0" keyTimes="{i*.25:.2f};{i*.25+.08:.2f};{i*.25+.2:.2f};1" dur="3.2s" repeatCount="indefinite"/></rect></g>')
        return "".join(out)
    if kind == "trig":  # sine wave with travelling dot
        pts = " ".join(f"{14 + i * 2:.0f},{48 - 22 * math.sin(i / 40 * 2 * math.pi):.1f}" for i in range(0, 41))
        path = "M" + pts.replace(" ", " L")
        return (f'<path d="M14 48 H82" stroke="{DIM}" stroke-width="1.5" stroke-dasharray="3 3"/>'
                f'<path d="{path}" fill="none" stroke="{c}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<circle r="5" fill="{FG}"><animateMotion dur="3s" repeatCount="indefinite" path="{path}"/></circle>')
    if kind == "memory":  # heap blocks allocated and freed
        out = []
        for i in range(4):
            x = 14 + i * 18
            out.append(f'<rect x="{x}" y="34" width="14" height="28" rx="3" fill="{c}" opacity=".25" stroke="{c}" stroke-width="2.5">'
                       f'<animate attributeName="opacity" values=".15;.9;.9;.15" keyTimes="0;{.1+i*.12:.2f};{.6+i*.08:.2f};1" dur="4s" repeatCount="indefinite"/></rect>')
        out.append(f'<path d="M14 72 H82" stroke="{DIM}" stroke-width="2"/>')
        out.append(f'<path d="M48 20 V28 M44 24 L48 28 L52 24" fill="none" stroke="{GREEN2}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">'
                   f'<animate attributeName="opacity" values="1;0;1" dur="2s" repeatCount="indefinite"/></path>')
        return "".join(out)
    if kind == "strings":  # beads on a string
        out = [f'<path d="M12 48 H84" stroke="{c}" stroke-width="2.5"/>']
        for i, ch in enumerate("abcd"):
            x = 22 + i * 17
            out.append(f'<g><rect x="{x-8}" y="36" width="16" height="24" rx="5" fill="{PANEL}" stroke="{c}" stroke-width="2.5"/>'
                       f'<text x="{x}" y="53" text-anchor="middle" font-size="14" font-weight="700" class="m" style="fill:{c}">{ch}</text>'
                       f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -6;0 0;0 0" keyTimes="0;{.1+i*.15:.2f};{.3+i*.15:.2f};1" dur="3s" repeatCount="indefinite"/></g>')
        return "".join(out)
    if kind == "ctype":  # "Aa" with scanning bar
        return (f'<text x="48" y="60" text-anchor="middle" font-size="40" font-weight="800" style="fill:{c}">Aa</text>'
                f'<rect x="12" y="24" width="72" height="48" rx="8" fill="none" stroke="{DIM}" stroke-width="2" stroke-dasharray="4 4"/>'
                f'<rect x="12" y="24" width="4" height="48" rx="2" fill="{GREEN2}"><animate attributeName="x" values="12;80;12" dur="3.2s" repeatCount="indefinite"/></rect>')
    if kind == "arrays":  # bars sorting
        hs = [30, 52, 18, 44, 36]
        out = []
        for i, h in enumerate(hs):
            x = 16 + i * 14
            ordered = sorted(hs)[i]
            out.append(f'<rect x="{x}" y="{76-h}" width="10" height="{h}" rx="2.5" fill="{c}">'
                       f'<animate attributeName="height" values="{h};{h};{ordered};{ordered};{h}" keyTimes="0;.2;.5;.8;1" dur="4.5s" repeatCount="indefinite"/>'
                       f'<animate attributeName="y" values="{76-h};{76-h};{76-ordered};{76-ordered};{76-h}" keyTimes="0;.2;.5;.8;1" dur="4.5s" repeatCount="indefinite"/></rect>')
        return "".join(out)
    if kind == "process":  # power button / gear-ish ring with sweeping tick (clock)
        return (f'<circle cx="48" cy="48" r="28" fill="none" stroke="{c}" stroke-width="3.5"/>'
                f'<path d="M48 48 V28" stroke="{FG}" stroke-width="3.5" stroke-linecap="round"><animateTransform attributeName="transform" type="rotate" from="0 48 48" to="360 48 48" dur="6s" repeatCount="indefinite"/></path>'
                f'<path d="M48 48 L62 54" stroke="{c}" stroke-width="3.5" stroke-linecap="round"><animateTransform attributeName="transform" type="rotate" from="0 48 48" to="360 48 48" dur="36s" repeatCount="indefinite"/></path>'
                f'<circle cx="48" cy="48" r="3" fill="{FG}"/>')
    if kind == "blang":  # a "B" with word cells
        return (f'<text x="30" y="64" text-anchor="middle" font-size="46" font-weight="800" style="fill:{c}">B</text>'
                + "".join(f'<rect x="{50+i*0}" y="{26+i*14}" width="30" height="10" rx="3" fill="none" stroke="{c}" stroke-width="2.5"/>'
                          f'<rect x="{50}" y="{26+i*14}" width="30" height="10" rx="3" fill="{c}" opacity="0"><animate attributeName="opacity" values="0;.55;0;0" keyTimes="{i*.2:.2f};{i*.2+.1:.2f};{i*.2+.25:.2f};1" dur="3s" repeatCount="indefinite"/></rect>' for i in range(3)))
    if kind == "const":  # pi
        return (f'<text x="48" y="66" text-anchor="middle" font-size="58" font-weight="700" style="fill:{c}">π</text>'
                f'<circle cx="48" cy="48" r="34" fill="none" stroke="{DIM}" stroke-width="2" stroke-dasharray="3 5"><animateTransform attributeName="transform" type="rotate" from="0 48 48" to="360 48 48" dur="14s" repeatCount="indefinite"/></circle>')
    if kind == "fn":  # f(x)
        return f'<text x="48" y="62" text-anchor="middle" font-size="34" font-style="italic" font-weight="700" class="m" style="fill:{c}">ƒ()</text>'
    raise KeyError(kind)


ICONS = [("output", GREEN2), ("convert", TEAL), ("assert", RED), ("math", AMBER), ("trig", PURPLE), ("memory", BLUE),
         ("strings", ORANGE), ("ctype", BLUE2), ("arrays", GREEN), ("process", AMBER), ("blang", PURPLE), ("const", TEAL)]


def icons():
    for kind, c in ICONS:
        body = f'<rect x=".5" y=".5" width="95" height="95" rx="22" fill="{PANEL}" stroke="{BORDER}"/><rect x=".5" y=".5" width="95" height="95" rx="22" fill="{c}" opacity=".06"/>' + icon_body(kind, c)
        write(f"icon-{kind}.svg", svg(96, 96, f"{kind} icon", f"Animated icon for the {kind} group of built-in functions.", body))


# ───────────────────────────────────────────────────────────────── hero banner
def hero():
    W, H = 900, 300
    names = ["println", "alloc", "qsort", "sqrt", "strlen", "f\"{x}\"", "printf", "pow", "memcpy", "assert", "sin", "reduce", "itoa", "bsearch", "clamp", "atof"]
    out = [card(W, H, 18),
           f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#glow)"/>']
    cols = [GREEN2, BLUE, AMBER, PURPLE, TEAL, ORANGE]
    for i, n in enumerate(names):
        x = 30 + (i * 137) % 820
        y0 = 40 + (i * 53) % 220
        c = cols[i % len(cols)]
        dur = 7 + (i % 5)
        dx = 18 + (i % 4) * 6
        out.append(f'<text x="{x}" y="{y0}" font-size="{13 + i % 3 * 2}" class="m" style="fill:{c}" opacity=".30">{esc(n)}'
                   f'<animateTransform attributeName="transform" type="translate" values="0 0;{dx} -10;0 0" dur="{dur}s" repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1"/>'
                   f'<animate attributeName="opacity" values=".12;.42;.12" dur="{dur}s" repeatCount="indefinite"/></text>')
    out.append(f'<rect x="250" y="62" width="400" height="176" rx="18" fill="{BG}" fill-opacity=".86" stroke="{BORDER}"/>')
    out.append(f'<text x="450" y="104" text-anchor="middle" font-size="12" class="m" letter-spacing="3.5" style="fill:{GREEN}">KINGCOBRA · NATIVE</text>')
    out.append(f'<text x="450" y="152" text-anchor="middle" font-size="40" font-weight="800">Built-in functions</text>')
    out.append(f'<text x="450" y="182" text-anchor="middle" font-size="15" class="mut" style="fill:{MUTED}">compiled into kcs · no libc · pay only for what you call</text>')
    out.append(f'<rect x="300" y="204" width="300" height="3" rx="1.5" fill="{BORDER}"/><rect x="300" y="204" width="90" height="3" rx="1.5" fill="url(#bar)">'
               f'<animate attributeName="x" values="300;510;300" dur="3.6s" repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1"/></rect>')
    defs = (f'<radialGradient id="glow" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="{GREEN}" stop-opacity=".16"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="bar"><stop offset="0" stop-color="{GREEN}" stop-opacity="0"/><stop offset=".5" stop-color="{GREEN2}"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></linearGradient>')
    write("hero.svg", svg(W, H, "KingCobra built-in functions", "Animated banner with function names drifting behind the title: Built-in functions.", "\n".join(out), defs))


# ───────────────────────────────────────────────────────────────── overview grid
GROUPS = [("output", "Output & formatting", "print println printf sprintf", 12, GREEN2), ("convert", "Conversion & types", "str int float len typeof", 5, TEAL),
          ("assert", "Assertions & errors", "assert assert_eq error", 3, RED), ("math", "Numbers & rounding", "abs min max clamp sqrt floor", 12, AMBER),
          ("trig", "Exponentials & trig", "pow exp log sin cos atan2", 13, PURPLE), ("memory", "Memory", "alloc free realloc mem_stats", 15, BLUE),
          ("strings", "Strings & parsing", "strlen strcmp strstr atoi itoa", 15, ORANGE), ("ctype", "Characters", "isalpha toupper ord chr", 15, BLUE2),
          ("arrays", "Arrays", "qsort bsearch sum reduce", 9, GREEN), ("process", "Input, time & process", "input clock rand exit", 8, AMBER),
          ("blang", "B-language helpers", "char lchar getvec buffer", 6, PURPLE), ("const", "Constants", "EOF INT_MAX M_PI NULL", 15, TEAL)]


def overview():
    W, cw, ch, gap = 900, 207, 112, 14
    rows = 3
    H = 28 + rows * (ch + gap)
    out = [card(W, H, 16)]
    for i, (k, title, sample, n, c) in enumerate(GROUPS):
        r, col = divmod(i, 4)
        x, y = 15 + col * (cw + gap), 20 + r * (ch + gap)
        b = 0.08 * i
        out.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{b:.2f}s" dur=".5s" fill="freeze"/>'
                   f'<animateTransform attributeName="transform" type="translate" from="0 8" to="0 0" begin="{b:.2f}s" dur=".5s" fill="freeze"/>'
                   f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="12" fill="{PANEL}" stroke="{BORDER}"/>'
                   f'<rect x="{x}" y="{y}" width="{cw}" height="3" rx="1.5" fill="{c}" opacity=".9"/>'
                   f'<circle cx="{x+30}" cy="{y+36}" r="18" fill="{c}" opacity=".14"><animate attributeName="r" values="18;21;18" dur="{3+i%3}s" repeatCount="indefinite"/></circle>'
                   f'<text x="{x+30}" y="{y+43}" text-anchor="middle" font-size="19" font-weight="800" style="fill:{c}">{n}</text>'
                   f'<text x="{x+58}" y="{y+34}" font-size="13.5" font-weight="700">{esc(title)}</text>'
                   f'<text x="{x+58}" y="{y+51}" font-size="10.5" class="mut" style="fill:{MUTED}">in this group</text>'
                   f'<text x="{x+16}" y="{y+84}" font-size="11" class="m" style="fill:{MUTED}">{esc(sample)}</text></g>')
    write("overview.svg", svg(W, H, "Overview of built-in function groups", "A grid of twelve tiles, one per group of built-in functions, each with a count and sample names.", "\n".join(out)))


# ───────────────────────────────────────────────────────────────── print: the static type picks the format
def formats():
    W, H = 900, 330
    rows = [("int", "42", "42", BLUE), ("u64", "18446744073709551615", "18446744073709551615", BLUE), ("float", "0.1 + 0.2", "0.3", AMBER),
            ("bool", "true", "true", GREEN2), ("string", "\"hi\"", "hi", TEAL), ("*u8 = null", "null", "null", RED),
            ("int[3]", "xs", "[1, 2, 3]", PURPLE), ("struct P", "p", "P { x: 1, y: 2.5 }", ORANGE)]
    out = [card(W, H, 16),
           f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">print / println</text>',
           f'<text x="30" y="58" font-size="19" font-weight="700">The static type of each argument picks its format</text>']
    for i, (ty, expr, res, c) in enumerate(rows):
        y = 82 + i * 30
        b = 0.15 * i
        out.append(f'<g opacity="0"><animate attributeName="opacity" values="0;1;1;0" keyTimes="{b/6:.3f};{b/6+.03:.3f};.94;1" dur="9s" repeatCount="indefinite"/>'
                   f'<rect x="30" y="{y}" width="110" height="24" rx="6" fill="{c}" opacity=".15" stroke="{c}" stroke-opacity=".6"/>'
                   f'<text x="85" y="{y+16.5}" text-anchor="middle" font-size="12" class="m" style="fill:{c}">{esc(ty)}</text>'
                   f'<text x="158" y="{y+16.5}" font-size="12.5" class="m">{esc(expr)}</text>'
                   f'<path d="M420 {y+12} H470 M462 {y+7} L470 {y+12} L462 {y+17}" fill="none" stroke="{MUTED}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
                   f'<rect x="486" y="{y}" width="384" height="24" rx="6" fill="{PANEL}" stroke="{BORDER}"/>'
                   f'<text x="498" y="{y+16.5}" font-size="12.5" class="m" style="fill:{GREEN2}">{esc(res)}</text></g>')
    write("formats.svg", svg(W, H, "print formatting by static type", "Eight argument types and how print renders each one.", "\n".join(out)))


# ───────────────────────────────────────────────────────────────── memory lifecycle
def memory():
    W, H = 900, 300
    out = [card(W, H, 16),
           f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">alloc · free · is_freed</text>',
           f'<text x="30" y="58" font-size="19" font-weight="700">Zeroed on alloc, quarantined on free, double frees caught</text>']
    T = 12.0
    # stages: heap lane, in-use lane, quarantine lane
    lanes = [("free list", 100, MUTED), ("live", 400, GREEN2), ("quarantine", 700, AMBER)]
    for name, x, c in lanes:
        out.append(f'<rect x="{x-80}" y="100" width="160" height="120" rx="14" fill="{PANEL}" stroke="{c}" stroke-opacity=".7"/>')
        out.append(f'<text x="{x}" y="124" text-anchor="middle" font-size="12.5" font-weight="700" style="fill:{c}">{esc(name)}</text>')
    out.append(f'<path d="M185 160 H315 M307 154 L315 160 L307 166" fill="none" stroke="{MUTED}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
    out.append(f'<text x="250" y="148" text-anchor="middle" font-size="11.5" class="m" style="fill:{MUTED}">alloc(n)</text>')
    out.append(f'<path d="M485 160 H615 M607 154 L615 160 L607 166" fill="none" stroke="{MUTED}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>')
    out.append(f'<text x="550" y="148" text-anchor="middle" font-size="11.5" class="m" style="fill:{MUTED}">free(p)</text>')
    out.append(f'<path d="M700 228 C700 262 130 262 100 232 M108 240 L100 230 L112 228" fill="none" stroke="{MUTED}" stroke-width="1.6" stroke-dasharray="4 4" stroke-linecap="round" stroke-linejoin="round"/>')
    out.append(f'<text x="400" y="272" text-anchor="middle" font-size="11.5" style="fill:{MUTED}">the quarantine holds 4096 blocks (64 on bare metal); the oldest block is then reused</text>')
    # blocks travelling
    for i in range(3):
        dly = i * 1.6
        out.append(f'<rect width="30" height="30" rx="6" fill="{GREEN2}" opacity="0" stroke="{BG}">'
                   f'<animate attributeName="opacity" values="0;1;1;1;1;0" keyTimes="0;.04;.35;.5;.92;1" dur="{T}s" begin="{dly}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="x" values="85;385;385;685;685;685" keyTimes="0;.28;.35;.55;.92;1" dur="{T}s" begin="{dly}s" repeatCount="indefinite" calcMode="spline" keySplines=".4 0 .2 1;0 0 1 1;.4 0 .2 1;0 0 1 1;0 0 1 1"/>'
                   f'<animate attributeName="y" values="{150+i*0};{150+i*0};{150+i*0};{150+i*0};{150+i*0};{150+i*0}" dur="{T}s" begin="{dly}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="fill" values="{GREEN2};{GREEN2};{GREEN2};{AMBER};{AMBER};{AMBER}" keyTimes="0;.28;.35;.55;.92;1" dur="{T}s" begin="{dly}s" repeatCount="indefinite"/></rect>')
    out.append(f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;.58;.62;.8;.84;1" dur="{T}s" repeatCount="indefinite"/>'
               f'<rect x="630" y="190" width="140" height="22" rx="6" fill="{RED}" opacity=".18" stroke="{RED}"/>'
               f'<text x="700" y="205" text-anchor="middle" font-size="11" class="m" style="fill:{RED}">free(p) again → exit 70</text></g>')
    write("memory.svg", svg(W, H, "Heap lifecycle", "Blocks move from the free list to live memory and then into a quarantine, where a second free is detected.", "\n".join(out)))


# ───────────────────────────────────────────────────────────────── pay only for what you call
def shake():
    W, H = 900, 250
    out = [card(W, H, 16),
           f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">NO DEAD WEIGHT</text>',
           f'<text x="30" y="58" font-size="19" font-weight="700">builtins.kc is added only when you call one — and only what you use is emitted</text>']
    n = 48
    cols = 16
    for i in range(n):
        r, c = divmod(i, cols)
        x, y = 40 + c * 34, 88 + r * 34
        used = i in (3, 21, 40)
        d = 0.04 * i
        if used:
            out.append(f'<rect x="{x}" y="{y}" width="26" height="26" rx="6" fill="{GREEN2}" opacity=".9"/>')
        else:
            out.append(f'<rect x="{x}" y="{y}" width="26" height="26" rx="6" fill="{PANEL}" stroke="{BORDER}">'
                       f'<animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;.15;.4;.85;1" dur="8s" begin="{d:.2f}s" repeatCount="indefinite"/></rect>')
    out.append(f'<text x="600" y="120" font-size="13" class="mut" style="fill:{MUTED}">256 functions in the library</text>')
    out.append(f'<text x="600" y="152" font-size="40" font-weight="800" style="fill:{GREEN2}">4 KB</text>')
    out.append(f'<text x="600" y="176" font-size="13" class="mut" style="fill:{MUTED}">a complete <tspan class="m" style="fill:{FG}">println("hi")</tspan> executable</text>')
    out.append(f'<text x="600" y="204" font-size="12" class="mut" style="fill:{MUTED}">no libc · no loader · no dependencies</text>')
    write("shake.svg", svg(W, H, "Only used functions are emitted", "A grid of built-in functions fades away except the three the program calls; the executable is 4 KB.", "\n".join(out)))


if __name__ == "__main__":
    icons(); hero(); overview(); formats(); memory(); shake()
