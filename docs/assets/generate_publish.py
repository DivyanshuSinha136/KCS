#!/usr/bin/env python3
"""Generates the animated SVGs used by kcs.toml.md (banner, file anatomy, flag pipeline, profiles, dependency sources,
publish checklist, section icons).   Run:  python3 docs/assets/generate_publish.py

Pure SMIL animation, no JavaScript, so GitHub renders every file inside <img>.  Output: docs/assets/publish/.
"""
import os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "publish")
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
    out = [card(W, H, 18), f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#glow)"/>']
    tags = ["v0.1.0", "v1.0.0", "v1.2.0", "v2.0.0", "sha256-…", "kcs.lock", "index/name", "v1.0.1"]
    for i in range(10):
        t = tags[i % len(tags)]
        c = [BLUE, PURPLE, GREEN2, AMBER][i % 4]
        x = 28 + i * 87
        for yy in (30 + (i % 3) * 8, 250 - (i % 3) * 8):
            out.append(f'<g opacity=".3"><rect x="{x}" y="{yy}" width="{len(t)*7+16}" height="24" rx="12" fill="{c}" fill-opacity=".12" stroke="{c}"/><text x="{x+8}" y="{yy+16}" font-size="11.5" class="m" style="fill:{c}">{esc(t)}</text>'
                       f'<animate attributeName="opacity" values=".12;.5;.12" dur="{3+i%4}s" begin="{i*.3}s" repeatCount="indefinite"/></g>')
    out.append(f'<rect x="170" y="62" width="560" height="176" rx="18" fill="{BG}" fill-opacity=".94" stroke="{BORDER}"/>')
    out.append(f'<text x="450" y="96" text-anchor="middle" font-size="12" class="m" letter-spacing="3.5" style="fill:{GREEN}">KINGCOBRA · SHARE YOUR CODE</text>')
    out.append(f'<text x="450" y="146" text-anchor="middle" font-size="38" font-weight="800">Publishing Packages</text>')
    out.append(f'<text x="450" y="174" text-anchor="middle" font-size="13.5" style="fill:{MUTED}">a git tag · a checksum · an optional registry</text>')
    for i, (t, c) in enumerate([("test", GREEN2), ("tag", AMBER), ("publish", PURPLE), ("install", BLUE)]):
        x = 262 + i * 98
        out.append(f'<rect x="{x}" y="192" width="86" height="32" rx="16" fill="{c}" fill-opacity=".16" stroke="{c}"><animate attributeName="fill-opacity" values=".08;.45;.08" dur="4s" begin="{i}s" repeatCount="indefinite"/></rect><text x="{x+43}" y="213" text-anchor="middle" font-size="12.5" font-weight="700" class="m" style="fill:{FG}">{t}</text>')
    defs = (f'<radialGradient id="glow" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="{PURPLE}" stop-opacity=".15"/><stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></radialGradient>')
    write("hero.svg", svg(W, H, "Publishing KingCobra packages", "Animated banner: test, tag, publish and install pills glow in turn.", "\n".join(out), defs))


def flow():
    W, H = 900, 330
    out = [card(W, H), label(W, "THE RELEASE FLOW", "Seven steps from code to somebody else's import")]
    st = [("1  test", "kcs test", GREEN2), ("2  version", "edit kcs.toml", BLUE), ("3  commit", "git commit", BLUE2), ("4  publish", "kcs publish", PURPLE),
          ("5  push tag", "git push / --push", AMBER), ("6  registry", "index line", TEAL), ("7  install", "kcs add / install", GREEN2)]
    for i, (a, b, c) in enumerate(st):
        x = 30 + (i % 4) * 215
        y = 92 + (i // 4) * 110
        out.append(f'<rect x="{x}" y="{y}" width="190" height="78" rx="14" fill="{PANEL}" stroke="{c}" stroke-opacity=".85"/><text x="{x+95}" y="{y+34}" text-anchor="middle" font-size="15" font-weight="800" class="m" style="fill:{c}">{a}</text><text x="{x+95}" y="{y+56}" text-anchor="middle" font-size="12" class="m" style="fill:{MUTED}">{b}</text>')
        if i % 4 < 3 and i < 6:
            out.append(arrow(x + 192, y + 39, x + 213, y + 39, DIM))
    out.append(f'<path d="M125 172 V190" stroke="none"/>')
    out.append(f'<circle r="6" fill="{AMBER}"><animateMotion dur="9s" repeatCount="indefinite" path="M125 131 L340 131 L555 131 L770 131 L770 150 L125 150 L125 241 L340 241 L555 241"/></circle>')
    out.append(f'<text x="30" y="312" font-size="12" style="fill:{MUTED}">no registry needed: steps 1–5 alone make a package that anyone can install from your git URL — a registry only adds a name</text>')
    write("flow.svg", svg(W, H, "Release flow", "Test, set the version, commit, kcs publish, push the tag, update the registry, and users install it.", "\n".join(out)))


def tree():
    W, H = 900, 330
    out = [card(W, H), label(W, "PACKAGE LAYOUT", "A package is a git repository with kcs.toml at its root")]
    items = [(0, "greetlib/", MUTED, ""), (1, "kcs.toml", PURPLE, "name · version · license · repository · entry"), (1, "greetlib.kc", GREEN2, "the public file: import \"greetlib.kc\""), (1, "src/…", BLUE, "internal files, imported relatively"),
             (1, "tests/", AMBER, "kcs test runs every *.kc in here"), (1, "README.md  LICENSE", BLUE2, "shown on the hosting site, required by users"), (1, ".gitignore", DIM, "build/  vendor/")]
    for i, (lvl, n, c, d) in enumerate(items):
        y = 92 + i * 30
        x = 40 + lvl * 34
        out.append(f'<g opacity="0"><text x="{x}" y="{y}" font-size="14" font-weight="700" class="m" style="fill:{c}">{esc(n)}</text><text x="330" y="{y}" font-size="12.5" style="fill:{MUTED}">{esc(d)}</text>'
                   f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{.03+i*.08:.2f};{.1+i*.08:.2f};.94;1" dur="9s" repeatCount="indefinite"/></g>')
        if lvl:
            out.append(f'<path d="M44 {y-18} V{y-5} H{x-8}" stroke="{BORDER}" fill="none"/>')
    out.append(f'<text x="30" y="312" font-size="12" style="fill:{MUTED}">name the public file like the package: import "greetlib.kc" finds greetlib/greetlib.kc — a file inside src/ needs import "greetlib/src/greetlib.kc"</text>')
    write("tree.svg", svg(W, H, "Package layout", "kcs.toml, the public file named like the package, src, tests, README and LICENSE.", "\n".join(out)))


def checks():
    W, H = 900, 340
    out = [card(W, H), label(W, "kcs publish", "Nine gates, in this order")]
    g = [("name", "a-z 0-9 _ -", BLUE), ("version", "valid, no leading .", BLUE), ("license", "required", PURPLE), ("repository", "registry only", PURPLE), ("no path deps", "git / registry", ORANGE),
         ("no [patch]", "remove them", RED), ("git repo", "clean tree", AMBER), ("tag v<ver>", "created / same commit", GREEN2), ("new version", "registry: not listed", TEAL)]
    for i, (a, b, c) in enumerate(g):
        x = 30 + (i % 3) * 285
        y = 84 + (i // 3) * 76
        out.append(f'<rect x="{x}" y="{y}" width="265" height="62" rx="12" fill="{PANEL}" stroke="{BORDER}"/>'
                   f'<circle cx="{x+28}" cy="{y+31}" r="14" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="2"/>'
                   f'<path d="M{x+21} {y+31} l5 5 l9 -10" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="26" stroke-dashoffset="26"><animate attributeName="stroke-dashoffset" values="26;0;0;26" keyTimes="0;.08;.9;1" dur="9s" begin="{i*.5}s" repeatCount="indefinite"/></path>'
                   f'<text x="{x+54}" y="{y+28}" font-size="14" font-weight="700" class="m">{esc(a)}</text><text x="{x+54}" y="{y+48}" font-size="12" style="fill:{MUTED}">{esc(b)}</text>')
    out.append(f'<text x="30" y="324" font-size="12" style="fill:{MUTED}">any failed gate stops with a one-line reason; nothing is written until every gate passes (and the tag push, if you asked for it, succeeds)</text>')
    write("checks.svg", svg(W, H, "Publish gates", "Nine checks: name, version, license, repository, no path dependencies, no patch entries, clean git repository, tag, new version.", "\n".join(out)))


def routes():
    W, H = 900, 330
    out = [card(W, H), label(W, "HOW OTHERS GET IT", "Three routes, one lock file")]
    rt = [("git URL", "kcs add github.com/you/greetlib@1.2.0", PURPLE), ("registry", "kcs add greetlib      ([registry] url)", BLUE), ("global install", "kcs install github.com/you/greetlib@1.2.0", GREEN2)]
    for i, (a, b, c) in enumerate(rt):
        y = 86 + i * 70
        out.append(f'<rect x="30" y="{y}" width="500" height="56" rx="12" fill="{PANEL}" stroke="{c}" stroke-opacity=".85"/><text x="48" y="{y+24}" font-size="14" font-weight="800" style="fill:{c}">{a}</text><text x="48" y="{y+44}" font-size="12" class="m" style="fill:{FG}">{esc(b)}</text>')
        out.append(arrow(532, y + 28, 600, 135 + (i - 1) * 12, c))
    out.append(f'<rect x="602" y="104" width="268" height="92" rx="14" fill="{PANEL}" stroke="{TEAL}" stroke-width="2"/><text x="736" y="140" text-anchor="middle" font-size="16" font-weight="800" class="m">kcs.lock</text><text x="736" y="162" text-anchor="middle" font-size="12" style="fill:{MUTED}">commit + SHA-256 of the files</text><text x="736" y="182" text-anchor="middle" font-size="12" style="fill:{MUTED}">a changed tag is refused</text>')
    out.append(f'<text x="30" y="316" font-size="12" style="fill:{MUTED}">projects use add (kcs.toml + kcs.lock); install puts a package in ~/.kcs/packages so import finds it from anywhere</text>')
    write("routes.svg", svg(W, H, "How others get a package", "A git URL dependency, a registry dependency and a global install all end up pinned by checksum.", "\n".join(out)))


def versions():
    W, H = 900, 270
    out = [card(W, H), label(W, "VERSIONS ARE FOREVER", "Publish a new number; yank a bad one")]
    vs = [("1.0.0", "yanked", RED), ("1.1.0", "ok", GREEN2), ("1.2.0", "ok", GREEN2), ("2.0.0", "next", BLUE)]
    out.append(f'<path d="M50 140 H850" stroke="{BORDER}" stroke-width="3"/>')
    for i, (v, s, c) in enumerate(vs):
        x = 110 + i * 220
        out.append(f'<circle cx="{x}" cy="140" r="14" fill="{PANEL}" stroke="{c}" stroke-width="3"><animate attributeName="r" values="12;16;12" dur="{3+i%2}s" begin="{i*.4}s" repeatCount="indefinite"/></circle>'
                   f'<text x="{x}" y="108" text-anchor="middle" font-size="15" font-weight="800" class="m" style="fill:{c}">v{v}</text><text x="{x}" y="182" text-anchor="middle" font-size="12" style="fill:{MUTED}">{s}</text>')
    out.append(f'<text x="30" y="226" font-size="12.5" class="m" style="fill:{FG}">same number twice → "already in the registry (versions are immutable: bump the version)"</text>')
    out.append(f'<text x="30" y="248" font-size="12.5" class="m" style="fill:{FG}">kcs yank greetlib@1.0.0 → hidden from new projects; locked projects keep working</text>')
    write("versions.svg", svg(W, H, "Versions", "Each version is published once; a bad version is yanked, not deleted.", "\n".join(out)))


def icon(kind, c):
    if kind == "box":
        return f'<path d="M48 16 L78 30 V62 L48 78 L18 62 V30 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3" stroke-linejoin="round"/><path d="M18 30 L48 46 L78 30 M48 46 V78" fill="none" stroke="{c}" stroke-width="3"/><circle cx="48" cy="46" r="4" fill="{FG}"><animate attributeName="r" values="3;6;3" dur="2s" repeatCount="indefinite"/></circle>'
    if kind == "tag":
        return f'<path d="M18 20 H50 L80 50 L50 80 L20 50 Z" transform="rotate(0)" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3" stroke-linejoin="round"/><circle cx="34" cy="36" r="5" fill="{c}"><animate attributeName="opacity" values="1;.3;1" dur="2s" repeatCount="indefinite"/></circle>'
    if kind == "git":
        return f'<circle cx="30" cy="26" r="7" fill="{c}"/><circle cx="30" cy="70" r="7" fill="{c}"/><circle cx="66" cy="46" r="7" fill="{c}"><animate attributeName="r" values="6;9;6" dur="2.4s" repeatCount="indefinite"/></circle><path d="M30 33 V63 M30 50 Q30 46 60 46" fill="none" stroke="{c}" stroke-width="3.5"/>'
    if kind == "shield":
        return f'<path d="M48 14 L76 26 V48 Q76 68 48 82 Q20 68 20 48 V26 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><path d="M34 48 l10 10 l18 -20" fill="none" stroke="{c}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="46" stroke-dashoffset="46"><animate attributeName="stroke-dashoffset" values="46;0;0;46" keyTimes="0;.3;.8;1" dur="3s" repeatCount="indefinite"/></path>'
    if kind == "registry":
        return "".join(f'<rect x="20" y="{22+i*19}" width="56" height="14" rx="4" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="2.5"/><circle cx="30" cy="{29+i*19}" r="2.5" fill="{c}"><animate attributeName="opacity" values="1;.2;1" dur="1.6s" begin="{i*.4}s" repeatCount="indefinite"/></circle>' for i in range(3))
    if kind == "rocket":
        return f'<path d="M48 14 Q68 30 64 58 H32 Q28 30 48 14 Z" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="3" stroke-linejoin="round"/><circle cx="48" cy="36" r="6" fill="{c}"/><path d="M40 62 L48 80 L56 62" fill="{AMBER}"><animate attributeName="opacity" values="1;.3;1" dur="0.8s" repeatCount="indefinite"/></path>'
    if kind == "yank":
        return f'<circle cx="48" cy="48" r="28" fill="none" stroke="{c}" stroke-width="4"/><path d="M30 66 L66 30" stroke="{c}" stroke-width="4" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.8s" repeatCount="indefinite"/></path>'
    if kind == "search":
        return f'<circle cx="42" cy="42" r="20" fill="none" stroke="{c}" stroke-width="4"><animate attributeName="r" values="18;22;18" dur="2.4s" repeatCount="indefinite"/></circle><path d="M57 57 L78 78" stroke="{c}" stroke-width="5" stroke-linecap="round"/>'
    if kind == "download":
        return f'<path d="M48 18 V58 M32 44 L48 60 L64 44" fill="none" stroke="{c}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"><animateTransform attributeName="transform" type="translate" values="0 -3;0 5;0 -3" dur="2s" repeatCount="indefinite"/></path><path d="M20 76 H76" stroke="{c}" stroke-width="4.5" stroke-linecap="round"/>'
    if kind == "ci":
        return f'<circle cx="48" cy="48" r="26" fill="none" stroke="{c}" stroke-width="4" stroke-dasharray="14 8"><animateTransform attributeName="transform" type="rotate" from="0 48 48" to="360 48 48" dur="6s" repeatCount="indefinite"/></circle><path d="M38 34 L62 48 L38 62 Z" fill="{c}"/>'
    if kind == "warn":
        return f'<path d="M48 16 L80 72 H16 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><path d="M48 36 V54" stroke="{c}" stroke-width="5" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path><circle cx="48" cy="63" r="3.2" fill="{c}"/>'
    raise KeyError(kind)


ICONS = [("box", PURPLE), ("tag", AMBER), ("git", ORANGE), ("shield", GREEN2), ("registry", BLUE), ("rocket", PURPLE), ("yank", RED), ("search", TEAL), ("download", BLUE2), ("ci", GREEN2), ("warn", RED)]


def icons():
    for k, c in ICONS:
        body = (f'<rect x=".5" y=".5" width="95" height="95" rx="22" fill="{PANEL}" stroke="{BORDER}"/><rect x=".5" y=".5" width="95" height="95" rx="22" fill="{c}" opacity=".06"/>' + icon(k, c))
        write(f"icon-{k}.svg", svg(96, 96, f"{k} icon", f"Animated icon: {k}.", body))


if __name__ == "__main__":
    hero(); flow(); tree(); checks(); routes(); versions(); icons()
