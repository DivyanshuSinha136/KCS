#!/usr/bin/env python3
"""Generates the animated SVGs used by CLI.md (terminal banner, command map, two modes, profiles, targets, diagnostics,
exit status, icons).   Run:  python3 docs/assets/generate_cli.py

Pure SMIL animation, no JavaScript, so GitHub renders every file inside <img>.  Output: docs/assets/cli/.
"""
import os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "cli")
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



def hero():
    W, H = 900, 300
    out = [card(W, H, 18)]
    out.append(f'<rect x="60" y="34" width="780" height="232" rx="14" fill="{PANEL}" stroke="{BORDER}"/>')
    for i, c in enumerate([RED, AMBER, GREEN]):
        out.append(f'<circle cx="{84+i*20}" cy="56" r="6" fill="{c}"/>')
    out.append(f'<text x="450" y="60" text-anchor="middle" font-size="12" class="m" style="fill:{MUTED}">kcs — the KingCobra compiler suite</text>')
    lines = [("$ kcs new hello", FG, ""), ("  created kcs.toml  src/main.kc  tests/smoke.kc", MUTED, ""), ("$ kcs run", FG, ""), ("   Compiling hello v0.1.0 (debug)", GREEN2, ""),
             ("Hello from KingCobra!", FG, ""), ("$ kcs test", FG, ""), ("test result: ok. 1 passed; 0 failed", GREEN2, "")]
    for i, (t, c, _) in enumerate(lines):
        y = 92 + i * 24
        out.append(f'<text x="86" y="{y}" font-size="14" class="m" style="fill:{c}" opacity="0">{esc(t)}<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{.04+i*.1:.2f};{.06+i*.1:.2f};.95;1" dur="10s" repeatCount="indefinite"/></text>')
    out.append(f'<rect x="86" y="{92+7*24-12}" width="9" height="16" fill="{GREEN}"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>')
    out.append(f'<text x="450" y="290" text-anchor="middle" font-size="11" class="m" letter-spacing="3" style="fill:{GREEN}">THE kcs COMMAND LINE</text>')
    write("hero.svg", svg(W, H, "The kcs command line", "Animated terminal: kcs new, kcs run and kcs test.", "\n".join(out)))


def cmdmap():
    W, H = 900, 400
    out = [card(W, H), label(W, "COMMAND MAP", "Every kcs command, grouped by what it is for")]
    groups = [("build & run", GREEN2, ["build", "run", "check", "test", "watch"]),
              ("projects", BLUE, ["init", "new", "clean"]),
              ("installed packages", PURPLE, ["install", "uninstall", "use", "list", "paths"]),
              ("dependencies", AMBER, ["add", "remove", "update", "fetch", "vendor", "verify", "tree", "patch"]),
              ("sharing", ORANGE, ["publish", "search", "yank", "hash", "get"]),
              ("tools", TEAL, ["doctor", "targets", "explain", "completions", "help", "version"])]
    for i, (g, c, cmds) in enumerate(groups):
        x = 30 + (i % 3) * 285
        y = 84 + (i // 3) * 150
        out.append(f'<rect x="{x}" y="{y}" width="265" height="134" rx="14" fill="{PANEL}" stroke="{c}" stroke-opacity=".8"/><text x="{x+16}" y="{y+26}" font-size="13.5" font-weight="800" style="fill:{c}">{esc(g)}</text>')
        cx, cy = x + 16, y + 40
        for j, cm in enumerate(cmds):
            w = len(cm) * 8 + 16
            if cx + w > x + 255:
                cx = x + 16; cy += 30
            out.append(f'<rect x="{cx}" y="{cy}" width="{w}" height="24" rx="12" fill="{c}" fill-opacity=".12" stroke="{c}"><animate attributeName="fill-opacity" values=".08;.4;.08" dur="6s" begin="{(i*3+j)*.25:.2f}s" repeatCount="indefinite"/></rect><text x="{cx+w/2}" y="{cy+16}" text-anchor="middle" font-size="12" class="m">{cm}</text>')
            cx += w + 6
    write("cmdmap.svg", svg(W, H, "Command map", "Build and run, projects, installed packages, dependencies, sharing and tools.", "\n".join(out)))


def modes():
    W, H = 900, 320
    out = [card(W, H), label(W, "TWO WAYS TO CALL IT", "Project commands and the classic compiler line")]
    out.append(f'<rect x="30" y="84" width="410" height="190" rx="14" fill="{PANEL}" stroke="{GREEN2}" stroke-opacity=".85"/>')
    out.append(f'<text x="48" y="112" font-size="15" font-weight="800" style="fill:{GREEN2}">kcs &lt;command&gt;</text>')
    for i, t in enumerate(["kcs run", "kcs build --release", "kcs test", "kcs watch check"]):
        out.append(f'<text x="48" y="{142+i*24}" font-size="13.5" class="m">{esc(t)}</text>')
    out.append(f'<text x="48" y="250" font-size="12" style="fill:{MUTED}">reads kcs.toml · profiles · cache · progress lines</text>')
    out.append(f'<rect x="460" y="84" width="410" height="190" rx="14" fill="{PANEL}" stroke="{PURPLE}" stroke-opacity=".85"/>')
    out.append(f'<text x="478" y="112" font-size="15" font-weight="800" style="fill:{PURPLE}">kcs [options] file.kc</text>')
    for i, t in enumerate(["kcs hello.kc", "kcs -O1 -o hello hello.kc", "kcs --target=windows hello.kc", "kcs -c lib.kc -o lib.o"]):
        out.append(f'<text x="478" y="{142+i*24}" font-size="13.5" class="m">{esc(t)}</text>')
    out.append(f'<text x="478" y="250" font-size="12" style="fill:{MUTED}">GCC-style · one command line · writes a.out or -o</text>')
    out.append(f'<circle r="5" fill="{AMBER}"><animateMotion dur="5s" repeatCount="indefinite" path="M240 286 H660"/></circle>')
    out.append(f'<text x="450" y="304" text-anchor="middle" font-size="12" style="fill:{MUTED}">the first word decides: a command name, or anything else is treated as a source file</text>')
    write("modes.svg", svg(W, H, "Two calling styles", "Project commands that read kcs.toml, and a GCC-style classic command line.", "\n".join(out)))


def profiles():
    W, H = 900, 300
    out = [card(W, H), label(W, "PROFILES", "debug for the edit loop, --release for shipping")]
    rows = [("debug", "-O0 -g  ·  symbols", 16.6, BLUE, "build/debug/hello  16.6 KB"), ("release", "-O1  ·  no symbols", 8.0, GREEN2, "build/release/hello  8.0 KB")]
    for i, (n, d, kb, c, f) in enumerate(rows):
        y = 92 + i * 70
        w = kb / 16.6 * 420
        out.append(f'<text x="30" y="{y+16}" font-size="15" font-weight="800" class="m" style="fill:{c}">{n}</text><text x="30" y="{y+36}" font-size="11.5" style="fill:{MUTED}">{d}</text>')
        out.append(f'<rect x="170" y="{y}" width="{w:.0f}" height="34" rx="8" fill="{c}" fill-opacity=".2" stroke="{c}"><animate attributeName="width" values="0;{w:.0f};{w:.0f}" keyTimes="0;.3;1" dur="5s" repeatCount="indefinite"/></rect>')
        out.append(f'<text x="{170+w+12:.0f}" y="{y+22}" font-size="12.5" class="m">{esc(f)}</text>')
    out.append(f'<text x="30" y="258" font-size="12" style="fill:{MUTED}">hello world, measured with kcs 2.6.0 on Linux — your sizes will differ with your code</text>')
    write("profiles.svg", svg(W, H, "Profiles", "The debug profile is -O0 with symbols, the release profile is -O1 without; the hello program is 16.6 KB against 8.0 KB.", "\n".join(out)))


def targets():
    W, H = 900, 380
    out = [card(W, H), label(W, "kcs targets", "Native code for nine targets — no assembler, no linker")]
    rows = [("linux", ".o  .so  exe", GREEN2), ("windows", ".exe  .dll", BLUE), ("macos", "Mach-O  .dylib", AMBER), ("flat", "flat .bin (kernels)", ORANGE), ("riscv32", ".bin .hex .elf", PURPLE),
            ("riscv64", "static ELF (Linux)", PURPLE), ("riscv64-elf", ".bin .hex .elf", PURPLE), ("aarch64", "static ELF (Pi OS)", TEAL), ("aarch64-elf", "kernel8.img · .hex · .elf", TEAL)]
    for i, (n, d, c) in enumerate(rows):
        x = 30 + (i % 3) * 285
        y = 84 + (i // 3) * 90
        out.append(f'<rect x="{x}" y="{y}" width="265" height="74" rx="12" fill="{PANEL}" stroke="{c}" stroke-opacity=".8"/><circle cx="{x+26}" cy="{y+37}" r="7" fill="{c}"><animate attributeName="r" values="5;9;5" dur="{2.4+(i%3)*.5}s" begin="{i*.2}s" repeatCount="indefinite"/></circle>'
                   f'<text x="{x+48}" y="{y+32}" font-size="14.5" font-weight="800" class="m">--target={esc(n) if False else esc(n)}</text><text x="{x+48}" y="{y+54}" font-size="12" style="fill:{MUTED}">{esc(d)}</text>')
    out.append(f'<text x="30" y="362" font-size="12" style="fill:{MUTED}">macOS output is written but has never been run on a real Mac · the x86-64 -O1 optimizer is x86-64 only</text>')
    write("targets.svg", svg(W, H, "Targets", "linux, windows, macos, flat, riscv32, riscv64, riscv64-elf, aarch64 and aarch64-elf.", "\n".join(out)))


def diag():
    W, H = 900, 300
    out = [card(W, H), label(W, "DIAGNOSTICS", "Every error has a place, a stable code and a hint")]
    out.append(f'<rect x="30" y="84" width="840" height="130" rx="12" fill="{PANEL}" stroke="{BORDER}"/>')
    out.append(f'<text x="48" y="112" font-size="13.5" class="m"><tspan style="fill:{BLUE}">bad.kc:1:38:</tspan> <tspan style="fill:{RED}">error:</tspan> undefined name \'count\' <tspan style="fill:{PURPLE}">[KC0201]</tspan></text>')
    out.append(f'<text x="48" y="138" font-size="13.5" class="m" style="fill:{MUTED}">&#160;&#160;&#160;1 | fn main() -&gt; int {{ let x = 1; return count; }}</text>')
    out.append(f'<text x="48" y="160" font-size="13.5" class="m" style="fill:{RED}">&#160;&#160;&#160;&#160;&#160;|&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;&#160;^</text>')
    out.append(f'<text x="48" y="186" font-size="13.5" class="m" style="fill:{GREEN2}">&#160;&#160;&#160;&#160;&#160;= help: declare it with let/var/const, … (kcs explain KC0201)</text>')
    for i, (x, t, c) in enumerate([(104, "file:line:col", BLUE), (318, "kind", RED), (560, "stable code", PURPLE), (700, "hint", GREEN2)]):
        out.append(f'<g><path d="M{x} 238 V222" stroke="{c}" stroke-width="2"/><text x="{x}" y="256" text-anchor="middle" font-size="12.5" font-weight="700" style="fill:{c}">{t}</text><animate attributeName="opacity" values=".3;1;.3" dur="4s" begin="{i}s" repeatCount="indefinite"/></g>')
    out.append(f'<text x="30" y="284" font-size="12" style="fill:{MUTED}">kcs explain KC0201 shows the meaning, an example and the fix · -fdiagnostics-format=json prints one JSON object per line</text>')
    write("diag.svg", svg(W, H, "Diagnostics", "The anatomy of a kcs error: location, kind, stable error code, source line, caret and help line.", "\n".join(out)))


def exits():
    W, H = 900, 262
    out = [card(W, H), label(W, "EXIT STATUS", "What a script can rely on")]
    rows = [("0", "success", GREEN2), ("1", "compile errors · failed tests · warnings under -Werror", RED), ("2", "usage errors (bad command line, missing manifest)", AMBER)]
    for i, (n, d, c) in enumerate(rows):
        y = 84 + i * 50
        out.append(f'<circle cx="52" cy="{y+18}" r="17" fill="{c}" fill-opacity=".16" stroke="{c}" stroke-width="2.5"><animate attributeName="fill-opacity" values=".1;.5;.1" dur="3s" begin="{i}s" repeatCount="indefinite"/></circle><text x="52" y="{y+24}" text-anchor="middle" font-size="17" font-weight="800" class="m">{n}</text><text x="86" y="{y+24}" font-size="14">{esc(d)}</text>')
    out.append(f'<text x="30" y="250" font-size="12" style="fill:{MUTED}">kcs run returns the program\'s own exit status</text>')
    write("exits.svg", svg(W, H, "Exit status", "0 success, 1 compile errors or failed tests, 2 usage errors.", "\n".join(out)))


def icon(kind, c):
    if kind == "terminal":
        return f'<rect x="14" y="20" width="68" height="56" rx="8" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3"/><path d="M26 38 L38 48 L26 58" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/><path d="M44 60 H62" stroke="{c}" stroke-width="4" stroke-linecap="round"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></path>'
    if kind == "build":
        return f'<path d="M20 70 L50 40 M44 24 Q58 20 68 30 L58 38 L64 44 L74 34 Q78 48 66 58 Q60 62 54 60 L28 78 Q20 80 18 74 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3" stroke-linejoin="round"><animateTransform attributeName="transform" type="rotate" values="-4 48 48;4 48 48;-4 48 48" dur="2s" repeatCount="indefinite"/></path>'
    if kind == "run":
        return f'<circle cx="48" cy="48" r="30" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3.5"/><path d="M40 33 L64 48 L40 63 Z" fill="{c}"><animate attributeName="opacity" values="1;.5;1" dur="1.6s" repeatCount="indefinite"/></path>'
    if kind == "check":
        return f'<circle cx="48" cy="48" r="30" fill="none" stroke="{c}" stroke-width="3.5"/><path d="M33 49 l10 11 l21 -24" fill="none" stroke="{c}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="52" stroke-dashoffset="52"><animate attributeName="stroke-dashoffset" values="52;0;0;52" keyTimes="0;.3;.8;1" dur="3s" repeatCount="indefinite"/></path>'
    if kind == "test":
        return f'<path d="M38 16 H58 M42 16 V40 L22 74 Q18 82 28 82 H68 Q78 82 74 74 L54 40 V16" fill="{c}" fill-opacity=".12" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><circle cx="42" cy="66" r="4" fill="{c}"><animate attributeName="cy" values="68;56;68" dur="1.8s" repeatCount="indefinite"/></circle><circle cx="56" cy="70" r="3" fill="{c}"><animate attributeName="cy" values="70;60;70" dur="2.3s" repeatCount="indefinite"/></circle>'
    if kind == "watch":
        return f'<path d="M10 48 Q48 12 86 48 Q48 84 10 48 Z" fill="none" stroke="{c}" stroke-width="3.5"/><circle cx="48" cy="48" r="11" fill="{c}"><animate attributeName="r" values="8;12;8" dur="2s" repeatCount="indefinite"/></circle>'
    if kind == "target":
        return f'<circle cx="48" cy="48" r="30" fill="none" stroke="{c}" stroke-width="3.5"/><circle cx="48" cy="48" r="17" fill="none" stroke="{c}" stroke-width="3.5"/><circle cx="48" cy="48" r="5" fill="{c}"><animate attributeName="r" values="4;8;4" dur="2s" repeatCount="indefinite"/></circle>'
    if kind == "doctor":
        return f'<path d="M36 16 H60 V36 H80 V60 H60 V80 H36 V60 H16 V36 H36 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"><animate attributeName="fill-opacity" values=".1;.4;.1" dur="2s" repeatCount="indefinite"/></path>'
    if kind == "explain":
        return f'<circle cx="48" cy="48" r="30" fill="{c}" fill-opacity=".12" stroke="{c}" stroke-width="3.5"/><text x="48" y="62" text-anchor="middle" font-size="40" font-weight="800" style="fill:{c}">?<animate attributeName="opacity" values="1;.4;1" dur="2s" repeatCount="indefinite"/></text>'
    if kind == "shell":
        return f'<rect x="14" y="26" width="68" height="44" rx="8" fill="none" stroke="{c}" stroke-width="3.5"/><path d="M24 38 H36 M24 48 H50" stroke="{c}" stroke-width="3.5" stroke-linecap="round"/><path d="M58 52 L66 58 L58 64" fill="none" stroke="{c}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><animate attributeName="opacity" values="1;.2;1" dur="1.4s" repeatCount="indefinite"/></path>'
    if kind == "flag":
        return f'<path d="M26 14 V82" stroke="{c}" stroke-width="4" stroke-linecap="round"/><path d="M26 18 H70 L60 34 L70 50 H26 Z" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"><animate attributeName="d" values="M26 18 H70 L60 34 L70 50 H26 Z;M26 18 H74 L62 34 L74 50 H26 Z;M26 18 H70 L60 34 L70 50 H26 Z" dur="2.4s" repeatCount="indefinite"/></path>'
    if kind == "env":
        return f'<path d="M30 20 Q16 20 16 34 V40 Q16 48 8 48 Q16 48 16 56 V62 Q16 76 30 76 M66 20 Q80 20 80 34 V40 Q80 48 88 48 Q80 48 80 56 V62 Q80 76 66 76" fill="none" stroke="{c}" stroke-width="3.5" stroke-linecap="round"/><circle cx="48" cy="48" r="6" fill="{c}"><animate attributeName="r" values="4;8;4" dur="2s" repeatCount="indefinite"/></circle>'
    raise KeyError(kind)


ICONS = [("terminal", GREEN2), ("build", AMBER), ("run", GREEN2), ("check", BLUE), ("test", PURPLE), ("watch", TEAL), ("target", ORANGE), ("doctor", RED), ("explain", BLUE2), ("shell", GREEN2), ("flag", AMBER), ("env", PURPLE)]


def icons():
    for k, c in ICONS:
        body = (f'<rect x=".5" y=".5" width="95" height="95" rx="22" fill="{PANEL}" stroke="{BORDER}"/><rect x=".5" y=".5" width="95" height="95" rx="22" fill="{c}" opacity=".06"/>' + icon(k, c))
        write(f"icon-{k}.svg", svg(96, 96, f"{k} icon", f"Animated icon: {k}.", body))


if __name__ == "__main__":
    hero(); cmdmap(); modes(); profiles(); targets(); diag(); exits(); icons()
