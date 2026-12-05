#!/usr/bin/env python3
"""Generates the animated SVGs used by README.md.  Run:  python3 docs/assets/generate.py

Pure SMIL + CSS animation (no JavaScript), so GitHub renders them inside <img>.
bench.svg and compile.svg are drawn from the CSVs in bench/data/, so the charts can never drift from the tables.
"""
import json, math, os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))

BG, PANEL, PANEL2, BORDER = "#0d1117", "#161b22", "#1c2330", "#30363d"
FG, MUTED, DIM = "#e6edf3", "#8b949e", "#6e7681"
GREEN, GREEN2, GREEN3, TEAL = "#3fb950", "#7ee787", "#238636", "#2dd4bf"
AMBER, BLUE, BLUE2, RED, PURPLE = "#f0b429", "#58a6ff", "#a5d6ff", "#ff7b72", "#d2a8ff"
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace'
SANS = '-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif'

BASE_CSS = f"""
text{{font-family:{SANS};fill:{FG}}}
.m{{font-family:{MONO}}}
.mut{{fill:{MUTED}}}
.dim{{fill:{DIM}}}
@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}
"""


def svg(w, h, title, desc, body, defs="", css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}" '
            f'width="{w}" height="{h}" role="img" aria-labelledby="t d">\n<title id="t">{esc(title)}</title>\n'
            f'<desc id="d">{esc(desc)}</desc>\n<defs>{defs}</defs>\n<style>{BASE_CSS}{css}</style>\n{body}\n</svg>\n')


def card(w, h, r=18):
    return f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="{r}" fill="{BG}" stroke="{BORDER}"/>'


def anim_opacity(a, b, total, fade=0.02, extra=""):
    """visible from fraction a to b of a looping timeline of `total` seconds"""
    a2, b2 = min(a + fade, b), min(b + fade, 1.0)
    if b2 >= 1.0:
        kt, vals = f"0;{a:.4f};{a2:.4f};1", "0;0;1;1"
    else:
        kt, vals = f"0;{a:.4f};{a2:.4f};{b:.4f};{b2:.4f};1", "0;0;1;1;0;0"
    return f'<animate attributeName="opacity" values="{vals}" keyTimes="{kt}" dur="{total}s" repeatCount="indefinite" {extra}/>'


def dot(path, dur, begin, color=GREEN2, r=3.2):
    return (f'<circle r="{r}" fill="{color}" opacity="0"><animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" path="{path}"/>'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.12;.88;1" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/></circle>')


def arrow_defs(color):
    return (f'<marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0L10 5L0 10z" fill="{color}"/></marker>')


def line(path, color=BORDER, w=1.6, dash="", arrow=True):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = ' marker-end="url(#ah)"' if arrow else ""
    return f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{w}"{d}{m}/>'


def write(name, content):
    p = os.path.join(HERE, name)
    open(p, "w", encoding="utf-8").write(content)
    print(f"wrote {os.path.relpath(p, ROOT)}  ({len(content)//1024 or 1} KB)")


# ───────────────────────────────────────────────────────────── hero
def arc(r, a0, a1):
    """clockwise arc path from angle a0 to a1 degrees (0 = 3 o'clock, SVG y-down)"""
    p0 = (r * math.cos(math.radians(a0)), r * math.sin(math.radians(a0)))
    p1 = (r * math.cos(math.radians(a1)), r * math.sin(math.radians(a1)))
    large = 1 if (a1 - a0) > 180 else 0
    return f"M{p0[0]:.2f} {p0[1]:.2f} A{r} {r} 0 {large} 1 {p1[0]:.2f} {p1[1]:.2f}"


def hero():
    W, H = 900, 340
    R, HEAD = 100, 300
    hx, hy = R * math.cos(math.radians(HEAD)), R * math.sin(math.radians(HEAD))
    rot = HEAD + 90
    segs = [(0, 22, 7), (22, 44, 11), (44, 66, 15), (66, 90, 19), (90, HEAD, 22)]
    body = "".join(
        f'<path d="{arc(R, a, b)}" fill="none" stroke="url(#sg)" stroke-width="{w}" stroke-linecap="round"/>' for a, b, w in segs)
    scales = f'<path d="{arc(R, 90, HEAD - 6)}" fill="none" stroke="{BG}" stroke-opacity=".38" stroke-width="20" stroke-dasharray="1.6 9.4"/>'
    belly = f'<path d="{arc(R, 8, HEAD - 8)}" fill="none" stroke="{GREEN2}" stroke-opacity=".30" stroke-width="5" stroke-linecap="round"/>'
    head = f'''<g transform="translate({hx:.2f} {hy:.2f}) rotate({rot - 90 + 90 - 90 + 0:.2f})">
      <path d="M-16 -17 C-2 -24 6 -13 9 -8 L9 8 C6 13 -2 24 -16 17 Z" fill="{GREEN3}"/>
      <path d="M-12 -9 C-4 -13 3 -8 5 -5 L5 5 C3 8 -4 13 -12 9 Z" fill="{BG}" fill-opacity=".35"/>
      <path d="M4 -9 C14 -11 25 -7 30 0 C25 7 14 11 4 9 Z" fill="{GREEN}"/>
      <circle cx="17" cy="-4.2" r="2.7" fill="{AMBER}"/><circle cx="17.6" cy="-4.2" r="1.1" fill="{BG}"/>
      <path d="M30 0 H39 M39 0 L44 -3.4 M39 0 L44 3.4" stroke="{RED}" stroke-width="1.7" stroke-linecap="round" fill="none">
        <animate attributeName="opacity" values="1;1;0;1;1;0;1" keyTimes="0;.3;.4;.5;.8;.9;1" dur="2.4s" repeatCount="indefinite"/></path>
    </g>'''
    # head direction: travelling clockwise, tangent angle = HEAD + 90 degrees
    head = head.replace(f"rotate({rot - 90 + 90 - 90 + 0:.2f})", f"rotate({HEAD + 90:.2f})")
    snake = f'<g><animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="11s" repeatCount="indefinite"/>{body}{belly}{scales}{head}</g>'

    pills = ""
    for i, (txt, x, w) in enumerate([("no libc", 330, 92), ("no assembler", 434, 128), ("no linker", 574, 104), ("no C compiler", 690, 138)]):
        pills += (f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1" keyTimes="0;{0.05*i+0.05:.2f};{0.05*i+0.12:.2f};1" dur="1.6s" fill="freeze" begin="0s" repeatCount="1"/>'
                  f'<animateTransform attributeName="transform" type="translate" values="0 8;0 8;0 0" keyTimes="0;{0.05*i+0.05:.2f};{0.05*i+0.14:.2f}" dur="1.6s" fill="freeze" repeatCount="1" calcMode="linear"/>'
                  f'<rect x="{x}" y="244" width="{w}" height="28" rx="14" fill="{PANEL}" stroke="{GREEN3}"/>'
                  f'<circle cx="{x+14}" cy="258" r="3.5" fill="{GREEN}"/>'
                  f'<text x="{x+26}" y="263" font-size="13" class="m" fill="{GREEN2}" style="fill:{GREEN2}">{txt}</text></g>')

    typed = "$ kcs prog.kc -o prog"
    tw = len(typed) * 8.45
    typing = f'''<clipPath id="tc"><rect x="330" y="288" width="0" height="30"><animate attributeName="width" values="0;0;{tw:.0f};{tw:.0f};0" keyTimes="0;.08;.42;.9;1" dur="7s" repeatCount="indefinite"/></rect></clipPath>
    <text x="330" y="308" font-size="14" class="m" clip-path="url(#tc)"><tspan style="fill:{GREEN}">$</tspan><tspan> kcs prog.kc -o prog</tspan></text>
    <rect x="{330 + tw + 2:.0f}" y="294" width="8" height="16" fill="{GREEN2}"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>'''

    body = f'''{card(W, H)}
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#dots)"/>
<g clip-path="url(#cardclip)"><rect x="-260" y="0" width="260" height="{H}" fill="url(#shine)" opacity=".55">
  <animateTransform attributeName="transform" type="translate" values="0 0;1200 0" dur="9s" repeatCount="indefinite"/></rect></g>
<g transform="translate(165 170)">
  <circle r="120" fill="url(#glow)"><animate attributeName="r" values="112;124;112" dur="5s" repeatCount="indefinite"/></circle>
  <circle r="{R}" fill="none" stroke="{PANEL}" stroke-width="26"/>
  <circle r="{R}" fill="none" stroke="{BORDER}" stroke-width="1" stroke-dasharray="2 6" opacity=".7"/>
  {snake}
  <text y="10" text-anchor="middle" font-size="46" font-weight="800" class="m" style="fill:{FG}" letter-spacing="-1">kcs</text>
  <text y="34" text-anchor="middle" font-size="11" class="m dim" letter-spacing="2" style="fill:{DIM}">SELF · HOSTED</text>
</g>
<text x="330" y="78" font-size="12" class="m" letter-spacing="3.2" style="fill:{GREEN}">KINGCOBRA COMPILER SUITE</text>
<text x="326" y="160" font-size="86" font-weight="800" letter-spacing="-3" style="fill:url(#tg)">KCS</text>
<text x="330" y="200" font-size="25" font-weight="600">A compiler that compiles itself.</text>
<text x="330" y="226" font-size="14" class="mut" style="fill:{MUTED}">Written in KingCobra  ·  x86-64, AArch64 &amp; RISC-V  ·  ELF, PE &amp; Mach-O  ·  v2.5.0</text>
{pills}
{typing}
<text x="{W-24}" y="{H-20}" text-anchor="end" font-size="11" class="m dim" style="fill:{DIM}">MIT · Divyanshu Sinha</text>'''
    defs = f'''
<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1.5" cy="1.5" r="1" fill="#21262d"/></pattern>
<clipPath id="cardclip"><rect width="{W}" height="{H}" rx="18"/></clipPath>
<linearGradient id="shine" x1="0" x2="1"><stop offset="0" stop-color="{GREEN}" stop-opacity="0"/><stop offset=".5" stop-color="{GREEN}" stop-opacity=".09"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></linearGradient>
<radialGradient id="glow"><stop offset=".55" stop-color="{GREEN}" stop-opacity=".0"/><stop offset=".8" stop-color="{GREEN}" stop-opacity=".13"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>
<linearGradient id="sg" gradientUnits="userSpaceOnUse" x1="-100" y1="-100" x2="100" y2="100"><stop offset="0" stop-color="{GREEN3}"/><stop offset=".5" stop-color="{GREEN}"/><stop offset="1" stop-color="{TEAL}"/></linearGradient>
<linearGradient id="tg" gradientUnits="userSpaceOnUse" x1="326" y1="0" x2="560" y2="0" spreadMethod="reflect">
  <stop offset="0" stop-color="{GREEN2}"/><stop offset=".5" stop-color="{TEAL}"/><stop offset="1" stop-color="{GREEN}"/>
  <animateTransform attributeName="gradientTransform" type="translate" values="0 0;234 0" dur="5s" repeatCount="indefinite"/></linearGradient>'''
    write("hero.svg", svg(W, H, "KCS - KingCobra Compiler Suite",
                          "Animated banner: a cobra chasing its own tail around the word kcs, next to the title 'KCS - a compiler that compiles itself'.", body, defs))


# ───────────────────────────────────────────────────────────── stats ribbon
def stats():
    W, H = 900, 104
    items = [("29 k", "lines of KingCobra", "compiler · TLS · libs"), ("0.14 s", "self-compile", "27 k lines → kcs"),
             ("940 KB", "the whole compiler", "one static binary"), ("9", "targets", "x86-64 · ARM64 · RISC-V"),
             ("4 KB", "hello world", "no libc, no loader")]
    cw, gap = 158, 16
    out = [card(W, H, 14)]
    for i, (big, lab, sub) in enumerate(items):
        x = 23 + i * (cw + gap)
        b = 0.12 * i
        out.append(f'''<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{b:.2f}s" dur=".5s" fill="freeze"/>
  <animateTransform attributeName="transform" type="translate" from="0 10" to="0 0" begin="{b:.2f}s" dur=".5s" fill="freeze" calcMode="spline" keyTimes="0;1" keySplines=".2 .8 .2 1"/>
  <rect x="{x}" y="16" width="{cw}" height="72" rx="10" fill="{PANEL}" stroke="{BORDER}"/>
  <rect x="{x}" y="16" width="{cw}" height="3" rx="1.5" fill="{GREEN}" opacity=".85"/>
  <text x="{x+cw/2}" y="47" text-anchor="middle" font-size="25" font-weight="800" style="fill:{GREEN2}">{big}</text>
  <text x="{x+cw/2}" y="64" text-anchor="middle" font-size="12" font-weight="600">{esc(lab)}</text>
  <text x="{x+cw/2}" y="79" text-anchor="middle" font-size="10.5" class="mut" style="fill:{MUTED}">{esc(sub)}</text>
  <rect x="{x}" y="16" width="40" height="72" rx="10" fill="url(#sh)" opacity="0"><animate attributeName="opacity" values="0;.9;0" dur="1.6s" begin="{2.5 + i*0.35:.2f}s" repeatCount="1"/>
    <animateTransform attributeName="transform" type="translate" from="-10 0" to="{cw-30}" begin="{2.5 + i*0.35:.2f}s" dur="1.6s"/></rect></g>''')
    defs = f'<linearGradient id="sh"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="{GREEN2}" stop-opacity=".25"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    write("stats.svg", svg(W, H, "KCS at a glance", "Five facts: 29 thousand lines of KingCobra, 0.14 second self-compile, 940 KB compiler, 9 targets, 4 KB hello world.", "\n".join(out), defs))


# ───────────────────────────────────────────────────────────── terminal
def terminal():
    W, H = 900, 372
    lines = [  # (kind, text)
        ("cmd", "kcs new hello && cd hello"),
        ("out", "Project 'hello' is ready: try `kcs run`, `kcs test` or `kcs watch run`."),
        ("cmd", "kcs build --release"),
        ("out2", "   Compiling hello v0.1.0 (release) [x86_64-linux-gnu, -O1]"),
        ("ok", "    Finished build/release/hello (8.0 KB, 85.0 ms)"),
        ("cmd", "./build/release/hello"),
        ("plain", "Hello from KingCobra!"),
        ("cmd", "kcs bad.kc -o bad"),
        ("err", "bad.kc:3:12: error: undefined name 'cuont' [KC0201]"),
        ("code", "   3 |     return cuont;"),
        ("code", "     |            ^"),
        ("help", "     = help: did you mean 'count'?"),
    ]
    T, y0, lh, cw = 24.0, 74, 23, 8.05
    t0 = 0.8
    steps = []
    t = t0
    for k, s in lines:
        dur = 0.045 * len(s) if k == "cmd" else 0.25
        steps.append((t, dur))
        t += dur + (0.55 if k == "cmd" else 0.18)
    total_dur = t + 3.2
    body = [card(W, H, 14),
            f'<path d="M1 14.5 A13.5 13.5 0 0 1 14.5 1 H{W-14.5} A13.5 13.5 0 0 1 {W-1} 14.5 V44 H1Z" fill="{PANEL}"/><path d="M1 44.5H{W-1}" stroke="{BORDER}"/>',
            f'<circle cx="26" cy="23" r="6" fill="#ff5f56"/><circle cx="47" cy="23" r="6" fill="#ffbd2e"/><circle cx="68" cy="23" r="6" fill="#27c93f"/>',
            f'<text x="{W/2}" y="28" text-anchor="middle" font-size="12.5" class="m mut" style="fill:{MUTED}">~/projects/hello — kcs</text>']
    defs = []
    for i, ((kind, s), (ts, dur)) in enumerate(zip(lines, steps)):
        y = y0 + i * lh + (6 if i else 0)
        a, b = ts / total_dur, (ts + dur) / total_dur
        end = 0.93
        if kind == "cmd":
            wpx = (len(s) + 2) * cw + 4
            defs.append(f'<clipPath id="c{i}"><rect x="{T}" y="{y-16}" width="0" height="22">'
                        f'<animate attributeName="width" values="0;0;{wpx:.0f};{wpx:.0f};0" keyTimes="0;{a:.4f};{b:.4f};{end};1" dur="{total_dur:.2f}s" repeatCount="indefinite"/></rect></clipPath>')
            body.append(f'<text x="{T}" y="{y}" font-size="13.5" class="m" clip-path="url(#c{i})" xml:space="preserve"><tspan style="fill:{GREEN}">$ </tspan><tspan>{esc(s)}</tspan></text>')
        else:
            col = {"out": MUTED, "out2": MUTED, "ok": GREEN2, "plain": FG, "err": RED, "code": MUTED, "help": TEAL}[kind]
            wt = ' font-weight="700"' if kind == "err" else ""
            body.append(f'<text x="{T}" y="{y}" font-size="13.5" class="m" style="fill:{col}"{wt} xml:space="preserve" opacity="0">{anim_opacity(a, end, f"{total_dur:.2f}", 0.012)}{esc(s)}</text>')
    # caret: sits on the line currently being typed / the next prompt line
    ys = [y0 + i * lh + (6 if i else 0) - 12 for i in range(len(lines))]
    ys.append(ys[-1] + lh)
    kts = [0.0] + [min(steps[i][0] / total_dur, 0.999) for i in range(1, len(lines))] + [0.93]
    kts = [0.0] + [steps[i][0] / total_dur for i in range(1, len(lines))] + [steps[-1][0] / total_dur + 0.02]
    cx = [T + 18 if lines[i][0] == "cmd" else T for i in range(len(lines))] + [T]
    body.append(f'<rect x="{T}" y="{ys[0]}" width="8" height="15" fill="{GREEN2}">'
                f'<animate attributeName="y" calcMode="discrete" values="{";".join(str(v) for v in ys)}" keyTimes="{";".join(f"{k:.4f}" for k in kts)}" dur="{total_dur:.2f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="x" calcMode="discrete" values="{";".join(f"{v:.0f}" for v in [T]*len(ys))}" keyTimes="{";".join(f"{k:.4f}" for k in kts)}" dur="{total_dur:.2f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>')
    write("terminal.svg", svg(W, H, "kcs command line demo", "A terminal session: kcs new, kcs build --release, running the program, and a did-you-mean diagnostic.", "\n".join(body), "".join(defs)))


# ───────────────────────────────────────────────────────────── bootstrap
def bootstrap():
    W, H = 900, 360
    def box(x, y, w, h, title, sub, color, fill=PANEL):
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{color}" stroke-width="1.5"/>'
                f'<text x="{x+w/2}" y="{y+h/2-3}" text-anchor="middle" font-size="16" font-weight="700" class="m">{title}</text>'
                f'<text x="{x+w/2}" y="{y+h/2+17}" text-anchor="middle" font-size="11.5" class="mut" style="fill:{MUTED}">{sub}</text>')
    P1, P2 = "M205 190 H330", "M510 190 H635"
    body = f'''{card(W, H)}
<text x="30" y="40" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">SELF-HOSTING</text>
<text x="30" y="66" font-size="20" font-weight="700">Generation 2 and generation 3 are the same file.</text>
<!-- source -->
<g><rect x="345" y="86" width="210" height="48" rx="8" fill="{PANEL2}" stroke="{BLUE}" stroke-dasharray="5 4"><animate attributeName="stroke-dashoffset" from="0" to="-18" dur="1.4s" repeatCount="indefinite"/></rect>
<text x="450" y="107" text-anchor="middle" font-size="14" class="m" style="fill:{BLUE2}">src/main.kc</text>
<text x="450" y="124" text-anchor="middle" font-size="11" class="mut" style="fill:{MUTED}">27 k lines of KingCobra</text></g>
{line("M450 134 V150 H267 V162", BLUE, 1.4, "4 4")}
{line("M450 134 V150 H572 V162", BLUE, 1.4, "4 4")}
{box(40, 150, 165, 80, "bin/kcs", "seed (shipped binary)", GREEN3)}
{box(330, 150, 180, 80, "build/kcc2", "generation 2 · 939,552 B", GREEN)}
{box(635, 150, 180, 80, "build/kcc3", "generation 3 · 939,552 B", GREEN)}
{line(P1, GREEN, 2)}{line(P2, GREEN, 2)}
<text x="267" y="182" text-anchor="middle" font-size="10.5" class="m mut" style="fill:{MUTED}">compiles</text>
<text x="572" y="182" text-anchor="middle" font-size="10.5" class="m mut" style="fill:{MUTED}">compiles</text>
{dot(P1, 2.4, 0)}{dot(P1, 2.4, 1.2)}{dot(P2, 2.4, 1.2)}{dot(P2, 2.4, 2.4)}
<!-- cmp -->
{line("M420 230 V262 H470", MUTED, 1.4, "", False)}
{line("M725 230 V262 H670", MUTED, 1.4, "", False)}
<g><rect x="470" y="244" width="200" height="40" rx="20" fill="{PANEL}" stroke="{GREEN2}" stroke-width="1.6"><animate attributeName="stroke-opacity" values="1;.35;1" dur="2.4s" repeatCount="indefinite"/></rect>
<text x="570" y="269" text-anchor="middle" font-size="13.5" font-weight="700" class="m" style="fill:{GREEN2}">cmp -s  ✓ identical</text></g>
<circle r="3.4" fill="{GREEN2}"><animateMotion dur="2.4s" repeatCount="indefinite" path="M420 230 V262 H470"/></circle>
<circle r="3.4" fill="{GREEN2}"><animateMotion dur="2.4s" repeatCount="indefinite" path="M725 230 V262 H670"/></circle>
<text x="570" y="312" text-anchor="middle" font-size="12" class="m mut" style="fill:{MUTED}">fixed point · sha256 662a5aa86d4ca2da</text>
<!-- stage0 -->
<rect x="40" y="262" width="300" height="70" rx="8" fill="none" stroke="{BORDER}" stroke-dasharray="3 4"/>
<text x="54" y="283" font-size="11" class="m" letter-spacing="1.5" style="fill:{AMBER}">STAGE 0 · WHERE THE SEED CAME FROM</text>
<text x="54" y="303" font-size="11.5" class="mut" style="fill:{MUTED}">interpreter-hosted KCC → old KCC snapshot</text>
<text x="54" y="320" font-size="11.5" class="mut" style="fill:{MUTED}">→ current sources → … → byte-identical seed</text>
<text x="30" y="{H-12}" font-size="11" class="m dim" style="fill:{DIM}">sh bootstrap.sh  —  only installs bin/kcs when kcc2 == kcc3</text>'''
    write("bootstrap.svg", svg(W, H, "Bootstrap fixed point", "The seed compiler builds kcc2 from src/main.kc; kcc2 builds kcc3; cmp shows both are byte-identical (939,552 bytes).", body, arrow_defs(GREEN)))


# ───────────────────────────────────────────────────────────── pipeline
def pipeline():
    W, H = 900, 626
    def box(x, y, w, h, t1, t2, color=BORDER, tcol=FG, fs=14):
        return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{PANEL}" stroke="{color}" stroke-width="1.4"/>'
                f'<text x="{x+w/2}" y="{y+h/2-(2 if t2 else -5)}" text-anchor="middle" font-size="{fs}" font-weight="700" class="m" style="fill:{tcol}">{esc(t1)}</text>'
                + (f'<text x="{x+w/2}" y="{y+h/2+15}" text-anchor="middle" font-size="10.5" class="mut" style="fill:{MUTED}">{esc(t2)}</text>' if t2 else ""))
    paths, dots = [], []
    def flow(p, color=GREEN, w=1.8, begin=0.0, dur=2.2, n=2, arrow=True):
        paths.append(line(p, color, w, "", arrow))
        for k in range(n):
            dots.append(dot(p, dur, begin + k * dur / n))
    # row 1
    flow("M195 62 H253", begin=0.0, dur=1.4, n=1)
    flow("M420 62 H478", begin=0.3, dur=1.4, n=1)
    flow("M645 62 H703", begin=0.6, dur=1.4, n=1)
    # fork
    flow("M787 94 V132 H210 V168", GREEN, 1.8, 1.0, 3.2)
    flow("M787 94 V132 H645 V168", AMBER, 1.8, 1.4, 3.2)
    # lane B inner chips
    for i, x in enumerate((544, 652, 760)):
        paths.append(line(f"M{x-12} 241 H{x}", AMBER, 1.5))
    # lane -> encoders
    flow("M210 290 V306 H125 V322", GREEN, 1.5, 0.0, 1.8, 1)  # rv
    flow("M210 290 V306 H335 V322", GREEN, 1.5, 0.4, 1.8, 1)  # a64
    flow("M210 290 V306 H560 V322", GREEN, 1.5, 0.8, 2.0, 1)  # x64
    flow("M645 290 V322", AMBER, 1.5, 0.2, 1.6, 1)
    # encoders -> bus -> writers
    for x in (125, 335, 560, 735):
        pass
    bus = f'<path d="M125 396 V412 H765 M335 396 V412 M560 396 V412 M735 396 V412" fill="none" stroke="{MUTED}" stroke-width="1.4"/>'
    dots.append(dot("M125 396 V412 H765", 3.4, 0.0, GREEN2)); dots.append(dot("M125 396 V412 H765", 3.4, 1.7, GREEN2))
    wr = [(30, "elf.kc", "Linux exe · .o · .so · flat"), (245, "pe.kc", "Windows .exe · .dll"), (460, "macho.kc", "macOS exe · .dylib"), (675, "obj.kc + hex", ".bin · .hex · bare metal")]
    wl = ""
    for x, a, b in wr:
        paths.append(line(f"M{x+97} 412 V446", MUTED, 1.4))
        wl += box(x, 448, 195, 56, a, b, BORDER, BLUE2, 14)
    body = f'''{card(W, H)}
<text x="30" y="30" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">ARCHITECTURE</text>
<text x="870" y="30" text-anchor="end" font-size="11.5" class="mut" style="fill:{MUTED}">no assembler · no linker · every output byte is written by kcs</text>
'''
    r1y = 30
    body += '<g transform="translate(0 26)">'
    body += box(30, r1y, 165, 64, "prog.kc", "KingCobra source", BLUE, BLUE2, 15)
    body += box(255, r1y, 165, 64, "lex.kc", "tokens · #define · #if", GREEN3)
    body += box(480, r1y, 165, 64, "parse.kc", "AST · const-fold · generics", GREEN3)
    body += box(705, r1y, 165, 64, "gen.kc · types.kc", "type-check · -Wall · hints", GREEN3)
    # lane A and lane B
    body += f'<rect x="30" y="168" width="360" height="122" rx="12" fill="{PANEL2}" stroke="{GREEN3}" stroke-width="1.4"/>'
    body += f'<text x="48" y="192" font-size="12" class="m" letter-spacing="1.5" style="fill:{GREEN2}">STOCK GENERATOR · -O0 -O2</text>'
    body += f'<text x="48" y="216" font-size="13">One pass over the AST, accumulator model</text>'
    body += f'<text x="48" y="236" font-size="12" class="mut" style="fill:{MUTED}">constants folded · [rbp+d] operands · cmp reg,imm</text>'
    body += f'<text x="48" y="254" font-size="12" class="mut" style="fill:{MUTED}">shifts for ×/÷ 2ⁿ · jumps-to-next removed</text>'
    body += f'<text x="48" y="276" font-size="12" font-weight="600" style="fill:{GREEN2}">x86-64 · RISC-V · AArch64</text>'
    body += f'<rect x="420" y="168" width="450" height="122" rx="12" fill="{PANEL2}" stroke="{AMBER}" stroke-width="1.4"/>'
    body += f'<text x="438" y="192" font-size="12" class="m" letter-spacing="1.5" style="fill:{AMBER}">-O1 · REGISTER-ALLOCATING OPTIMIZER (x86-64)</text>'
    for x, a, b in ((436, "o1st · o1lw", "AST → vreg IR"), (544, "o1opt · o1ir", "fold · inline · LICM"), (652, "o1ra", "linear-scan RA"), (760, "o1em", "emit x86-64 / AVX2")):
        body += box(x, 208, 96, 58, a, b, AMBER, AMBER, 11.5).replace('font-size="10.5"', 'font-size="9.5"')
    body += f'<text x="645" y="282" text-anchor="middle" font-size="10.5" class="mut" style="fill:{MUTED}">functions outside its subset keep the stock code</text>'
    # encoders
    body += box(30, 322, 190, 74, "rv.kc", "RV32 / RV64 IMAFD", PURPLE, PURPLE)
    body += box(240, 322, 190, 74, "a64.kc", "AArch64", PURPLE, PURPLE)
    body += box(450, 322, 420, 74, "x64.kc", "x86-64 · SSE2 · AVX2 · FMA — instruction encoder", PURPLE, PURPLE)
    body += "".join(paths) + bus + wl + "".join(dots)
    body += f'<text x="30" y="{H-34}" font-size="11.5" class="mut" style="fill:{MUTED}">shared: rt.kc (syscalls, heap, interning) · fp.kc (exact decimal → double) · builtins.kc (printf, math, qsort … only what a program calls is emitted)</text>'
    body += f'<text x="30" y="{H-14}" font-size="11.5" class="mut" style="fill:{MUTED}">built-in HTTPS client for packages: src/tls/ (X25519 · ChaCha20-Poly1305 · AES-GCM · X.509) — also written in KingCobra</text>'
    body += "</g>"
    write("pipeline.svg", svg(W, H, "KCS compiler architecture", "Source goes through lexer, parser and checker, then either the stock one-pass generator or the -O1 optimizer, then an x86-64, AArch64 or RISC-V encoder and an ELF, PE, Mach-O or flat writer.", body, arrow_defs(GREEN)))


# ───────────────────────────────────────────────────────────── optimizer
def optimizer():
    W, H = 900, 372
    cols = [
        ("1 · AST", "before any byte is emitted", GREEN, [
            "algebraic identities: x^x, x&~x, x-x", "reassociation: (x+3)+(y+4) → x+y+7", "÷ and % by constants → multiply-high",
            "constant calls folded at compile time", "small callees inlined, 2 levels deep", "tail calls → loops · shrink-wrapping"]),
        ("2 · IR → registers", "virtual regs → linear scan", AMBER, [
            "three-address IR, virtual registers", "loop-weighted linear-scan allocation", "LEA / SIB folding · ×3 ×5 ×9",
            "if/else and ?: → cmov", "cmp + jcc macro-fusion", "loop-invariant code motion"]),
        ("3 · vectors & tensors", "-mavx2 · -mfma · -ftensor-opt", BLUE, [
            "SSE2 / AVX2 loops, ×2–×4 unrolled", "runtime alias check + scalar tail", "c ? a : b → compare + blend",
            "GEMM unroll-and-jam, bit-identical", "integer reductions", "opt-in FMA (changes rounding)"]),
    ]
    out = [card(W, H),
           f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">THE -O1 OPTIMIZER</text>',
           f'<text x="870" y="34" text-anchor="end" font-size="11.5" class="mut" style="fill:{MUTED}">kcs prog.kc -O1 [-mavx2] [-mfma] [-fo1-report]</text>']
    cw, gap = 276, 21
    for i, (title, sub, col, items) in enumerate(cols):
        x = 24 + i * (cw + gap)
        out.append(f'<rect x="{x}" y="52" width="{cw}" height="296" rx="12" fill="{PANEL}" stroke="{col}" stroke-opacity=".7"/>')
        out.append(f'<text x="{x+16}" y="80" font-size="16" font-weight="700" style="fill:{col}">{esc(title)}</text>')
        out.append(f'<text x="{x+16}" y="98" font-size="11.5" class="mut" style="fill:{MUTED}">{esc(sub)}</text>')
        n = len(items)
        # scanner (a highlighted row sweeping down, one column after another)
        tot = 9.0
        a, b = i / 3, (i + 1) / 3
        ys = [118 + k * 37 for k in range(n)]
        vals = ";".join(str(y) for y in [ys[0]] + ys + [ys[-1]])
        kts = [0, a] + [a + (b - a) * (k + 1) / n for k in range(n - 1)] + [b, 1]
        kts_s = ";".join(f"{v:.4f}" for v in [0, a] + [a + (b - a) * (k + 1) / n for k in range(n)] + [1])
        vals = ";".join(str(y) for y in [ys[0], ys[0]] + ys + [ys[-1]]) if False else ";".join(str(y) for y in ([ys[0], ys[0]] + ys[1:] + [ys[-1]]))
        out.append(f'<rect x="{x+8}" y="{ys[0]}" width="{cw-16}" height="30" rx="7" fill="{col}" fill-opacity="0">'
                   f'<animate attributeName="y" values="{vals}" keyTimes="{kts_s}" dur="{tot}s" repeatCount="indefinite" calcMode="discrete"/>'
                   f'<animate attributeName="fill-opacity" values="0;0;.16;.16;0;0" keyTimes="0;{a:.4f};{a+0.001:.4f};{b-0.001:.4f};{b:.4f};1" dur="{tot}s" repeatCount="indefinite"/></rect>')
        for k, it in enumerate(items):
            out.append(f'<circle cx="{x+20}" cy="{ys[k]+15}" r="3" fill="{col}"/>')
            out.append(f'<text x="{x+32}" y="{ys[k]+19}" font-size="11.8">{esc(it)}</text>')
        if i < 2:
            out.append(f'<path d="M{x+cw+3} 200 h15" stroke="{MUTED}" stroke-width="1.5" marker-end="url(#ah)" fill="none"/>')
    write("optimizer.svg", svg(W, H, "The -O1 optimizer", "Three phases of the -O1 optimizer: AST peepholes and inlining, IR with linear-scan register allocation, and vectorization/tensor passes.", "\n".join(out), arrow_defs(MUTED)))


# ───────────────────────────────────────────────────────────── targets
def targets():
    W, H = 900, 430
    T = [("linux", "x86_64-linux-gnu", "static exe · .o · .so", "n"),
         ("windows", "x86_64-w64-mingw32", ".exe · .dll (msvcrt)", "e"),
         ("macos", "x86_64-apple-darwin", "Mach-O exe · .dylib", "e"),
         ("flat", "x86_64-unknown-elf", "kernels · boot loaders", "e"),
         ("riscv32", "riscv32-unknown-elf", "ESP32-C3 · CH32V · GD32V", "e"),
         ("riscv64", "riscv64-linux-gnu", "Linux boards · static ELF", "e"),
         ("riscv64-elf", "riscv64-unknown-elf", "bare metal · .bin .hex", "e"),
         ("aarch64", "aarch64-linux-gnu", "Raspberry Pi OS · static ELF", "e"),
         ("aarch64-elf", "aarch64-unknown-elf", "kernel8.img · Pi bare metal", "e")]
    out = [card(W, H),
           f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">TARGETS</text>',
           f'<text x="870" y="34" text-anchor="end" font-size="11.5" class="m mut" style="fill:{MUTED}">kcs prog.kc --target=&lt;name&gt;</text>']
    cw, ch, gx, gy = 276, 96, 16, 14
    for i, (name, trip, what, st) in enumerate(T):
        r, c = divmod(i, 3)
        x, y = 24 + c * (cw + gx), 52 + r * (ch + gy)
        col = GREEN if st == "n" else AMBER
        out.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="12" fill="{PANEL}" stroke="{col if st=="n" else BORDER}" stroke-width="{1.6 if st=="n" else 1}"/>')
        if st == "n":
            out.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="12" fill="none" stroke="{GREEN2}" stroke-width="1.6"><animate attributeName="stroke-opacity" values=".9;.15;.9" dur="2.6s" repeatCount="indefinite"/></rect>')
        # sweep flash (diagonal wave over the grid)
        beat = (r + c) * 0.35
        out.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="12" fill="{BLUE}" opacity="0"><animate attributeName="opacity" values="0;0;.13;0;0" keyTimes="0;{beat/6:.3f};{(beat+0.35)/6:.3f};{(beat+0.9)/6:.3f};1" dur="6s" repeatCount="indefinite"/></rect>')
        out.append(f'<circle cx="{x+20}" cy="{y+24}" r="5" fill="{col}"/>')
        if st == "n":
            out.append(f'<circle cx="{x+20}" cy="{y+24}" r="5" fill="none" stroke="{GREEN2}"><animate attributeName="r" values="5;11;5" dur="2.6s" repeatCount="indefinite"/><animate attributeName="stroke-opacity" values=".8;0;.8" dur="2.6s" repeatCount="indefinite"/></circle>')
        out.append(f'<text x="{x+36}" y="{y+29}" font-size="17" font-weight="700" class="m">{name}</text>')
        out.append(f'<text x="{x+16}" y="{y+55}" font-size="11.5" class="m mut" style="fill:{MUTED}">{trip}</text>')
        out.append(f'<text x="{x+16}" y="{y+78}" font-size="12.5" style="fill:{BLUE2}">{esc(what)}</text>')
    ly = H - 30
    out.append(f'<circle cx="30" cy="{ly-4}" r="5" fill="{GREEN}"/><text x="42" y="{ly}" font-size="11.5" class="mut" style="fill:{MUTED}">built, run and regression-tested natively (Linux x86-64 — including self-hosting)</text>')
    out.append(f'<circle cx="492" cy="{ly-4}" r="5" fill="{AMBER}"/><text x="504" y="{ly}" font-size="11.5" class="mut" style="fill:{MUTED}">verified in CPU/loader emulators only — not yet on real hardware</text>')
    write("targets.svg", svg(W, H, "KCS targets", "Nine output targets: Linux, Windows, macOS, flat x86-64, RISC-V 32/64 and AArch64, hosted and bare metal. Only Linux x86-64 has run natively.", "\n".join(out)))


# ───────────────────────────────────────────────────────────── bench chart
def _gmean(v):
    return math.exp(sum(math.log(x) for x in v) / len(v))


def bench():
    """Runtime chart: ns per unit of work, six kernels x seven language implementations (bench/data/languages.csv)."""
    import csv
    rows = list(csv.DictReader(open(os.path.join(ROOT, "bench", "data", "languages.csv"), encoding="utf-8")))
    cfgs = [r["config"] for r in rows]
    colors = {"KingCobra -O1": "#56d364", "KingCobra default": "#1f6f43", "Rust": "#f0883e", "LuaJIT": "#58a6ff",
              "Node.js": "#a5d6ff", "Lua 5.4": "#d2a8ff", "Python": "#f0b429"}
    kernels = [("fib", "fib(38)", "ns per call"), ("sieve", "sieve", "ns per element"), ("matmul", "matmul", "ns per mul-add"),
               ("collatz", "collatz", "ns per step"), ("fsqrt", "float sqrt", "ns per iteration"), ("isort", "insertion sort", "ns per shift")]
    W = 900
    PW, PH, x0s, y0 = 414, 168, (24, 462), 78
    lo, hi, BW = 0.1, 200.0, 190
    def wpx(v):
        return BW * (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
    H = y0 + 3 * PH + 14
    out = [card(W, H),
           f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">BENCHMARKS</text>',
           f'<text x="30" y="58" font-size="19" font-weight="700">Nanoseconds per unit of work, lower is faster</text>',
           f'<text x="870" y="34" text-anchor="end" font-size="11.5" class="mut" style="fill:{MUTED}">one pinned CPU · log scale · ★ fastest</text>',
           f'<text x="870" y="58" text-anchor="end" font-size="11.5" class="mut" style="fill:{MUTED}">exact work counts · best of 7 compiled, 3 JIT, 2 Lua, 1 Python</text>']
    TOT = 22.0
    for pi, (k, title, sub) in enumerate(kernels):
        r, c = divmod(pi, 2)
        x0, y = x0s[c], y0 + r * PH
        out.append(f'<rect x="{x0-10}" y="{y-6}" width="{PW-4}" height="{PH-8}" rx="10" fill="{PANEL}" stroke="{BORDER}"/>')
        out.append(f'<text x="{x0+4}" y="{y+14}" font-size="14" font-weight="700" class="m">{esc(title)}</text>')
        out.append(f'<text x="{x0+PW-24}" y="{y+14}" text-anchor="end" font-size="11" class="mut" style="fill:{MUTED}">{esc(sub)}</text>')
        bx = x0 + 112
        vals = {r_["config"]: float(r_[k]) for r_ in rows}
        best = min(vals.values())
        n = len(cfgs)
        for g in (1, 10, 100):
            gx = bx + wpx(g)
            out.append(f'<path d="M{gx:.1f} {y+24} V{y+24+n*17+2}" stroke="{BORDER}" stroke-width="1" stroke-dasharray="2 3"/>')
            out.append(f'<text x="{gx:.1f}" y="{y+24+n*17+13}" text-anchor="middle" font-size="9.5" class="m dim" style="fill:{DIM}">{g} ns</text>')
        for bi, cf in enumerate(cfgs):
            by = y + 26 + bi * 17
            v = vals[cf]
            w = wpx(v)
            s = 0.012 * bi + 0.012 * pi
            g1 = s + 0.05
            kt = f"0;{s:.4f};{g1:.4f};0.965;1"
            star = " ★" if v == best else ""
            weight = ' font-weight="700"' if v == best else ""
            out.append(f'<text x="{x0+4}" y="{by+10}" font-size="10" class="m" style="fill:{GREEN2 if cf.startswith("KingCobra -O1") else MUTED}">{esc(cf)}</text>')
            out.append(f'<rect x="{bx}" y="{by}" width="{w:.1f}" height="13" rx="3" fill="{colors[cf]}">'
                       f'<animate attributeName="width" values="0;0;{w:.1f};{w:.1f};0" keyTimes="{kt}" dur="{TOT}s" repeatCount="indefinite" calcMode="spline" keySplines="0 0 1 1;.2 .8 .2 1;0 0 1 1;.5 0 1 .5"/></rect>')
            out.append(f'<text x="{bx + w + 6:.1f}" y="{by+10.5}" font-size="10.5" class="m"{weight} style="fill:{GREEN2 if v==best else FG}">{v:.2f}{star}</text>')
    gm = {cf: _gmean([float(r_[k]) for k, _, _ in kernels]) for r_ in rows for cf in [r_["config"]]}
    out.append(f'<text x="30" y="{H-8}" font-size="10.5" class="mut" style="fill:{MUTED}">geometric mean (ns): ' +
               " · ".join(f"{cf} {gm[cf]:.2f}" for cf in cfgs) + "</text>")
    write("bench.svg", svg(W, H, "KCS against Rust, LuaJIT, Node.js, Lua and Python", "Log-scale bar charts of nanoseconds per unit of work for six kernels across seven language implementations.", "\n".join(out)))


def compile_chart():
    """Compile-time chart: seconds to compile the 20,006-line generated program (bench/data/compile_size_summary.csv)."""
    import csv
    rows = list(csv.DictReader(open(os.path.join(ROOT, "bench", "data", "compile_size_summary.csv"), encoding="utf-8")))
    rows.sort(key=lambda r: float(r["large_compile_s"]))
    W, rh, y0 = 900, 24, 84
    H = y0 + len(rows) * rh + 30
    lo, hi, BW = 0.03, 150.0, 430
    def wpx(v):
        return BW * (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
    bx = 190
    out = [card(W, H),
           f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">COMPILE SPEED</text>',
           f'<text x="30" y="58" font-size="19" font-weight="700">Seconds to compile a 20,000-line program, lower is faster</text>',
           f'<text x="870" y="34" text-anchor="end" font-size="11.5" class="mut" style="fill:{MUTED}">log scale · lines per second at right</text>']
    for g, lab in ((0.1, "0.1 s"), (1, "1 s"), (10, "10 s"), (100, "100 s")):
        gx = bx + wpx(g)
        out.append(f'<path d="M{gx:.1f} {y0-6} V{y0+len(rows)*rh}" stroke="{BORDER}" stroke-width="1" stroke-dasharray="2 3"/>')
        out.append(f'<text x="{gx:.1f}" y="{y0+len(rows)*rh+14}" text-anchor="middle" font-size="9.5" class="m dim" style="fill:{DIM}">{lab}</text>')
    for i, r in enumerate(rows):
        name, t, lps = r["compiler"], float(r["large_compile_s"]), int(r["large_lines_per_s"])
        y = y0 + i * rh
        is_k = name.startswith("kcs")
        col = GREEN2 if is_k else BLUE
        w = wpx(t)
        s = 0.01 * i
        out.append(f'<text x="{bx-10}" y="{y+13}" text-anchor="end" font-size="11" class="m" style="fill:{GREEN2 if is_k else MUTED}">{esc(name)}</text>')
        out.append(f'<rect x="{bx}" y="{y+2}" width="{w:.1f}" height="15" rx="3" fill="{col}" opacity="{1 if is_k else .75}">'
                   f'<animate attributeName="width" values="0;0;{w:.1f};{w:.1f};0" keyTimes="0;{s:.3f};{s+.05:.3f};.965;1" dur="18s" repeatCount="indefinite" calcMode="spline" keySplines="0 0 1 1;.2 .8 .2 1;0 0 1 1;.5 0 1 .5"/></rect>')
        out.append(f'<text x="{bx+w+6:.1f}" y="{y+14}" font-size="10.5" class="m" style="fill:{FG}">{t:.3g} s</text>')
        out.append(f'<text x="870" y="{y+14}" text-anchor="end" font-size="10.5" class="m" style="fill:{MUTED}">{lps:,} lines/s</text>')
    write("compile.svg", svg(W, H, "Compile speed of KCS against GCC, Rust, Go, Zig and Nim", "Log-scale bars of seconds to compile a 20,006-line generated program with each toolchain.", "\n".join(out)))


# ───────────────────────────────────────────────────────────── divider
def divider():
    W, H = 900, 8
    body = (f'<rect width="{W}" height="2" y="3" rx="1" fill="{BORDER}"/>'
            f'<rect y="2" width="220" height="4" rx="2" fill="url(#dv)"><animate attributeName="x" values="-220;900" dur="4.5s" repeatCount="indefinite"/></rect>')
    defs = f'<linearGradient id="dv"><stop offset="0" stop-color="{GREEN}" stop-opacity="0"/><stop offset=".5" stop-color="{GREEN2}"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></linearGradient>'
    write("divider.svg", svg(W, H, "divider", "decorative divider", body, defs))


if __name__ == "__main__":
    hero(); stats(); terminal(); bootstrap(); pipeline(); optimizer(); targets(); divider()
    if os.path.exists(os.path.join(ROOT, "bench", "data", "languages.csv")):
        bench()
    if os.path.exists(os.path.join(ROOT, "bench", "data", "compile_size_summary.csv")):
        compile_chart()
