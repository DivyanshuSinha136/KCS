#!/usr/bin/env python3
"""Generates the animated SVGs used by GRAMMAR.md (banner, pipeline, tokens, precedence ladder, package flow,
section icons and railroad diagrams).   Run:  python3 docs/assets/generate_grammar.py

Pure SMIL animation, no JavaScript, so GitHub renders every file inside <img>.  Output: docs/assets/grammar/.
"""
import os
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "grammar")
os.makedirs(OUT, exist_ok=True)

BG, PANEL, BORDER = "#0d1117", "#161b22", "#30363d"
FG, MUTED, DIM = "#e6edf3", "#8b949e", "#6e7681"
GREEN, GREEN2, TEAL = "#3fb950", "#7ee787", "#2dd4bf"
AMBER, BLUE, BLUE2, RED, PURPLE, ORANGE = "#f0b429", "#58a6ff", "#a5d6ff", "#ff7b72", "#d2a8ff", "#f0883e"
MONO = 'ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace'
SANS = '-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif'
CSS = f"text{{font-family:{SANS};fill:{FG}}}.m{{font-family:{MONO}}}.mut{{fill:{MUTED}}}"


def svg(w, h, title, desc, body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">\n'
            f'<title id="t">{esc(title)}</title>\n<desc id="d">{esc(desc)}</desc>\n<defs>{defs}</defs>\n<style>{CSS}</style>\n{body}\n</svg>\n')


def write(name, content):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print("wrote", name)


def card(w, h, r=16):
    return f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="{r}" fill="{BG}" stroke="{BORDER}"/>'


SPLINE = 'calcMode="spline" keySplines=".4 0 .2 1"'


# ═══════════════════════════════════════════════════════════════ railroad diagrams
CW, RH = 7.9, 28  # character width (13px mono), row height


class El:
    w = u = d = 0


class T(El):  # terminal: literal text
    def __init__(self, s, c=GREEN2):
        self.s, self.c = s, c
        self.w, self.u, self.d = len(s) * CW + 22, 14, 14

    def draw(self, x, y, P):
        return (f'<rect x="{x:.1f}" y="{y-14}" width="{self.w:.1f}" height="28" rx="14" fill="{self.c}" fill-opacity=".12" stroke="{self.c}" stroke-opacity=".8"/>'
                f'<text x="{x+self.w/2:.1f}" y="{y+4.5}" text-anchor="middle" font-size="13" class="m" style="fill:{self.c}">{esc(self.s)}</text>')


class N(T):  # non-terminal: a named rule
    def __init__(self, s):
        self.s, self.c = s, BLUE
        self.w, self.u, self.d = len(s) * CW + 22, 14, 14

    def draw(self, x, y, P):
        return (f'<rect x="{x:.1f}" y="{y-14}" width="{self.w:.1f}" height="28" rx="5" fill="{PANEL}" stroke="{BLUE}" stroke-opacity=".9"/>'
                f'<text x="{x+self.w/2:.1f}" y="{y+4.5}" text-anchor="middle" font-size="13" style="fill:{BLUE2}">{esc(self.s)}</text>')


class Skip(El):
    w, u, d = 16, 0, 0

    def draw(self, x, y, P):
        P.append(f"M{x:.1f} {y} h{self.w}")
        return ""


class Seq(El):
    GAP = 20

    def __init__(self, *items):
        self.items = list(items)
        self.w = sum(i.w for i in items) + self.GAP * (len(items) - 1)
        self.u = max(i.u for i in items)
        self.d = max(i.d for i in items)

    def draw(self, x, y, P):
        out, cx = [], x
        for k, it in enumerate(self.items):
            out.append(it.draw(cx, y, P))
            cx += it.w
            if k < len(self.items) - 1:
                P.append(f"M{cx:.1f} {y} h{self.GAP}")
                cx += self.GAP
        return "".join(out)


class Choice(El):
    def __init__(self, *items):
        self.items = list(items)
        self.w = max(i.w for i in items) + 40
        self.u = items[0].u
        self.ys = [0]
        tot = items[0].d
        for it in items[1:]:
            self.ys.append(tot + 10 + it.u)
            tot += 10 + it.u + it.d
        self.d = tot

    def draw(self, x, y, P):
        out = []
        x1 = x + self.w
        for it, dy in zip(self.items, self.ys):
            iy = y + dy
            ix = x + 20 + (self.w - 40 - it.w) / 2
            if dy == 0:
                P.append(f"M{x:.1f} {y} H{ix:.1f}")
                P.append(f"M{ix+it.w:.1f} {y} H{x1:.1f}")
            else:
                P.append(f"M{x:.1f} {y} C{x+14:.1f} {y} {x+6:.1f} {iy} {x+20:.1f} {iy} H{ix:.1f}")
                P.append(f"M{ix+it.w:.1f} {iy} H{x1-20:.1f} C{x1-6:.1f} {iy} {x1-14:.1f} {y} {x1:.1f} {y}")
            out.append(it.draw(ix, iy, P))
        return "".join(out)


def Opt(item):
    return Choice(Skip(), item)


class Rep(El):  # one or more items, with an optional separator on the way back
    def __init__(self, item, sep=None):
        self.item, self.sep = item, sep
        self.w = item.w + 44
        back = sep.d + 14 if sep else 0
        self.u = item.u
        self.d = item.d + 22 + (sep.u + sep.d if sep else 0) + back * 0

    def draw(self, x, y, P):
        out = []
        ix = x + 22
        P.append(f"M{x:.1f} {y} H{ix:.1f}")
        out.append(self.item.draw(ix, y, P))
        xr = ix + self.item.w
        P.append(f"M{xr:.1f} {y} H{x+self.w:.1f}")
        ly = y + self.item.d + 14 + (self.sep.u if self.sep else 0)
        if self.sep:
            sx = x + 22 + (self.item.w - self.sep.w) / 2
            P.append(f"M{xr+10:.1f} {y} q10 0 10 10 V{ly-10:.1f} q0 10 -10 10 H{sx+self.sep.w:.1f}")
            P.append(f"M{sx:.1f} {ly} H{x+12:.1f} q-10 0 -10 -10 V{y+10} q0 -10 10 -10 h10")
            out.append(self.sep.draw(sx, ly, P))
        else:
            P.append(f"M{xr+10:.1f} {y} q10 0 10 10 V{ly-10:.1f} q0 10 -10 10 H{x+12:.1f} q-10 0 -10 -10 V{y+10} q0 -10 10 -10 h10")
        return "".join(out)


def railroad(name, title, rules, note=""):
    """rules: list of (rule name, element). One diagram per rule, stacked."""
    blocks, y = [], 74
    maxw = 0
    for rn, el in rules:
        P = []
        top = y + 10
        cy = top + el.u + 4
        body = el.draw(52, cy, P)
        P_all = f"M20 {cy} H52 " + " ".join(P) + f" M{52+el.w:.1f} {cy} H{52+el.w+32:.1f}"
        path = " ".join(P)
        flow = (f'<path d="{path} M20 {cy} H52 M{52+el.w:.1f} {cy} h32" fill="none" stroke="{GREEN}" stroke-width="2.2" stroke-linecap="round" stroke-dasharray="3 9" opacity=".9">'
                f'<animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.4s" repeatCount="indefinite"/></path>')
        base = f'<path d="{path} M20 {cy} H52 M{52+el.w:.1f} {cy} h32" fill="none" stroke="{BORDER}" stroke-width="2" stroke-linecap="round"/>'
        blocks.append(f'<text x="20" y="{top+2}" font-size="12" class="m" style="fill:{AMBER}" letter-spacing=".5">{esc(rn)}</text>'
                      f'<circle cx="20" cy="{cy}" r="4" fill="{GREEN}"/><circle cx="{52+el.w+32:.1f}" cy="{cy}" r="4" fill="{PURPLE}"/>' + base + flow + body)
        maxw = max(maxw, 52 + el.w + 32 + 24)
        y = cy + el.d + 36
    W = max(900, int(maxw))
    H = y + 6
    out = [card(W, H),
           f'<text x="20" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">GRAMMAR · RAILROAD</text>',
           f'<text x="20" y="58" font-size="18" font-weight="700">{esc(title)}</text>'] + blocks
    if note:
        out.append(f'<text x="{W-20}" y="34" text-anchor="end" font-size="11.5" class="mut" style="fill:{MUTED}">{esc(note)}</text>')
    write(name, svg(W, H, title, "Railroad syntax diagram: follow the line from the green dot to the purple dot; round pills are literal text, boxes are other rules.", "\n".join(out)))


def railroads():
    punct = lambda s: T(s, AMBER)
    ty = Seq(Opt(Rep(punct("*"))),
             Choice(N("name"), Seq(T("fn"), punct("("), Opt(Rep(N("type"), punct(","))), punct(")"), Opt(Seq(punct("->"), N("type")))), Seq(N("name"), punct("<"), Rep(N("type"), punct(",")), punct(">"))),
             Opt(Rep(Seq(punct("["), N("constant"), punct("]")))))
    railroad("rail-program.svg", "A program is a list of declarations",
             [("program", Rep(N("declaration"))),
              ("declaration", Choice(Seq(Opt(T("static")), N("function")), Seq(T("extern"), N("function"), Opt(Seq(T("from"), N("string"))), punct(";")),
                                     N("struct"), N("enum"), N("constant"), N("global"), N("alias"), N("impl"), N("import")))],
             "no top-level statements · declarations may come in any order")
    railroad("rail-function.svg", "Functions, parameters and lambdas",
             [("function", Seq(T("fn"), N("name"), Opt(Seq(punct("<"), Rep(N("name"), punct(",")), punct(">"))), punct("("), Opt(Rep(N("parameter"), punct(","))), punct(")"), Opt(Seq(punct("->"), N("type"))), Choice(N("block"), punct(";")))),
              ("parameter", Choice(Seq(N("name"), punct(":"), N("type"), Opt(Seq(punct("="), N("expression")))), Seq(punct("..."), N("name"), punct(":"), N("type")), T("self"))),
              ("lambda", Seq(T("fn"), punct("("), Opt(Rep(N("parameter"), punct(","))), punct(")"), Opt(Seq(punct("->"), N("type"))), N("block")))],
             "the ';' form is only for extern fn · self is a pointer in a method")
    railroad("rail-types.svg", "Type expressions",
             [("type", ty),
              ("alias", Choice(Seq(T("type"), N("name"), punct("="), N("type"), punct(";")), Seq(T("typedef"), N("type"), N("name"), punct(";"))))],
             "stars come first, array sizes last · *u8[4] is a pointer to an array")
    railroad("rail-struct.svg", "struct, union, packed struct, enum, impl",
             [("struct", Seq(Opt(T("packed")), Choice(T("struct"), T("union")), N("name"), Opt(Seq(punct("<"), Rep(N("name"), punct(",")), punct(">"))), punct("{"),
                             Opt(Rep(Seq(N("name"), punct(":"), N("type")), Choice(punct(","), punct(";")))), punct("}"))),
              ("enum", Seq(T("enum"), N("name"), punct("{"), Opt(Rep(Seq(N("name"), Opt(Seq(punct("="), N("constant")))), punct(","))), punct("}"))),
              ("impl", Seq(T("impl"), N("type"), punct("{"), Rep(N("function")), punct("}")))],
             "members are separated by , or ; · a trailing separator is allowed")
    railroad("rail-statements.svg", "Statements",
             [("statement", Choice(N("block"), Seq(Choice(T("let"), T("var")), Rep(Seq(N("name"), Opt(Seq(punct(":"), N("type"))), Opt(Seq(punct("="), N("expression")))), punct(",")), punct(";")),
                                   N("if"), N("while"), N("do-while"), N("for"), N("switch"), N("match"),
                                   Seq(T("return"), Opt(N("expression")), punct(";")), Seq(Choice(T("break"), T("continue")), Opt(N("label")), punct(";")),
                                   Seq(T("goto"), N("label"), punct(";")), Seq(N("label"), punct(":"), Opt(N("statement"))),
                                   Seq(T("defer"), N("statement")), Seq(T("try"), N("block"), T("catch"), Opt(Seq(punct("("), N("name"), punct(")"))), N("block")),
                                   Seq(T("throw"), N("expression"), punct(";")), Seq(T("unsafe"), N("block")), Seq(N("expression"), punct(";")))),
              ("block", Seq(punct("{"), Opt(Rep(N("statement"))), punct("}")))],
             "let and var are the same to the compiler · a declaration needs a type or an initializer")
    railroad("rail-control.svg", "Control flow",
             [("if", Seq(T("if"), punct("("), N("expression"), punct(")"), N("body"), Opt(Seq(T("else"), N("body"))))),
              ("while", Seq(T("while"), punct("("), N("expression"), punct(")"), N("body"))),
              ("do-while", Seq(T("do"), N("body"), T("while"), punct("("), N("expression"), punct(")"), Opt(punct(";")))),
              ("for", Seq(T("for"), punct("("), Choice(Seq(N("name"), T("in"), N("expression"), Opt(Seq(punct(".."), N("expression")))), Seq(N("name"), punct(","), N("name"), T("in"), N("expression")),
                                                      Seq(Choice(Seq(Choice(T("let"), T("var")), N("declarations"), punct(";")), Seq(Opt(Rep(N("expression"), punct(","))), punct(";"))), Opt(N("expression")), punct(";"), Opt(Rep(N("expression"), punct(","))))), punct(")"), N("body"))),
              ("switch", Seq(T("switch"), punct("("), N("expression"), punct(")"), punct("{"), Rep(Seq(Choice(Seq(T("case"), N("expression")), T("default")), punct(":"), Opt(Rep(N("statement"))))), punct("}")))],
             "parentheses are required · body is a block or one statement · cases fall through")
    railroad("rail-expressions.svg", "Expressions: from assignment down to primary",
             [("expression", Seq(N("ternary"), Opt(Seq(Choice(punct("="), punct("+="), punct("-="), punct("<<="), punct(">>>="), N("other op=")), N("expression"))))),
              ("ternary", Seq(N("coalesce"), Opt(Seq(punct("?"), N("ternary"), punct(":"), N("ternary"))))),
              ("coalesce", Seq(N("binary"), Opt(Rep(Seq(punct("??"), N("binary")))))),
              ("binary", Seq(N("cast"), Opt(Rep(Seq(Choice(punct("||"), punct("&&"), punct("=="), punct("<"), punct("|"), punct("&"), punct("<<"), punct("+"), punct("*")), N("cast")))))),
              ("cast", Seq(N("unary"), Opt(Rep(Seq(T("as"), N("type")))))),
              ("unary", Seq(Opt(Rep(Choice(punct("-"), punct("!"), punct("~"), punct("&"), punct("*"), punct("++"), punct("--")))), N("postfix"))),
              ("postfix", Seq(N("primary"), Opt(Rep(Choice(Seq(punct("("), Opt(Rep(N("expression"), punct(","))), punct(")")), Seq(punct("["), N("expression"), punct("]")),
                                                           Seq(punct("["), Opt(N("expression")), punct(".."), Opt(N("expression")), punct("]")),
                                                           Seq(Choice(punct("."), punct("->")), N("name")), punct("++"), punct("--"))))))],
             "binary levels are listed in the precedence ladder · the operators shown are examples")
    railroad("rail-primary.svg", "Primary expressions",
             [("primary", Choice(N("integer"), N("float"), N("string"), N("f-string"), T("true"), T("false"), T("null"), N("name"),
                                 Seq(punct("("), N("expression"), punct(")")),
                                 Seq(punct("["), Choice(Opt(Rep(N("expression"), punct(","))), Seq(N("expression"), punct(";"), N("constant"))), punct("]")),
                                 Seq(N("type-name"), punct("{"), Opt(Rep(Seq(N("name"), punct(":"), N("expression")), punct(","))), punct("}")),
                                 Seq(Choice(T("sizeof"), T("alignof")), punct("("), N("type"), punct(")")), Seq(T("offsetof"), punct("("), N("type"), punct(","), N("name"), punct(")")),
                                 N("lambda"), N("match"))),
              ("match", Seq(T("match"), punct("("), N("expression"), punct(")"), punct("{"),
                            Rep(Seq(Choice(T("_"), Rep(N("pattern"), punct("|"))), punct("=>"), Choice(N("block"), N("expression"))), Choice(punct(","), punct(";"))), punct("}")))],
             "a struct literal is Name { field: value } · a match used as a value needs a _ arm")
    railroad("rail-import.svg", "import, const, let/var at file level",
             [("import", Seq(T("import"), N("string"), Opt(Seq(T("as"), N("name"))), punct(";"))),
              ("constant", Seq(T("const"), N("name"), Opt(Seq(punct(":"), N("type"))), punct("="), N("constant-expr"), punct(";"))),
              ("global", Seq(Opt(T("static")), Choice(T("let"), T("var")), Rep(Seq(N("name"), Opt(Seq(punct(":"), N("type"))), Opt(Seq(punct("="), N("constant-expr")))), punct(",")), punct(";")))],
             "const takes integer constant expressions · globals take constant initializers")


# ═══════════════════════════════════════════════════════════════ other graphics
def hero():
    W, H = 900, 300
    toks = [("fn", PURPLE), ("main", BLUE2), ("(", AMBER), (")", AMBER), ("->", AMBER), ("int", TEAL), ("{", AMBER), ("let", PURPLE), ("x", BLUE2), (":", AMBER), ("int", TEAL),
            ("=", AMBER), ("42", ORANGE), (";", AMBER), ("return", PURPLE), ("x", BLUE2), (";", AMBER), ("}", AMBER)]
    out = [card(W, H, 18), f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="url(#glow)"/>']
    # three lanes of tokens drifting right, staggered
    for lane in range(3):
        y = 50 + lane * 100
        x = 24
        for i, (t, c) in enumerate(toks):
            tw = len(t) * 9 + 18
            if x + tw > W - 24:
                break
            op = ".22" if lane != 1 else ".34"
            out.append(f'<g opacity="{op}"><rect x="{x}" y="{y}" width="{tw}" height="26" rx="13" fill="{c}" fill-opacity=".14" stroke="{c}" stroke-opacity=".7"/>'
                       f'<text x="{x+tw/2}" y="{y+17.5}" text-anchor="middle" font-size="13" class="m" style="fill:{c}">{esc(t)}</text>'
                       f'<animateTransform attributeName="transform" type="translate" values="0 0;{(lane%2*2-1)*14} {(-6 if i%2 else 6)};0 0" dur="{6+(i+lane)%4}s" repeatCount="indefinite" {SPLINE} keyTimes="0;1" /></g>')
            x += tw + 10
    out.append(f'<rect x="230" y="72" width="440" height="156" rx="18" fill="{BG}" fill-opacity=".9" stroke="{BORDER}"/>')
    out.append(f'<text x="450" y="110" text-anchor="middle" font-size="12" class="m" letter-spacing="3.5" style="fill:{GREEN}">KINGCOBRA · SYNTAX</text>')
    out.append(f'<text x="450" y="158" text-anchor="middle" font-size="42" font-weight="800">The Grammar</text>')
    out.append(f'<text x="450" y="188" text-anchor="middle" font-size="13.5" class="mut" style="fill:{MUTED}">every token, declaration, statement and expression</text>')
    out.append(f'<rect x="290" y="206" width="320" height="3" rx="1.5" fill="{BORDER}"/><rect x="290" y="206" width="96" height="3" rx="1.5" fill="url(#bar)">'
               f'<animate attributeName="x" values="290;514;290" dur="3.8s" repeatCount="indefinite" calcMode="spline" keyTimes="0;.5;1" keySplines=".4 0 .6 1;.4 0 .6 1"/></rect>')
    defs = (f'<radialGradient id="glow" cx="50%" cy="50%" r="70%"><stop offset="0" stop-color="{PURPLE}" stop-opacity=".16"/><stop offset="1" stop-color="{PURPLE}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="bar"><stop offset="0" stop-color="{GREEN}" stop-opacity="0"/><stop offset=".5" stop-color="{GREEN2}"/><stop offset="1" stop-color="{TEAL}" stop-opacity="0"/></linearGradient>')
    write("hero.svg", svg(W, H, "The KingCobra grammar", "Animated banner: tokens of a small KingCobra program drifting behind the title: The Grammar.", "\n".join(out), defs))


def pipeline():
    W, H = 900, 230
    stages = [("source", "main.kc", MUTED), ("lexer", "tokens + #macros", PURPLE), ("parser", "syntax tree", BLUE), ("checker", "types + names", AMBER), ("codegen", "x86-64 · PE · ELF", GREEN2), ("output", "executable", TEAL)]
    out = [card(W, H),
           f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">WHERE THE GRAMMAR LIVES</text>',
           f'<text x="30" y="58" font-size="19" font-weight="700">One pass reads your text, the parser applies this grammar</text>']
    n = len(stages)
    gap = (W - 60) / n
    for i, (t, s, c) in enumerate(stages):
        x = 30 + i * gap
        hi = t in ("lexer", "parser")
        out.append(f'<rect x="{x:.1f}" y="92" width="{gap-22:.1f}" height="84" rx="14" fill="{PANEL}" stroke="{c if hi else BORDER}" stroke-width="{2 if hi else 1}"/>')
        out.append(f'<text x="{x+(gap-22)/2:.1f}" y="127" text-anchor="middle" font-size="16" font-weight="700" style="fill:{c if hi else FG}">{t}</text>')
        out.append(f'<text x="{x+(gap-22)/2:.1f}" y="150" text-anchor="middle" font-size="11" class="m" style="fill:{MUTED}">{esc(s)}</text>')
        if i < n - 1:
            ax = x + gap - 22
            out.append(f'<path d="M{ax+3:.1f} 134 h12" stroke="{DIM}" stroke-width="2" stroke-linecap="round"/><path d="M{ax+12:.1f} 129 l5 5 l-5 5" fill="none" stroke="{DIM}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    pts = " ".join(f"{30 + i*gap + (gap-22)/2:.1f},134" for i in range(n))
    path = "M" + pts.replace(" ", " L")
    out.append(f'<circle r="6" fill="{GREEN2}"><animateMotion dur="6s" repeatCount="indefinite" path="{path}"/><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.05;.95;1" dur="6s" repeatCount="indefinite"/></circle>')
    out.append(f'<text x="30" y="206" font-size="12" class="mut" style="fill:{MUTED}">the preprocessor runs inside the lexer, so macros are expanded before the parser sees a token · the file names are <tspan class="m" style="fill:{FG}">src/lex.kc</tspan> and <tspan class="m" style="fill:{FG}">src/parse.kc</tspan></text>')
    write("pipeline.svg", svg(W, H, "From source to executable", "A dot travels through the stages source, lexer, parser, checker, code generator and output; the grammar is applied by the lexer and the parser.", "\n".join(out)))


def tokens():
    W, H = 900, 300
    line = [("let", "keyword", PURPLE), ("n", "identifier", BLUE2), (":", "punctuation", AMBER), ("int", "type name", TEAL), ("=", "operator", AMBER), ("0x2A", "integer", ORANGE), (";", "punctuation", AMBER)]
    out = [card(W, H),
           f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">LEXING</text>',
           f'<text x="30" y="58" font-size="19" font-weight="700">Text becomes a stream of tokens, one class each</text>',
           f'<text x="30" y="118" font-size="30" class="m" style="fill:{DIM}">let n: int = 0x2A;</text>']
    x = 30
    cw = 18  # 30px mono char width ≈ 18
    spans, pos = [], 0
    src = "let n: int = 0x2A;"
    for t, kind, c in line:
        pos = src.index(t, pos)
        spans.append((pos, t, kind, c))
        pos += len(t)
    T = 14.0
    for i, (p, t, kind, c) in enumerate(spans):
        bx = 30 + p * cw - 3
        bw = len(t) * cw + 6
        s = i / len(spans)
        kt = f"0;{s:.3f};{s+.04:.3f};{min(s+.12,.97):.3f};.98;1"
        out.append(f'<rect x="{bx}" y="86" width="{bw}" height="44" rx="8" fill="{c}" fill-opacity="0" stroke="{c}" stroke-opacity="0">'
                   f'<animate attributeName="fill-opacity" values="0;0;.2;.2;0;0" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="stroke-opacity" values="0;0;1;1;0;0" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/></rect>')
    # token chips below
    for i, (p, t, kind, c) in enumerate(spans):
        cx = 30 + i * 124
        s = i / len(spans)
        kt = f"0;{s:.3f};{s+.04:.3f};.97;1"
        out.append(f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="{kt}" dur="{T}s" repeatCount="indefinite"/>'
                   f'<rect x="{cx}" y="170" width="112" height="86" rx="12" fill="{PANEL}" stroke="{c}" stroke-opacity=".8"/>'
                   f'<text x="{cx+56}" y="200" text-anchor="middle" font-size="18" font-weight="700" class="m" style="fill:{c}">{esc(t)}</text>'
                   f'<text x="{cx+56}" y="228" text-anchor="middle" font-size="11.5" class="mut" style="fill:{MUTED}">{kind}</text>'
                   f'<text x="{cx+56}" y="246" text-anchor="middle" font-size="10" class="m" style="fill:{DIM}">token {i+1}</text></g>')
    write("tokens.svg", svg(W, H, "Tokenizing a declaration", "The line let n: int = 0x2A; is split one token at a time into keyword, identifier, punctuation, type name, operator, integer and punctuation.", "\n".join(out)))


def precedence():
    levels = [("13", "postfix", "f(x)  a[i]  a.b  a->b  x++  x--", MUTED, "tightest"), ("12", "unary", "-x  !x  ~x  &x  *p  ++x  --x", PURPLE, ""), ("11", "cast", "x as T", TEAL, ""),
              ("10", "* / %", "a * b", AMBER, ""), ("9", "+ -", "a + b", AMBER, ""), ("8", "<<  >>  >>>", "a << b", ORANGE, ""),
              ("7", "&", "a & b", BLUE, ""), ("6", "^", "a ^ b", BLUE, ""), ("5", "|", "a | b", BLUE, ""),
              ("4", "<  >  <=  >=", "a < b", RED, "comparisons bind LOOSER than & ^ |"), ("3", "==  !=", "a == b", RED, ""),
              ("2", "&&", "a && b", GREEN2, ""), ("1", "||", "a || b", GREEN2, ""), ("0", "??", "a ?? b", PURPLE, ""), ("-1", "?:", "c ? a : b", PURPLE, ""), ("-2", "= += -= …", "a = b", MUTED, "loosest · right to left")]
    # ranks are the compiler's own numbers for the binary operators (src/parse.kc prec_of); the rest are listed for completeness
    rh = 30
    W, H = 900, 96 + len(levels) * rh + 112
    out = [card(W, H),
           f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">PRECEDENCE</text>',
           f'<text x="30" y="58" font-size="19" font-weight="700">Sixteen levels, tightest at the top</text>']
    for i, (rank, op, ex, c, note) in enumerate(levels):
        y = 80 + i * rh
        b = 0.07 * i
        out.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{b:.2f}s" dur=".4s" fill="freeze"/>'
                   f'<rect x="30" y="{y}" width="840" height="{rh-5}" rx="7" fill="{c}" fill-opacity=".09" stroke="{c}" stroke-opacity=".5"/>'
                   f'<rect x="30" y="{y}" width="{max(8, 840 - i*38)*0.0 + 6}" height="{rh-5}" rx="3" fill="{c}"/>'
                   f'<text x="50" y="{y+18}" font-size="12" class="m" style="fill:{DIM}">{rank}</text>'
                   f'<text x="96" y="{y+18}" font-size="14" font-weight="700" class="m" style="fill:{c}">{esc(op)}</text>'
                   f'<text x="300" y="{y+18}" font-size="13" class="m" style="fill:{FG}">{esc(ex)}</text>'
                   f'<text x="860" y="{y+18}" text-anchor="end" font-size="11.5" class="mut" style="fill:{MUTED}">{esc(note)}</text></g>')
    y0 = 80 + len(levels) * rh + 10
    out.append(f'<text x="30" y="{y0+16}" font-size="13" style="fill:{MUTED}">Read it like this:</text>')
    ex = [("a & b == c", "(a & b) == c", "bitwise operators win over =="), ("1 + 2 << 3", "(1 + 2) << 3", "+ wins over <<"), ("-x as float", "(-x) as float", "unary wins over as"), ("a ?? b || c", "a ?? (b || c)", "?? is the loosest binary operator")]
    for k, (a, b, why) in enumerate(ex):
        xx = 30 + (k % 2) * 430
        yy = y0 + 38 + (k // 2) * 34
        out.append(f'<text x="{xx}" y="{yy}" font-size="13.5" class="m" style="fill:{FG}">{esc(a)}</text><text x="{xx+150}" y="{yy}" font-size="13.5" class="m" style="fill:{DIM}">→</text>'
                   f'<text x="{xx+176}" y="{yy}" font-size="13.5" class="m" style="fill:{GREEN2}">{esc(b)}</text>'
                   f'<text x="{xx+176}" y="{yy+14}" font-size="10.5" class="mut" style="fill:{MUTED}">{esc(why)}</text>')
    write("precedence.svg", svg(W, H, "Operator precedence", "A ladder of the operator precedence levels from postfix operators (tightest) to assignment (loosest), with four worked examples.", "\n".join(out)))


def package_flow():
    W, H = 900, 250
    steps = [("kcs new", "mathx", GREEN2), ("write", "mathx.kc", BLUE2), ("kcs test", "tests/*.kc", AMBER), ("kcs install", "~/.kcs/packages", PURPLE), ("import", '"mathx.kc"', TEAL)]
    out = [card(W, H),
           f'<text x="30" y="34" font-size="12" class="m" letter-spacing="2.5" style="fill:{GREEN}">LIBRARIES AND PACKAGES</text>',
           f'<text x="30" y="58" font-size="19" font-weight="700">From an empty folder to <tspan class="m" style="fill:{TEAL}">import "mathx.kc"</tspan> anywhere</text>']
    n = len(steps)
    gap = (W - 60) / n
    for i, (a, b, c) in enumerate(steps):
        x = 30 + i * gap
        w = gap - 24
        st = i * 1.2
        out.append(f'<g><rect x="{x:.1f}" y="96" width="{w:.1f}" height="100" rx="14" fill="{PANEL}" stroke="{BORDER}"/>'
                   f'<rect x="{x:.1f}" y="96" width="{w:.1f}" height="100" rx="14" fill="{c}" opacity="0"><animate attributeName="opacity" values="0;.18;0;0" keyTimes="0;.08;.2;1" dur="6s" begin="{st}s" repeatCount="indefinite"/></rect>'
                   f'<circle cx="{x+26:.1f}" cy="124" r="14" fill="{c}" fill-opacity=".18" stroke="{c}"/><text x="{x+26:.1f}" y="129" text-anchor="middle" font-size="14" font-weight="800" style="fill:{c}">{i+1}</text>'
                   f'<text x="{x+w/2:.1f}" y="164" text-anchor="middle" font-size="15" font-weight="700" class="m" style="fill:{c}">{esc(a)}</text>'
                   f'<text x="{x+w/2:.1f}" y="184" text-anchor="middle" font-size="11.5" class="m" style="fill:{MUTED}">{esc(b)}</text></g>')
        if i < n - 1:
            ax = x + w
            out.append(f'<path d="M{ax+4:.1f} 146 h16" stroke="{DIM}" stroke-width="2" stroke-linecap="round"/><path d="M{ax+14:.1f} 141 l6 5 l-6 5" fill="none" stroke="{DIM}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    out.append(f'<text x="30" y="226" font-size="12" class="mut" style="fill:{MUTED}">The package name and its main file share a name, so <tspan class="m" style="fill:{FG}">import "mathx.kc"</tspan> finds it without <tspan class="m" style="fill:{FG}">-I</tspan>.</text>')
    write("package-flow.svg", svg(W, H, "Package workflow", "Five steps highlighted in turn: kcs new, write the library, kcs test, kcs install and import it from any program.", "\n".join(out)))


# ═══════════════════════════════════════════════════════════════ section icons
def icon(kind, c):
    if kind == "lex":
        return "".join(f'<rect x="{12+i*19}" y="{34+(i%2)*10}" width="15" height="20" rx="5" fill="{c}" fill-opacity=".3" stroke="{c}" stroke-width="2.5"><animate attributeName="y" values="{34+(i%2)*10};{28+(i%2)*10};{34+(i%2)*10}" dur="{1.8+i*.3}s" repeatCount="indefinite"/></rect>' for i in range(4))
    if kind == "types":
        return (f'<rect x="18" y="20" width="26" height="26" rx="6" fill="none" stroke="{c}" stroke-width="3"/><rect x="38" y="38" width="26" height="26" rx="6" fill="{c}" fill-opacity=".25" stroke="{c}" stroke-width="3">'
                f'<animate attributeName="x" values="38;44;38" dur="2.4s" repeatCount="indefinite"/></rect>')
    if kind == "decl":
        return (f'<text x="48" y="62" text-anchor="middle" font-size="44" font-weight="800" class="m" style="fill:{c}">{{ }}</text>'
                f'<path d="M20 70 H76" stroke="{c}" stroke-width="3" stroke-linecap="round" stroke-dasharray="4 8"><animate attributeName="stroke-dashoffset" from="24" to="0" dur="1.6s" repeatCount="indefinite"/></path>')
    if kind == "stmt":
        return "".join(f'<rect x="20" y="{22+i*17}" width="{[56,40,48][i]}" height="9" rx="4.5" fill="{c}" fill-opacity="{[.9,.5,.7][i]}"><animate attributeName="width" values="{[56,40,48][i]};{[30,56,24][i]};{[56,40,48][i]}" dur="{3+i}s" repeatCount="indefinite"/></rect>' for i in range(3))
    if kind == "expr":
        return (f'<text x="48" y="60" text-anchor="middle" font-size="40" font-weight="800" class="m" style="fill:{c}">a+b</text>'
                f'<circle cx="48" cy="72" r="3" fill="{c}"><animate attributeName="cx" values="22;74;22" dur="2.6s" repeatCount="indefinite"/></circle>')
    if kind == "macro":
        return (f'<text x="48" y="64" text-anchor="middle" font-size="52" font-weight="800" class="m" style="fill:{c}">#</text>'
                f'<circle cx="48" cy="48" r="30" fill="none" stroke="{c}" stroke-opacity=".5" stroke-width="2" stroke-dasharray="3 6"><animateTransform attributeName="transform" type="rotate" from="0 48 48" to="360 48 48" dur="12s" repeatCount="indefinite"/></circle>')
    if kind == "pkg":
        return (f'<path d="M48 16 L78 30 V62 L48 78 L18 62 V30 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3" stroke-linejoin="round"/>'
                f'<path d="M18 30 L48 46 L78 30 M48 46 V78" fill="none" stroke="{c}" stroke-width="3" stroke-linejoin="round"/>'
                f'<circle cx="48" cy="46" r="4" fill="{FG}"><animate attributeName="r" values="3;6;3" dur="2s" repeatCount="indefinite"/></circle>')
    if kind == "warn":
        return (f'<path d="M48 16 L80 72 H16 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3.5" stroke-linejoin="round"/>'
                f'<path d="M48 36 V54" stroke="{c}" stroke-width="5" stroke-linecap="round"><animate attributeName="opacity" values="1;.3;1" dur="1.6s" repeatCount="indefinite"/></path><circle cx="48" cy="63" r="3.2" fill="{c}"/>')
    if kind == "book":
        return (f'<path d="M20 22 H46 V74 H20 Z M50 22 H76 V74 H50 Z" fill="{c}" fill-opacity=".15" stroke="{c}" stroke-width="3" stroke-linejoin="round"/>'
                f'<path d="M26 34 H40 M26 44 H40 M56 34 H70 M56 44 H70" stroke="{c}" stroke-width="2.5" stroke-linecap="round"><animate attributeName="opacity" values=".4;1;.4" dur="3s" repeatCount="indefinite"/></path>')
    raise KeyError(kind)


ICONS = [("lex", PURPLE), ("types", TEAL), ("decl", BLUE), ("stmt", GREEN2), ("expr", AMBER), ("macro", ORANGE), ("pkg", TEAL), ("warn", RED), ("book", BLUE2)]


def icons():
    for k, c in ICONS:
        body = (f'<rect x=".5" y=".5" width="95" height="95" rx="22" fill="{PANEL}" stroke="{BORDER}"/><rect x=".5" y=".5" width="95" height="95" rx="22" fill="{c}" opacity=".06"/>' + icon(k, c))
        write(f"icon-{k}.svg", svg(96, 96, f"{k} icon", f"Animated icon for the {k} section.", body))


if __name__ == "__main__":
    hero(); pipeline(); tokens(); precedence(); package_flow(); icons(); railroads()
