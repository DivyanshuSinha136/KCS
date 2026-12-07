#!/usr/bin/env python3
"""Generates the animated SVGs used by kcs.toml.md (banner, file anatomy, flag pipeline, profiles, dependency sources,
publish checklist, section icons).   Run:  python3 docs/assets/generate_kcstoml.py

Pure SMIL animation, no JavaScript, so GitHub renders every file inside <img>.  Output: docs/assets/kcstoml/.
"""
import os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "kcstoml")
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


# ─────────────────────────────────────────────────────────────── banner
def hero():
    W, H = 900, 300
    lines = [("[package]", PURPLE), ('name = "hello"', BLUE2), ('version = "0.1.0"', GREEN2), ("[build]", PURPLE), ("opt = 1", ORANGE),
             ("[profile.release]", PURPLE), ("symbols = false", AMBER), ("[dependencies]", PURPLE), ('hal = "…@1.2.0"', TEAL)]
    out = [card(W, H, 18), f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#glow)"/>']
    for col in range(3):
        for r in range(3):
            t, c = lines[(col * 3 + r) % len(lines)]
            x, y = 26 + col * 290, 34 + r * 96
            tw = len(t) * 8.4 + 22
            out.append(f'<g opacity=".3"><rect x="{x}" y="{y}" width="{tw:.0f}" height="28" rx="7" fill="{c}" fill-opacity=".13" stroke="{c}" stroke-opacity=".7"/>'
                       f'<text x="{x+11}" y="{y+19}" font-size="13" class="m" style="fill:{c}">{esc(t)}</text>'
                       f'<animateTransform attributeName="transform" type="translate" values="0 0;{8*(1 if (col+r)%2 else -1)} {-7 if r%2 else 7};0 0" dur="{5+(col+r)%4}s" repeatCount="indefinite" {SPLINE} keyTimes="0;1"/></g>')
    out.append(f'<rect x="230" y="72" width="440" height="156" rx="18" fill="{BG}" fill-opacity=".92" stroke="{BORDER}"/>')
    out.append(f'<text x="450" y="110" text-anchor="middle" font-size="12" class="m" letter-spacing="3.5" style="fill:{GREEN}">KINGCOBRA · PROJECT FILE</text>')
    out.append(f'<text x="450" y="158" text-anchor="middle" font-size="42" font-weight="800" class="m">kcs.toml</text>')
    out.append(f'<text x="450" y="188" text-anchor="middle" font-size="13.5" class="mut" style="fill:{MUTED}">one file: what to build, how, and what it needs</text>')
    out.append(f'<rect x="290" y="206" width="320" height="3" rx="1.5" fill="{BORDER}"/><rect x="290" y="206" width="96" height="3" rx="1.5" fill="url(#bar)">'
               f'<animate attributeName="x" values="290;514;290" dur="3.8s" repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1"/></rect>')
    defs = (f'<radialGradient id="glow" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="{GREEN}" stop-opacity=".15"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="bar"><stop offset="0" stop-color="{GREEN}" stop-opacity="0"/><stop offset=".5" stop-color="{GREEN2}"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></linearGradient>')
    write("hero.svg", svg(W, H, "kcs.toml", "Animated banner: floating TOML section headers and keys behind the title kcs.toml.", "\n".join(out), defs))


# ─────────────────────────────────────────────────────────────── anatomy: the sections
def anatomy():
    W, H = 900, 380
    secs = [("[package]", "who it is", "name version entry kind", "sources target license …", PURPLE),
            ("[build]", "how it is built", "include define libs", "warnings werror opt flags", BLUE),
            ("[profile.debug]", "kcs build", "opt  symbols", "define  flags", GREEN2),
            ("[profile.release]", "kcs build --release", "opt  symbols", "define  flags", AMBER),
            ("[test]", "kcs test", "dir", "filter (not read)", ORANGE),
            ("[dependencies]", "what it needs", "git · registry · path", "[dev-dependencies] too", TEAL),
            ("[patch]", "local override", "name = \"../dir\"", "never published", RED),
            ("[registry]", "where to look", "url = \"…\"", "or KCS_REGISTRY", BLUE2)]
    out = [card(W, H), label(W, "ANATOMY", "Eight sections, all optional")]
    cw, ch = 200, 132
    for i, (h, s, k1, k2, c) in enumerate(secs):
        x = 30 + (i % 4) * (cw + 20)
        y = 82 + (i // 4) * (ch + 18)
        out.append(f'<g><rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="14" fill="{PANEL}" stroke="{c}" stroke-opacity=".75"/>'
                   f'<rect x="{x}" y="{y}" width="{cw}" height="5" rx="2.5" fill="{c}"><animate attributeName="opacity" values=".35;1;.35" dur="{3+i%3}s" begin="{i*.35}s" repeatCount="indefinite"/></rect>'
                   f'<text x="{x+14}" y="{y+32}" font-size="14" class="m" font-weight="700" style="fill:{c}">{esc(h)}</text>'
                   f'<text x="{x+14}" y="{y+53}" font-size="12" class="mut" style="fill:{MUTED}">{esc(s)}</text>'
                   f'<path d="M{x+14} {y+68} h{cw-28}" stroke="{BORDER}"/>'
                   f'<text x="{x+14}" y="{y+90}" font-size="11.5" class="m" style="fill:{FG}">{esc(k1)}</text>'
                   f'<text x="{x+14}" y="{y+110}" font-size="11.5" class="m" style="fill:{MUTED}">{esc(k2)}</text></g>')
    write("anatomy.svg", svg(W, H, "The sections of kcs.toml", "Eight cards: package, build, profile.debug, profile.release, test, dependencies, patch and registry, each with its keys.", "\n".join(out)))


# ─────────────────────────────────────────────────────────────── pipeline: from key to compiler flag
def flags():
    W, H = 900, 366
    rows = [("package.kind", "shared", "-shared", PURPLE), ("package.target", "windows", "--target=windows", PURPLE), ("profile / build.opt", "1", "-O1", ORANGE),
            ("profile.symbols", "true", "-g", GREEN2), ("build.include", "lib", "-I <root>/lib", BLUE), ("build.define", "DEBUG=1", "-DDEBUG=1", BLUE),
            ("build.warnings", "all", "-Wall", AMBER), ("build.werror", "true", "-Werror", RED)]
    out = [card(W, H), label(W, "WHAT kcs build DOES", "Every key becomes an ordinary compiler option"),
           f'<text x="330" y="92" font-size="11" class="m" letter-spacing="2" text-anchor="middle" style="fill:{DIM}">KEY</text>'
           f'<text x="500" y="92" font-size="11" class="m" letter-spacing="2" text-anchor="middle" style="fill:{DIM}">VALUE</text>'
           f'<text x="700" y="92" font-size="11" class="m" letter-spacing="2" text-anchor="middle" style="fill:{DIM}">OPTION</text>']
    for i, (k, v, f, c) in enumerate(rows):
        y = 104 + i * 26
        out.append(f'<g opacity="0"><text x="330" y="{y+15}" text-anchor="middle" font-size="12.5" class="m" style="fill:{c}">{esc(k)}</text>'
                   f'<text x="500" y="{y+15}" text-anchor="middle" font-size="12.5" class="m">{esc(v)}</text>'
                   f'<path d="M545 {y+11} h40" stroke="{DIM}" stroke-width="2" stroke-linecap="round"/><path d="M580 {y+6} l5 5 l-5 5" fill="none" stroke="{DIM}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
                   f'<text x="700" y="{y+15}" text-anchor="middle" font-size="12.5" class="m" style="fill:{GREEN2}">{esc(f)}</text>'
                   f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;{.04+i*.07:.2f};{.12+i*.07:.2f};.92;1" dur="9s" repeatCount="indefinite"/></g>')
    out.append(f'<rect x="30" y="102" width="150" height="214" rx="12" fill="{PANEL}" stroke="{BORDER}"/>'
               f'<text x="105" y="196" text-anchor="middle" font-size="16" font-weight="700" class="m">kcs.toml</text><text x="105" y="218" text-anchor="middle" font-size="11" class="mut" style="fill:{MUTED}">found in . or a parent</text>')
    out.append(f'<circle r="5" fill="{GREEN2}"><animateMotion dur="9s" repeatCount="indefinite" path="M180 205 L235 205"/><animate attributeName="opacity" values="0;1;0" dur="9s" repeatCount="indefinite"/></circle>')
    out.append(f'<text x="30" y="350" font-size="11.5" class="mut" style="fill:{MUTED}">order on the command line: profile opt · -g · --target · kind · -I · -D · -l · -W · -Werror · build.flags · profile flags — then your own CLI options</text>')
    write("flags.svg", svg(W, H, "From kcs.toml keys to compiler options", "Rows appear one by one: each key and value of kcs.toml turns into one compiler option.", "\n".join(out)))


# ─────────────────────────────────────────────────────────────── profiles
def profiles():
    W, H = 900, 250
    out = [card(W, H), label(W, "PROFILES", "debug is the default, --release switches the profile")]
    cols = [("debug", "kcs build", "-O0  -g", GREEN2, "build/debug/<name>"), ("release", "kcs build --release", "-O1  no symbols", AMBER, "build/release/<name>")]
    for i, (n, cmd, fl, c, p) in enumerate(cols):
        x = 30 + i * 430
        out.append(f'<rect x="{x}" y="84" width="410" height="140" rx="14" fill="{PANEL}" stroke="{c}" stroke-opacity=".8"/>'
                   f'<text x="{x+20}" y="116" font-size="20" font-weight="800" style="fill:{c}">{n}</text>'
                   f'<text x="{x+20}" y="140" font-size="12.5" class="m" style="fill:{MUTED}">{cmd}</text>'
                   f'<rect x="{x+20}" y="154" width="{len(fl)*9+20}" height="26" rx="13" fill="{c}" fill-opacity=".14" stroke="{c}" stroke-opacity=".7"/>'
                   f'<text x="{x+30}" y="171.5" font-size="13" class="m" style="fill:{c}">{fl}</text>'
                   f'<text x="{x+20}" y="205" font-size="12" class="m" style="fill:{FG}">{esc(p)}</text>'
                   f'<circle cx="{x+380}" cy="116" r="6" fill="{c}"><animate attributeName="r" values="4;8;4" dur="{2+i}s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;.3;1" dur="{2+i}s" repeatCount="indefinite"/></circle>')
    write("profiles.svg", svg(W, H, "Debug and release profiles", "Two cards: debug builds with -O0 and symbols into build/debug; release builds with -O1 and no symbols into build/release.", "\n".join(out)))


# ─────────────────────────────────────────────────────────────── dependency sources
def sources():
    W, H = 900, 300
    src = [("git", "\"github.com/you/kc-hal@1.2.0\"", PURPLE), ("registry", "\"1.0.0\"  or  \"i2c@1.0.0\"", BLUE), ("path", "{ path = \"../dev\" }", GREEN2)]
    out = [card(W, H), label(W, "DEPENDENCIES", "Three kinds of source, one lock file")]
    for i, (k, ex, c) in enumerate(src):
        y = 84 + i * 62
        out.append(f'<rect x="30" y="{y}" width="360" height="50" rx="12" fill="{PANEL}" stroke="{c}" stroke-opacity=".8"/>'
                   f'<text x="48" y="{y+22}" font-size="14" font-weight="700" style="fill:{c}">{k}</text>'
                   f'<text x="48" y="{y+40}" font-size="11.5" class="m" style="fill:{FG}">{esc(ex)}</text>'
                   f'<path d="M390 {y+25} H470" stroke="{BORDER}" stroke-width="2"/>')
        out.append(f'<circle r="4.5" fill="{c}"><animateMotion dur="3s" begin="{i*.9}s" repeatCount="indefinite" path="M390 {y+25} H470"/></circle>')
    out.append(f'<path d="M470 109 V233" stroke="{BORDER}" stroke-width="2"/><path d="M470 171 H500" stroke="{BORDER}" stroke-width="2"/>')
    out.append(f'<rect x="500" y="110" width="170" height="122" rx="14" fill="{PANEL}" stroke="{TEAL}" stroke-width="2"/>'
               f'<text x="585" y="150" text-anchor="middle" font-size="16" font-weight="700" class="m">kcs.lock</text>'
               f'<text x="585" y="172" text-anchor="middle" font-size="11.5" class="mut" style="fill:{MUTED}">commit + SHA-256</text>'
               f'<text x="585" y="192" text-anchor="middle" font-size="11.5" class="mut" style="fill:{MUTED}">of every package</text>'
               f'<rect x="545" y="206" width="80" height="6" rx="3" fill="{BORDER}"/><rect x="545" y="206" width="26" height="6" rx="3" fill="{TEAL}"><animate attributeName="x" values="545;599;545" dur="3s" repeatCount="indefinite"/></rect>')
    out.append(f'<path d="M670 171 H700" stroke="{BORDER}" stroke-width="2"/><rect x="700" y="130" width="170" height="82" rx="14" fill="{PANEL}" stroke="{BORDER}"/>'
               f'<text x="785" y="166" text-anchor="middle" font-size="14" font-weight="700">import "…"</text><text x="785" y="188" text-anchor="middle" font-size="11.5" class="mut" style="fill:{MUTED}">search path of the build</text>')
    out.append(f'<text x="30" y="282" font-size="11.5" class="mut" style="fill:{MUTED}">sources, first match: [patch] · vendor/ · ~/.kcs/src · the network   —   a different content than the lock records is refused</text>')
    write("sources.svg", svg(W, H, "Dependency sources", "Git, registry and path dependencies flow into kcs.lock, which pins them, and then onto the import search path.", "\n".join(out)))


# ─────────────────────────────────────────────────────────────── publish checklist
def publish():
    W, H = 900, 300
    steps = [("name", "a-z 0-9 _ -", BLUE), ("version", "no leading '.'", BLUE), ("license", "required", PURPLE), ("no path deps", "git / registry only", ORANGE),
             ("no [patch]", "remove them", RED), ("clean git tree", "all committed", AMBER), ("tag v<version>", "kcs makes it", GREEN2), ("kcs.toml at root", "whole repo", TEAL)]
    out = [card(W, H), label(W, "kcs publish", "Eight checks before a package leaves your machine")]
    for i, (a, b, c) in enumerate(steps):
        x = 30 + (i % 4) * 215
        y = 84 + (i // 4) * 92
        out.append(f'<rect x="{x}" y="{y}" width="195" height="74" rx="12" fill="{PANEL}" stroke="{BORDER}"/>'
                   f'<circle cx="{x+26}" cy="{y+37}" r="13" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="2"/>'
                   f'<path d="M{x+19} {y+37} l5 5 l9 -10" fill="none" stroke="{c}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="26" stroke-dashoffset="26">'
                   f'<animate attributeName="stroke-dashoffset" values="26;0;0;26" keyTimes="0;.08;.9;1" dur="8s" begin="{i*.5}s" repeatCount="indefinite"/></path>'
                   f'<text x="{x+50}" y="{y+34}" font-size="13" font-weight="700" class="m">{esc(a)}</text>'
                   f'<text x="{x+50}" y="{y+53}" font-size="11.5" class="mut" style="fill:{MUTED}">{esc(b)}</text>')
    out.append(f'<text x="30" y="282" font-size="11.5" class="mut" style="fill:{MUTED}">a registry also needs <tspan class="m" style="fill:{FG}">repository</tspan> in [package]; a published version is immutable — bump it to change anything</text>')
    write("publish.svg", svg(W, H, "Publish checklist", "Eight checks with animated check marks: valid name and version, license, no path dependencies, no patch entries, clean git tree, version tag, kcs.toml at the repository root.", "\n".join(out)))


# ─────────────────────────────────────────────────────────────── icons
def icon(kind, c):
    if kind == "file":
        return (f'<path d="M26 16 H56 L72 32 V78 H26 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3" stroke-linejoin="round"/><path d="M56 16 V32 H72" fill="none" stroke="{c}" stroke-width="3" stroke-linejoin="round"/>'
                + "".join(f'<path d="M34 {44+i*10} H{[60,52,58][i]}" stroke="{c}" stroke-width="3" stroke-linecap="round"><animate attributeName="opacity" values=".3;1;.3" dur="2.4s" begin="{i*.4}s" repeatCount="indefinite"/></path>' for i in range(3)))
    if kind == "package":
        return (f'<path d="M48 16 L78 30 V62 L48 78 L18 62 V30 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3" stroke-linejoin="round"/>'
                f'<path d="M18 30 L48 46 L78 30 M48 46 V78" fill="none" stroke="{c}" stroke-width="3" stroke-linejoin="round"/><circle cx="48" cy="46" r="4" fill="{FG}"><animate attributeName="r" values="3;6;3" dur="2s" repeatCount="indefinite"/></circle>')
    if kind == "build":
        return (f'<circle cx="48" cy="48" r="16" fill="none" stroke="{c}" stroke-width="5" stroke-dasharray="8 6"><animateTransform attributeName="transform" type="rotate" from="0 48 48" to="360 48 48" dur="8s" repeatCount="indefinite"/></circle>'
                f'<circle cx="48" cy="48" r="26" fill="none" stroke="{c}" stroke-opacity=".5" stroke-width="3"/><circle cx="48" cy="48" r="5" fill="{c}"/>')
    if kind == "profile":
        return (f'<path d="M20 30 H76" stroke="{c}" stroke-width="3" stroke-linecap="round"/><path d="M20 48 H76" stroke="{c}" stroke-width="3" stroke-linecap="round"/><path d="M20 66 H76" stroke="{c}" stroke-width="3" stroke-linecap="round"/>'
                f'<circle cx="34" cy="30" r="7" fill="{BG}" stroke="{c}" stroke-width="3"><animate attributeName="cx" values="34;60;34" dur="3s" repeatCount="indefinite"/></circle>'
                f'<circle cx="60" cy="48" r="7" fill="{BG}" stroke="{c}" stroke-width="3"><animate attributeName="cx" values="60;30;60" dur="3.6s" repeatCount="indefinite"/></circle>'
                f'<circle cx="40" cy="66" r="7" fill="{BG}" stroke="{c}" stroke-width="3"><animate attributeName="cx" values="40;62;40" dur="2.7s" repeatCount="indefinite"/></circle>')
    if kind == "test":
        return (f'<path d="M38 18 H58 M42 18 V40 L24 70 Q22 78 30 78 H66 Q74 78 72 70 L54 40 V18" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>'
                f'<circle cx="44" cy="66" r="4" fill="{c}"><animate attributeName="cy" values="68;54;68" dur="2s" repeatCount="indefinite"/></circle><circle cx="54" cy="68" r="3" fill="{c}"><animate attributeName="cy" values="70;58;70" dur="2.6s" repeatCount="indefinite"/></circle>')
    if kind == "link":
        return (f'<rect x="12" y="36" width="42" height="24" rx="12" fill="none" stroke="{c}" stroke-width="4"/><rect x="42" y="36" width="42" height="24" rx="12" fill="none" stroke="{c}" stroke-width="4"/>'
                f'<circle cx="48" cy="48" r="4" fill="{c}"><animate attributeName="opacity" values="1;.2;1" dur="1.8s" repeatCount="indefinite"/></circle>')
    if kind == "lock":
        return (f'<rect x="24" y="42" width="48" height="34" rx="8" fill="{c}" fill-opacity=".18" stroke="{c}" stroke-width="3"/><path d="M34 42 V32 a14 14 0 0 1 28 0 V42" fill="none" stroke="{c}" stroke-width="3.5" stroke-linecap="round"/>'
                f'<circle cx="48" cy="58" r="5" fill="{c}"><animate attributeName="r" values="4;6;4" dur="2s" repeatCount="indefinite"/></circle>')
    if kind == "patch":
        return (f'<rect x="18" y="26" width="42" height="42" rx="8" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3"/><rect x="38" y="38" width="42" height="42" rx="8" fill="{BG}" stroke="{c}" stroke-width="3" stroke-dasharray="5 4">'
                f'<animate attributeName="stroke-dashoffset" from="18" to="0" dur="1.6s" repeatCount="indefinite"/></rect>')
    if kind == "publish":
        return (f'<path d="M48 70 V26 M32 42 L48 26 L64 42" fill="none" stroke="{c}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"><animateTransform attributeName="transform" type="translate" values="0 4;0 -4;0 4" dur="2s" repeatCount="indefinite"/></path>'
                f'<path d="M22 78 H74" stroke="{c}" stroke-width="4" stroke-linecap="round"/>')
    if kind == "env":
        return (f'<text x="48" y="62" text-anchor="middle" font-size="44" font-weight="800" class="m" style="fill:{c}">$</text><rect x="16" y="20" width="64" height="56" rx="10" fill="none" stroke="{c}" stroke-opacity=".6" stroke-width="3" stroke-dasharray="4 6"><animate attributeName="stroke-dashoffset" from="20" to="0" dur="2s" repeatCount="indefinite"/></rect>')
    if kind == "warn":
        return (f'<path d="M48 16 L80 72 H16 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/><path d="M48 36 V54" stroke="{c}" stroke-width="5" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path><circle cx="48" cy="63" r="3.2" fill="{c}"/>')
    raise KeyError(kind)


ICONS = [("file", GREEN2), ("package", PURPLE), ("build", BLUE), ("profile", AMBER), ("test", ORANGE), ("link", TEAL), ("lock", GREEN2), ("patch", RED), ("publish", BLUE2), ("env", PURPLE), ("warn", RED)]


def icons():
    for k, c in ICONS:
        body = (f'<rect x=".5" y=".5" width="95" height="95" rx="22" fill="{PANEL}" stroke="{BORDER}"/><rect x=".5" y=".5" width="95" height="95" rx="22" fill="{c}" opacity=".06"/>' + icon(k, c))
        write(f"icon-{k}.svg", svg(96, 96, f"{k} icon", f"Animated icon for the {k} section.", body))


if __name__ == "__main__":
    hero(); anatomy(); flags(); profiles(); sources(); publish(); icons()
