#!/usr/bin/env python3
"""Generates the animated SVGs used by STRING.md (banner, byte layout, where text lives, equality, f-strings, UTF-8,
toolkit map, ownership, icons).   Run:  python3 docs/assets/generate_string.py

Pure SMIL animation, no JavaScript, so GitHub renders every file inside <img>.  Output: docs/assets/cli/.
"""
import os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "string")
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


def arrow(x1, y1, x2, y2, c, w=2.2):
    import math
    a = math.atan2(y2 - y1, x2 - x1)
    hx, hy = x2 - 9 * math.cos(a), y2 - 9 * math.sin(a)
    px, py = -math.sin(a) * 5, math.cos(a) * 5
    return (f'<path d="M{x1} {y1} L{hx:.1f} {hy:.1f}" stroke="{c}" stroke-width="{w}" fill="none" stroke-dasharray="7 5"><animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.4s" repeatCount="indefinite"/></path>'
            f'<path d="M{x2} {y2} L{hx+px:.1f} {hy+py:.1f} L{hx-px:.1f} {hy-py:.1f} Z" fill="{c}"/>')



def hero():
    W, H = 900, 300
    out = [card(W, H, 18), f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#g)"/>']
    cellsx = list("KingCobra") + ["\\0"]
    for i, ch in enumerate(cellsx):
        x = 40 + i * 84
        c = [GREEN2, BLUE, PURPLE, AMBER][i % 4]
        for yy in (30, 236):
            out.append(f'<g opacity=".4"><rect x="{x}" y="{yy}" width="68" height="36" rx="9" fill="{c}" fill-opacity=".14" stroke="{c}"/><text x="{x+34}" y="{yy+24}" text-anchor="middle" font-size="16" font-weight="800" class="m" style="fill:{c}">{esc(ch)}</text><animate attributeName="opacity" values=".15;.65;.15" dur="4s" begin="{i*.3}s" repeatCount="indefinite"/></g>')
    out.append(f'<rect x="150" y="70" width="600" height="160" rx="18" fill="{BG}" fill-opacity=".95" stroke="{BORDER}"/>')
    out.append(f'<text x="450" y="102" text-anchor="middle" font-size="12" class="m" letter-spacing="3.5" style="fill:{GREEN}">KINGCOBRA · TEXT AS BYTES</text>')
    out.append(f'<text x="450" y="150" text-anchor="middle" font-size="40" font-weight="800">Strings</text>')
    out.append(f'<text x="450" y="178" text-anchor="middle" font-size="13.5" style="fill:{MUTED}">literals · f-strings · compare · slice · UTF-8 · memory</text>')
    out.append(f'<text x="450" y="212" text-anchor="middle" font-size="15" class="m" style="fill:{BLUE2}">var s = f"hello, {{name}}!";</text>')
    defs = f'<radialGradient id="g" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="{GREEN}" stop-opacity=".13"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>'
    write("hero.svg", svg(W, H, "KingCobra strings", "Animated banner: the letters of KingCobra and a terminating zero light up above and below the title.", "\n".join(out), defs))


def layout():
    W, H = 900, 340
    out = [card(W, H), label(W, "A STRING IS BYTES + A ZERO", 'var s = "hello";   s is a *u8 pointing at the first byte')]
    chars = ["h", "e", "l", "l", "o", "\\0"]
    codes = [104, 101, 108, 108, 111, 0]
    for i, (ch, cd) in enumerate(zip(chars, codes)):
        x = 140 + i * 110
        c = GREEN2 if i < 5 else RED
        out.append(f'<rect x="{x}" y="120" width="100" height="70" rx="10" fill="{c}" fill-opacity=".14" stroke="{c}"><animate attributeName="fill-opacity" values=".12;.55;.12;.12" keyTimes="0;.08;.18;1" dur="7s" begin="{i*1.0:.1f}s" repeatCount="indefinite"/></rect>')
        out.append(f'<text x="{x+50}" y="152" text-anchor="middle" font-size="24" font-weight="800" class="m">{esc(ch)}</text><text x="{x+50}" y="178" text-anchor="middle" font-size="13" class="m" style="fill:{MUTED}">{cd}</text>')
        out.append(f'<text x="{x+50}" y="210" text-anchor="middle" font-size="11.5" class="m" style="fill:{BLUE2}">s[{i}]</text>')
    out.append(f'<rect x="40" y="130" width="76" height="50" rx="10" fill="{PANEL}" stroke="{AMBER}"/><text x="78" y="160" text-anchor="middle" font-size="16" font-weight="800" class="m" style="fill:{AMBER}">s</text>')
    out.append(arrow(118, 155, 138, 155, AMBER))
    out.append(f'<path d="M140 230 H690" stroke="{GREEN2}"/><path d="M140 224 V236 M690 224 V236" stroke="{GREEN2}"/><text x="415" y="252" text-anchor="middle" font-size="13" class="m" style="fill:{GREEN2}">len(s) = strlen(s) = 5  (the zero is not counted)</text>')
    out.append(f'<text x="700" y="236" font-size="12.5" style="fill:{RED}">NUL: the end marker</text>')
    out.append(f'<text x="30" y="296" font-size="12.5" style="fill:{MUTED}">strlen walks the bytes until it meets the zero · a missing zero means "the string never ends" and reads on into other memory</text>')
    out.append(f'<text x="30" y="318" font-size="12.5" style="fill:{MUTED}">string and *u8 are the same type · a null string prints as null and has length 0</text>')
    write("layout.svg", svg(W, H, "String memory layout", "The five letters of hello as byte values 104 101 108 108 111 followed by a zero byte; s points at the first one.", "\n".join(out)))


def places():
    W, H = 900, 380
    out = [card(W, H), label(W, "WHERE TEXT LIVES", "Three homes, three sets of rules")]
    lanes = [("a literal", 'var s = "hello";', "read-only image", "s[0] = 'J';", "Segmentation fault (exit 139)", RED, "lock"),
             ("a byte array", 'var b: u8[16] = "hello";', "the stack — a private copy", "b[0] = 'J';", "works", GREEN2, "ok"),
             ("the heap", 'var d = strdup("hello");', "alloc / strdup / f-string / slice", "d[0] = 'J';  free(d);", "works, and you free it", BLUE, "ok")]
    for i, (n, code, home, act, res, c, k) in enumerate(lanes):
        x = 30 + i * 285
        out.append(f'<rect x="{x}" y="84" width="265" height="230" rx="14" fill="{PANEL}" stroke="{c}" stroke-opacity=".85"/><text x="{x+16}" y="112" font-size="15" font-weight="800" style="fill:{c}">{n}</text>')
        out.append(f'<text x="{x+16}" y="144" font-size="12" class="m">{esc(code)}</text><text x="{x+16}" y="168" font-size="12" style="fill:{MUTED}">{esc(home)}</text>')
        out.append(f'<rect x="{x+16}" y="186" width="233" height="46" rx="9" fill="{c}" fill-opacity=".1" stroke="{c}" stroke-opacity=".6"/><text x="{x+28}" y="214" font-size="12.5" class="m">{esc(act)}</text>')
        out.append(f'<text x="{x+16}" y="262" font-size="13" font-weight="700" style="fill:{c}">{esc(res)}</text>')
        if k == "lock":
            out.append(f'<g transform="translate({x+212} 100)"><rect x="0" y="10" width="24" height="18" rx="4" fill="{c}" fill-opacity=".3" stroke="{c}" stroke-width="2"/><path d="M5 10 V6 Q5 -2 12 -2 Q19 -2 19 6 V10" fill="none" stroke="{c}" stroke-width="2"><animate attributeName="opacity" values="1;.3;1" dur="2s" repeatCount="indefinite"/></path></g>')
    out.append(f'<text x="30" y="350" font-size="12.5" style="fill:{MUTED}">to change text, start from a copy: a u8 array, or strdup(literal)</text>')
    write("places.svg", svg(W, H, "Where text lives", "String literals are read-only, u8 arrays on the stack are writable copies, and heap strings are writable and must be freed.", "\n".join(out)))


def compare():
    W, H = 900, 340
    out = [card(W, H), label(W, "== COMPARES ADDRESSES", "Two strings with the same text are two different places")]
    out.append(f'<rect x="40" y="96" width="250" height="60" rx="12" fill="{PANEL}" stroke="{BLUE}"/><text x="58" y="122" font-size="13" class="m">a = "apple"</text><text x="58" y="144" font-size="11.5" class="m" style="fill:{MUTED}">address 0x…1000</text>')
    out.append(f'<rect x="40" y="186" width="250" height="60" rx="12" fill="{PANEL}" stroke="{PURPLE}"/><text x="58" y="212" font-size="13" class="m">b = strdup("apple")</text><text x="58" y="234" font-size="11.5" class="m" style="fill:{MUTED}">address 0x…7f40</text>')
    for yy, c in ((126, BLUE), (216, PURPLE)):
        out.append(arrow(292, yy, 360, 171, c))
    out.append(f'<rect x="362" y="136" width="230" height="70" rx="12" fill="{PANEL}" stroke="{RED}" stroke-width="2"/><text x="477" y="168" text-anchor="middle" font-size="16" font-weight="800" class="m" style="fill:{RED}">a == b  →  false</text><text x="477" y="190" text-anchor="middle" font-size="11.5" style="fill:{MUTED}">different addresses</text>')
    out.append(arrow(594, 171, 640, 171, GREEN2))
    out.append(f'<rect x="642" y="136" width="230" height="70" rx="12" fill="{PANEL}" stroke="{GREEN2}" stroke-width="2"/><text x="757" y="168" text-anchor="middle" font-size="16" font-weight="800" class="m" style="fill:{GREEN2}">strcmp(a, b) == 0</text><text x="757" y="190" text-anchor="middle" font-size="11.5" style="fill:{MUTED}">compares the bytes: true</text>')
    out.append(f'<text x="30" y="280" font-size="12.5" style="fill:{MUTED}">strcmp returns -1, 0 or 1 · the same goes for  a &lt; b  and  a != b : they compare addresses, never text</text>')
    out.append(f'<text x="30" y="302" font-size="12.5" style="fill:{MUTED}">two identical literals in one program may share an address, so == can look right by luck — do not rely on it</text>')
    write("compare.svg", svg(W, H, "String equality", "Two strings with the same text have different addresses, so == is false while strcmp returns 0.", "\n".join(out)))


def fstring():
    W, H = 900, 320
    out = [card(W, H), label(W, "f-STRINGS", "Text and expressions, glued into one new string")]
    parts = [('f"', DIM, 0), ("n = ", GREEN2, 1), ("{n}", AMBER, 2), (", sq = ", GREEN2, 1), ("{sq(n)}", AMBER, 2), ('"', DIM, 0)]
    x = 44
    for t, c, k in parts:
        w = len(t) * 15 + 14
        out.append(f'<rect x="{x}" y="96" width="{w}" height="44" rx="9" fill="{c}" fill-opacity="{.04 if k==0 else .16}" stroke="{c}" stroke-opacity="{.3 if k==0 else .9}"/><text x="{x+w/2}" y="125" text-anchor="middle" font-size="17" font-weight="700" class="m">{esc(t)}</text>')
        x += w + 6
    out.append(f'<text x="44" y="166" font-size="12" style="fill:{GREEN2}">text is copied</text><text x="330" y="166" font-size="12" style="fill:{AMBER}">expressions are evaluated and printed by their type</text>')
    out.append(arrow(450, 176, 450, 212, BLUE))
    out.append(f'<rect x="300" y="214" width="300" height="46" rx="12" fill="{PANEL}" stroke="{BLUE}" stroke-width="2"/><text x="450" y="243" text-anchor="middle" font-size="17" font-weight="800" class="m">n = 7, sq = 49</text>')
    out.append(f'<text x="30" y="296" font-size="12.5" style="fill:{MUTED}">the result is a heap string: free it when done · {{{{ and }}}} print literal braces · any expression, even a nested f-string</text>')
    write("fstring.svg", svg(W, H, "f-strings", "An f-string joins literal text and evaluated expressions into a new heap string.", "\n".join(out)))


def utf8():
    W, H = 900, 340
    out = [card(W, H), label(W, "UTF-8", "len() counts bytes, not characters")]
    items = [("h", ["68"], GREEN2), ("é", ["C3", "A9"], PURPLE), ("l", ["6C"], GREEN2), ("l", ["6C"], GREEN2), ("o", ["6F"], GREEN2), ("世", ["E4", "B8", "96"], AMBER)]
    x = 50
    for ch, bs, c in items:
        out.append(f'<text x="{x+ (len(bs)*62-6)/2}" y="112" text-anchor="middle" font-size="24" font-weight="800" style="fill:{c}">{ch}</text>')
        for j, b in enumerate(bs):
            out.append(f'<rect x="{x+j*62}" y="126" width="56" height="48" rx="8" fill="{c}" fill-opacity=".16" stroke="{c}"><animate attributeName="fill-opacity" values=".12;.5;.12" dur="5s" begin="{(x%7)*.2:.1f}s" repeatCount="indefinite"/></rect><text x="{x+j*62+28}" y="156" text-anchor="middle" font-size="14" font-weight="700" class="m">{b}</text>')
        out.append(f'<text x="{x+(len(bs)*62-6)/2}" y="194" text-anchor="middle" font-size="11" style="fill:{MUTED}">{len(bs)} byte{"s" if len(bs)>1 else ""}</text>')
        x += len(bs) * 62 + 12
    out.append(f'<text x="30" y="240" font-size="13.5" class="m">"héllo世": <tspan style="fill:{AMBER}">len = 9 bytes</tspan>, <tspan style="fill:{GREEN2}">6 characters</tspan></text>')
    out.append(f'<text x="30" y="268" font-size="12.5" style="fill:{MUTED}">ord("é") = 233 · chr(19990) = "世" · the lead byte tells the length: &lt; 0x80 → 1, &lt; 0xE0 → 2, &lt; 0xF0 → 3, else 4</text>')
    out.append(f'<text x="30" y="290" font-size="12.5" style="fill:{MUTED}">slicing and indexing work on bytes: cutting inside a character gives broken text</text>')
    write("utf8.svg", svg(W, H, "UTF-8", "The text héllo世 is six characters but nine bytes; é takes two bytes and 世 takes three.", "\n".join(out)))


def toolkit():
    W, H = 900, 440
    out = [card(W, H), label(W, "THE TOOLKIT", "Built in, no import needed")]
    groups = [("measure", GREEN2, ["len", "strlen"]), ("compare", RED, ["strcmp", "strncmp", "strcasecmp"]), ("search", BLUE, ["strchr", "strrchr", "strstr"]),
              ("build", AMBER, ['f""', "strcat", "strdup", "sprintf", "itoa", "str", "a[lo..hi]"]), ("parse", PURPLE, ["atoi", "atol", "strtol", "atof", "strtod", "int", "float"]),
              ("characters", TEAL, ["isalpha", "isdigit", "isspace", "toupper", "tolower", "ord", "chr"])]
    for i, (g, c, fns) in enumerate(groups):
        x = 30 + (i % 3) * 285
        y = 84 + (i // 3) * 160
        out.append(f'<rect x="{x}" y="{y}" width="265" height="146" rx="14" fill="{PANEL}" stroke="{c}" stroke-opacity=".8"/><text x="{x+16}" y="{y+26}" font-size="13.5" font-weight="800" style="fill:{c}">{g}</text>')
        cx, cy = x + 16, y + 42
        for j, f in enumerate(fns):
            w = len(f) * 8 + 16
            if cx + w > x + 255:
                cx = x + 16; cy += 30
            out.append(f'<rect x="{cx}" y="{cy}" width="{w}" height="24" rx="12" fill="{c}" fill-opacity=".12" stroke="{c}"><animate attributeName="fill-opacity" values=".08;.4;.08" dur="6s" begin="{(i*4+j)*.2:.2f}s" repeatCount="indefinite"/></rect><text x="{cx+w/2}" y="{cy+16}" text-anchor="middle" font-size="12" class="m">{esc(f)}</text>')
            cx += w + 6
    out.append(f'<text x="30" y="428" font-size="12" style="fill:{MUTED}">not built in (write them, see strutil.kc): starts_with · ends_with · trim · split · join · replace · upper · reverse</text>')
    write("toolkit.svg", svg(W, H, "String toolkit", "Functions for measuring, comparing, searching, building, parsing and classifying characters.", "\n".join(out)))


def ownership():
    W, H = 900, 330
    out = [card(W, H), label(W, "WHO FREES WHAT", "Anything that returns a new string is yours to free")]
    rows = [("literal  \"abc\"", "never free it", GREEN2, "static"), ("u8 array", "stack — gone at the end of the block", BLUE, "stack"),
            ("f\"..\"  strcat  strdup  sprintf  itoa  str  s[a..b]", "new heap string → free(s)", AMBER, "heap"), ("input()", "new heap string, null at end of input", AMBER, "heap")]
    for i, (a, b, c, k) in enumerate(rows):
        y = 84 + i * 54
        out.append(f'<rect x="30" y="{y}" width="840" height="44" rx="10" fill="{PANEL}" stroke="{c}" stroke-opacity=".7"/><circle cx="56" cy="{y+22}" r="9" fill="{c}"><animate attributeName="r" values="6;10;6" dur="{2.5+i*.4}s" repeatCount="indefinite"/></circle>')
        out.append(f'<text x="80" y="{y+27}" font-size="13" class="m">{esc(a)}</text><text x="560" y="{y+27}" font-size="12.5" style="fill:{c}">{esc(b)}</text>')
    out.append(f'<text x="30" y="316" font-size="12.5" style="fill:{MUTED}">measured: 1,000 f-strings never freed keep 64,000 bytes in use; freeing each one brings the count back to 0</text>')
    write("ownership.svg", svg(W, H, "String ownership", "Literals and arrays need no free; strings returned by f-strings, strcat, strdup, sprintf, itoa, str, slices and input are heap strings to free.", "\n".join(out)))


def icon(kind, c):
    if kind == "text":
        return f'<text x="48" y="62" text-anchor="middle" font-size="38" font-weight="800" style="fill:{c}">Aa<animate attributeName="opacity" values="1;.5;1" dur="2.4s" repeatCount="indefinite"/></text>'
    if kind == "quote":
        return f'<path d="M20 58 V40 Q20 26 34 24 M50 58 V40 Q50 26 64 24" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round"/><rect x="14" y="44" width="22" height="22" rx="5" fill="{c}" fill-opacity=".25" stroke="{c}" stroke-width="3"/><rect x="46" y="44" width="22" height="22" rx="5" fill="{c}" fill-opacity=".25" stroke="{c}" stroke-width="3"><animate attributeName="fill-opacity" values=".15;.6;.15" dur="2s" repeatCount="indefinite"/></rect>'
    if kind == "scissors":
        return f'<circle cx="28" cy="68" r="10" fill="none" stroke="{c}" stroke-width="4"/><circle cx="68" cy="68" r="10" fill="none" stroke="{c}" stroke-width="4"/><path d="M34 60 L66 16 M62 60 L30 16" stroke="{c}" stroke-width="4" stroke-linecap="round"><animate attributeName="opacity" values="1;.4;1" dur="1.6s" repeatCount="indefinite"/></path>'
    if kind == "magnify":
        return f'<circle cx="42" cy="42" r="22" fill="none" stroke="{c}" stroke-width="4"><animate attributeName="r" values="20;24;20" dur="2.4s" repeatCount="indefinite"/></circle><path d="M58 58 L80 80" stroke="{c}" stroke-width="5" stroke-linecap="round"/>'
    if kind == "globe":
        return f'<circle cx="48" cy="48" r="30" fill="{c}" fill-opacity=".12" stroke="{c}" stroke-width="3.5"/><ellipse cx="48" cy="48" rx="13" ry="30" fill="none" stroke="{c}" stroke-width="3"><animate attributeName="rx" values="13;4;13" dur="4s" repeatCount="indefinite"/></ellipse><path d="M18 48 H78" stroke="{c}" stroke-width="3"/>'
    if kind == "lock":
        return f'<rect x="22" y="42" width="52" height="38" rx="8" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-width="3.5"/><path d="M32 42 V32 Q32 16 48 16 Q64 16 64 32 V42" fill="none" stroke="{c}" stroke-width="3.5"/><circle cx="48" cy="60" r="5" fill="{c}"><animate attributeName="r" values="4;7;4" dur="2s" repeatCount="indefinite"/></circle>'
    if kind == "toolbox":
        return f'<rect x="14" y="34" width="68" height="44" rx="8" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-width="3.5"/><path d="M34 34 V24 Q34 18 40 18 H56 Q62 18 62 24 V34 M14 52 H82" fill="none" stroke="{c}" stroke-width="3.5"/><rect x="42" y="46" width="12" height="12" rx="3" fill="{c}"><animate attributeName="opacity" values="1;.3;1" dur="2s" repeatCount="indefinite"/></rect>'
    if kind == "braces":
        return f'<path d="M34 16 Q22 16 22 30 V38 Q22 48 12 48 Q22 48 22 58 V66 Q22 80 34 80 M62 16 Q74 16 74 30 V38 Q74 48 84 48 Q74 48 74 58 V66 Q74 80 62 80" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round"/><circle cx="48" cy="48" r="7" fill="{c}"><animate attributeName="r" values="4;9;4" dur="2s" repeatCount="indefinite"/></circle>'
    if kind == "warn":
        return f'<path d="M48 16 L80 72 H16 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><path d="M48 36 V54" stroke="{c}" stroke-width="5" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path><circle cx="48" cy="63" r="3.2" fill="{c}"/>'
    raise KeyError(kind)


ICONS = [("text", GREEN2), ("quote", BLUE), ("scissors", AMBER), ("magnify", PURPLE), ("globe", TEAL), ("lock", RED), ("toolbox", ORANGE), ("braces", BLUE2), ("warn", RED)]


def icons():
    for k, c in ICONS:
        body = (f'<rect x=".5" y=".5" width="95" height="95" rx="22" fill="{PANEL}" stroke="{BORDER}"/><rect x=".5" y=".5" width="95" height="95" rx="22" fill="{c}" opacity=".06"/>' + icon(k, c))
        write(f"icon-{k}.svg", svg(96, 96, f"{k} icon", f"Animated icon: {k}.", body))


if __name__ == "__main__":
    hero(); layout(); places(); compare(); fstring(); utf8(); toolkit(); ownership(); icons()
