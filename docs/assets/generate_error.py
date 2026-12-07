#!/usr/bin/env python3
"""Generates the animated SVGs used by ERROR.md (banner, compiler pipeline, code families, fix loop, silent traps,
runtime exit codes, icons).   Run:  python3 docs/assets/generate_error.py

Pure SMIL animation, no JavaScript, so GitHub renders every file inside <img>.  Output: docs/assets/cli/.
"""
import os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "error")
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



def hero():
    W, H = 900, 300
    out = [card(W, H, 18), f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#g)"/>']
    codes = ["KC0201", "KC0403", "KC0105", "exit 139", "KD0001", "KC0301", "exit 65", "KC0604", "KC0901", "-Werror"]
    for i, t in enumerate(codes):
        c = [RED, AMBER, PURPLE, ORANGE, BLUE][i % 5]
        x = 24 + i * 88
        for yy in (28 + (i % 3) * 8, 252 - (i % 3) * 8):
            out.append(f'<g opacity=".3"><rect x="{x}" y="{yy}" width="{len(t)*7+16}" height="24" rx="12" fill="{c}" fill-opacity=".12" stroke="{c}"/><text x="{x+8}" y="{yy+16}" font-size="11.5" class="m" style="fill:{c}">{esc(t)}</text><animate attributeName="opacity" values=".12;.5;.12" dur="{3+i%4}s" begin="{i*.3}s" repeatCount="indefinite"/></g>')
    out.append(f'<rect x="150" y="62" width="600" height="176" rx="18" fill="{BG}" fill-opacity=".95" stroke="{BORDER}"/>')
    out.append(f'<text x="450" y="94" text-anchor="middle" font-size="12" class="m" letter-spacing="3.5" style="fill:{RED}">KINGCOBRA · WHEN THINGS GO WRONG</text>')
    out.append(f'<text x="450" y="142" text-anchor="middle" font-size="38" font-weight="800">Errors, Explained</text>')
    out.append(f'<text x="450" y="170" text-anchor="middle" font-size="13.5" style="fill:{MUTED}">what each one means · why it happens · how to fix it</text>')
    out.append(f'<text x="196" y="212" font-size="13" class="m" style="fill:{RED}">error:</text><text x="248" y="212" font-size="13" class="m">undefined name \'count\' <tspan style="fill:{PURPLE}">[KC0201]</tspan></text>')
    out.append(f'<rect x="522" y="199" width="9" height="16" fill="{RED}"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>')
    defs = f'<radialGradient id="g" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="{RED}" stop-opacity=".14"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>'
    write("hero.svg", svg(W, H, "KingCobra errors explained", "Animated banner with floating error codes and a blinking error line.", "\n".join(out), defs))


def pipeline():
    W, H = 900, 300
    out = [card(W, H), label(W, "WHERE AN ERROR COMES FROM", "Each stage has its own family of codes")]
    st = [("read", "KC0604", "file not found", BLUE2), ("lex + parse", "KC01xx", "syntax", PURPLE), ("names", "KC02xx", "who is that?", BLUE), ("types", "KC03xx KC04xx", "does it fit?", AMBER),
          ("flow + calls", "KC05xx", "loops, match, try", ORANGE), ("program", "KC06xx KC07xx", "entry, imports", TEAL), ("emit", "KC08xx KC09xx", "limits, globals", GREEN2)]
    for i, (a, b, d, c) in enumerate(st):
        x = 26 + i * 124
        out.append(f'<rect x="{x}" y="96" width="112" height="104" rx="12" fill="{PANEL}" stroke="{c}" stroke-opacity=".85"/><text x="{x+56}" y="124" text-anchor="middle" font-size="13" font-weight="800" style="fill:{c}">{esc(a)}</text><text x="{x+56}" y="150" text-anchor="middle" font-size="11" class="m">{esc(b)}</text><text x="{x+56}" y="176" text-anchor="middle" font-size="10.5" style="fill:{MUTED}">{esc(d)}</text>')
        if i < 6:
            out.append(f'<path d="M{x+114} 148 h8" stroke="{DIM}" stroke-width="2"/>')
    out.append(f'<circle r="6" fill="{RED}"><animateMotion dur="7s" repeatCount="indefinite" path="M26 216 H874"/></circle><path d="M26 216 H874" stroke="{BORDER}" stroke-dasharray="4 6"/>')
    out.append(f'<text x="30" y="250" font-size="12.5" style="fill:{MUTED}">a syntax error usually ends the run; later stages can report several errors, and the first one is often the cause of the rest</text>')
    out.append(f'<text x="30" y="272" font-size="12.5" style="fill:{MUTED}">before all of it: the command line (KD00xx) · after all of it: the program running (exit codes)</text>')
    write("pipeline.svg", svg(W, H, "Where errors come from", "Reading, parsing, names, types, flow, program checks and code emission each have their own error-code family.", "\n".join(out)))


def families():
    W, H = 900, 400
    out = [card(W, H), label(W, "THE 9 FAMILIES", "43 codes you can look up with kcs explain")]
    fam = [("KC01xx", "syntax", 9, PURPLE), ("KC02xx", "names", 5, BLUE), ("KC03xx", "types", 5, AMBER), ("KC04xx", "calls", 4, ORANGE), ("KC05xx", "control flow", 4, RED),
           ("KC06xx", "program + imports", 6, TEAL), ("KC07xx", "built-ins", 2, GREEN2), ("KC08/09xx", "limits + globals", 3, BLUE2), ("KD00xx", "command line", 5, PURPLE)]
    for i, (n, d, k, c) in enumerate(fam):
        x = 30 + (i % 3) * 285
        y = 82 + (i // 3) * 100
        out.append(f'<rect x="{x}" y="{y}" width="265" height="84" rx="12" fill="{PANEL}" stroke="{c}" stroke-opacity=".8"/><text x="{x+16}" y="{y+30}" font-size="16" font-weight="800" class="m" style="fill:{c}">{n}</text><text x="{x+16}" y="{y+52}" font-size="12.5" style="fill:{MUTED}">{esc(d)}</text>')
        for j in range(k):
            out.append(f'<rect x="{x+16+j*(min(24,200//k))}" y="{y+62}" width="{min(24,200//k)-4}" height="8" rx="3" fill="{c}"><animate attributeName="opacity" values=".3;1;.3" dur="3s" begin="{j*.15+i*.1:.2f}s" repeatCount="indefinite"/></rect>')
        out.append(f'<text x="{x+245}" y="{y+30}" text-anchor="end" font-size="22" font-weight="800" style="fill:{FG}">{k}</text>')
    out.append(f'<text x="30" y="384" font-size="12" style="fill:{MUTED}">plus: project-file and package messages, warnings, and runtime failures — all in this guide</text>')
    write("families.svg", svg(W, H, "The nine error families", "Syntax, names, types, calls, control flow, program and imports, built-ins, limits and globals, and command-line errors.", "\n".join(out)))


def loop():
    W, H = 900, 300
    out = [card(W, H), label(W, "THE FIX LOOP", "Four moves, repeated until it is green")]
    st = [("1  read", "the FIRST error only", RED), ("2  explain", "kcs explain KCxxxx", PURPLE), ("3  fix", "one thing at a time", AMBER), ("4  check", "kcs check  (or watch)", GREEN2)]
    for i, (a, b, c) in enumerate(st):
        x = 30 + i * 215
        out.append(f'<rect x="{x}" y="100" width="190" height="86" rx="14" fill="{PANEL}" stroke="{c}" stroke-opacity=".85"/><text x="{x+95}" y="136" text-anchor="middle" font-size="16" font-weight="800" style="fill:{c}">{a}</text><text x="{x+95}" y="162" text-anchor="middle" font-size="12" class="m" style="fill:{MUTED}">{esc(b)}</text>')
        if i < 3:
            out.append(arrow(x + 192, 143, x + 213, 143, DIM))
    out.append(f'<path d="M830 190 V226 H125 V190" fill="none" stroke="{DIM}" stroke-width="2" stroke-dasharray="6 5"/><circle r="6" fill="{AMBER}"><animateMotion dur="6s" repeatCount="indefinite" path="M830 190 V226 H125 V190"/></circle>')
    out.append(f'<text x="450" y="250" text-anchor="middle" font-size="12.5" style="fill:{MUTED}">start at the top: later errors are often echoes of the first one</text>')
    write("loop.svg", svg(W, H, "The fix loop", "Read the first error, explain it, fix it, check again.", "\n".join(out)))


def silent():
    W, H = 900, 360
    out = [card(W, H), label(W, "NO ERROR, STILL WRONG", "Mistakes the compiler does not catch")]
    rows = [("missing return", "fn f() -> int { if (c) { return 1; } }", "falls off the end: returns whatever was left over"), ("a + \"x\"", "int + string compiles", "pointer arithmetic, not an error"), ("x as string", "int as string compiles", "a number pretending to be a pointer"),
            ("s == t", "compares two addresses", "use strcmp for text"), ("a[i]", "no bounds check", "reads far away or crashes"), ("duplicate case", "case 1: … case 1: …", "the first one silently wins"), ("*p", "p may be null", "segmentation fault at run time")]
    for i, (a, b, c) in enumerate(rows):
        y = 84 + i * 38
        out.append(f'<g><rect x="30" y="{y}" width="840" height="32" rx="8" fill="{PANEL}" stroke="{BORDER}"/><circle cx="50" cy="{y+16}" r="6" fill="{AMBER}"><animate attributeName="opacity" values="1;.2;1" dur="2s" begin="{i*.3}s" repeatCount="indefinite"/></circle>'
                   f'<text x="68" y="{y+21}" font-size="13" font-weight="700" class="m" style="fill:{AMBER}">{esc(a)}</text><text x="260" y="{y+21}" font-size="12.5" class="m">{esc(b)}</text><text x="560" y="{y+21}" font-size="12.5" style="fill:{MUTED}">{esc(c)}</text></g>')
    write("silent.svg", svg(W, H, "Silent mistakes", "A missing return, int plus string, int as string, string equality, array indexing, duplicate case and null dereference all compile without an error.", "\n".join(out)))


def runtime():
    W, H = 900, 352
    out = [card(W, H), label(W, "WHEN THE PROGRAM FAILS", "Read the exit status")]
    rows = [("65", "assert(...) failed", "prints file:line: assertion failed", RED), ("70", "uncaught throw · double free", "prints 'uncaught exception' / 'double free'", ORANGE),
            ("139", "segmentation fault (SIGSEGV)", "null or wild pointer, endless recursion, bad index", PURPLE), ("136", "arithmetic fault (SIGFPE)", "integer divide or modulo by zero", AMBER), ("n", "return n; from main", "any value 0-255 (300 becomes 44)", GREEN2)]
    for i, (n, d, e, c) in enumerate(rows):
        y = 82 + i * 48
        out.append(f'<rect x="30" y="{y}" width="840" height="40" rx="10" fill="{PANEL}" stroke="{c}" stroke-opacity=".7"/><circle cx="62" cy="{y+20}" r="16" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-width="2"><animate attributeName="fill-opacity" values=".1;.5;.1" dur="3s" begin="{i*.4}s" repeatCount="indefinite"/></circle>'
                   f'<text x="62" y="{y+25}" text-anchor="middle" font-size="12.5" font-weight="800" class="m">{n}</text><text x="96" y="{y+18}" font-size="13.5" font-weight="700">{esc(d)}</text><text x="96" y="{y+34}" font-size="11.5" style="fill:{MUTED}">{esc(e)}</text>')
    out.append(f'<text x="30" y="338" font-size="11.5" style="fill:{MUTED}">a shell shows signals as 128 + number: SIGSEGV is 11 → 139, SIGFPE is 8 → 136</text>')
    write("runtime.svg", svg(W, H, "Runtime exit statuses", "Exit 65 for a failed assert, 70 for an uncaught throw or double free, 139 for a segmentation fault, 136 for an arithmetic fault.", "\n".join(out)))


def icon(kind, c):
    if kind == "bug":
        return f'<ellipse cx="48" cy="54" rx="16" ry="22" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="3.5"/><circle cx="48" cy="28" r="9" fill="{c}"/><path d="M32 46 H18 M32 58 H18 M32 70 H22 M64 46 H78 M64 58 H78 M64 70 H74" stroke="{c}" stroke-width="3.5" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.2s" repeatCount="indefinite"/></path>'
    if kind == "stop":
        return f'<path d="M32 14 H64 L82 32 V64 L64 82 H32 L14 64 V32 Z" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><path d="M34 34 L62 62 M62 34 L34 62" stroke="{c}" stroke-width="5" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.8s" repeatCount="indefinite"/></path>'
    if kind == "bulb":
        return f'<path d="M48 14 Q72 14 72 38 Q72 50 62 58 V66 H34 V58 Q24 50 24 38 Q24 14 48 14 Z" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"><animate attributeName="fill-opacity" values=".1;.5;.1" dur="2s" repeatCount="indefinite"/></path><path d="M38 76 H58 M42 84 H54" stroke="{c}" stroke-width="3.5" stroke-linecap="round"/>'
    if kind == "bolt":
        return f'<path d="M54 12 L24 54 H44 L38 84 L72 38 H50 Z" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"><animate attributeName="fill-opacity" values=".1;.6;.1" dur="1.4s" repeatCount="indefinite"/></path>'
    if kind == "lock":
        return f'<rect x="22" y="42" width="52" height="38" rx="8" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-width="3.5"/><path d="M32 42 V32 Q32 16 48 16 Q64 16 64 32 V42" fill="none" stroke="{c}" stroke-width="3.5"/><circle cx="48" cy="60" r="5" fill="{c}"><animate attributeName="r" values="4;7;4" dur="2s" repeatCount="indefinite"/></circle>'
    if kind == "magnify":
        return f'<circle cx="42" cy="42" r="22" fill="none" stroke="{c}" stroke-width="4"><animate attributeName="r" values="20;24;20" dur="2.4s" repeatCount="indefinite"/></circle><path d="M58 58 L80 80" stroke="{c}" stroke-width="5" stroke-linecap="round"/>'
    if kind == "wrench":
        return f'<path d="M62 18 Q80 22 78 42 Q76 52 66 54 L30 84 Q20 86 16 80 Q12 72 20 66 L52 36 Q46 20 62 18 Z" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"><animateTransform attributeName="transform" type="rotate" values="-3 48 48;3 48 48;-3 48 48" dur="2s" repeatCount="indefinite"/></path>'
    if kind == "book":
        return f'<path d="M48 24 Q32 14 14 20 V72 Q32 66 48 78 Q64 66 82 72 V20 Q64 14 48 24 Z M48 24 V78" fill="{c}" fill-opacity=".14" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><path d="M24 34 Q36 32 42 38 M24 46 Q36 44 42 50" stroke="{c}" stroke-width="3" fill="none" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="2.4s" repeatCount="indefinite"/></path>'
    if kind == "flag":
        return f'<path d="M26 14 V82" stroke="{c}" stroke-width="4" stroke-linecap="round"/><path d="M26 18 H70 L60 34 L70 50 H26 Z" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/>'
    if kind == "skull":
        return f'<path d="M48 14 Q76 14 76 42 Q76 54 66 60 V72 H30 V60 Q20 54 20 42 Q20 14 48 14 Z" fill="{c}" fill-opacity=".14" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><circle cx="37" cy="42" r="6" fill="{c}"><animate attributeName="r" values="5;8;5" dur="2s" repeatCount="indefinite"/></circle><circle cx="59" cy="42" r="6" fill="{c}"><animate attributeName="r" values="5;8;5" dur="2s" repeatCount="indefinite"/></circle><path d="M42 72 V62 M54 72 V62" stroke="{c}" stroke-width="3"/>'
    raise KeyError(kind)


ICONS = [("bug", RED), ("stop", RED), ("bulb", AMBER), ("bolt", ORANGE), ("lock", TEAL), ("magnify", BLUE), ("wrench", GREEN2), ("book", PURPLE), ("flag", AMBER), ("skull", PURPLE)]


def icons():
    for k, c in ICONS:
        body = (f'<rect x=".5" y=".5" width="95" height="95" rx="22" fill="{PANEL}" stroke="{BORDER}"/><rect x=".5" y=".5" width="95" height="95" rx="22" fill="{c}" opacity=".06"/>' + icon(k, c))
        write(f"icon-{k}.svg", svg(96, 96, f"{k} icon", f"Animated icon: {k}.", body))


if __name__ == "__main__":
    hero(); pipeline(); families(); loop(); silent(); runtime(); icons()
