#!/usr/bin/env python3
"""Differential fuzzer for kcs: random KC programs compiled at -O0, -O2 (default) and -O1.

    python3 tests/fuzz_o1.py [--count N] [--seed S] [--kcs path] [--keep dir] [--only-gen]
                             [--features f1,f2,...] [--inexact] [--jobs J] [--timeout T]

Every program is deterministic (seeded), terminating and free of undefined behaviour (no division by a
possibly-zero or -1 value, shift counts 0..63, array indices masked, float->int only on bounded finite values).
It prints intermediate values and a checksum through syscall(1,...) and returns the checksum as exit status.
All three levels must agree on stdout and exit status; any compile failure, crash or timeout is reported too.
Program i of a run uses seed S+i, so `--count 1 --seed <seed>` reproduces a reported failure.
Mismatching programs are saved (default dir: $TMPDIR/kc_fuzz_o1; `--keep dir` saves every program).

Features: expr ident ctrl mem call float   (default: all).
Floats: by default only exactly-representable dyadic values are used, so results do not depend on
fused multiply-add (--fma is accepted as an explicit name for this default).  --inexact adds
shapes with 0.1/3.0-like constants, division and fsqrt (results are still printed truncated).
"""
import argparse, os, random, subprocess, sys, tempfile, concurrent.futures as cf

FEATURES = ["expr", "ident", "ctrl", "mem", "call", "float"]
TRIPS = [0, 1, 2, 3, 5, 7, 8, 17]
CMPS = ["<", "<=", ">", ">=", "==", "!="]
ICONST = ["0", "1", "2", "3", "5", "7", "10", "255", "256", "1000", "65535", "0x7fffffff", "0x80000000",
          "0xFFFFFFFF", "(-1)", "(-2)", "(-5)", "(-1000)", "123456789", "0x7FFFFFFFFFFFFFFF",
          "(0 - 0x7FFFFFFFFFFFFFFF - 1)", "12345678901"]
UCONST = ["0", "1", "2", "3", "7", "255", "65536", "0xFFFFFFFF", "0x100000000", "123456789", "0xFFFF"]
IDIV = [2, 3, 4, 5, 7, 8, 10, 16, 100, 1000, 1024, 641, 65537, 1 << 40, -2, -3, -4, -7, -8, -10, -1000, -1024]
UDIV = [1, 2, 3, 4, 5, 6, 7, 9, 10, 12, 16, 25, 100, 1000, 4096, 641, 65537, 0xFFFFFFFF, 1 << 40]
SHK = [0, 1, 2, 3, 4, 7, 8, 13, 16, 31, 32, 33, 47, 56, 62, 63]


def lit(k):
    return "(%d)" % k if k < 0 else str(k)


class G:
    def __init__(self, rng, feats, inexact):
        self.r = rng
        self.feats = feats
        self.inexact = inexact
        self.n = 0
        self.helpers = set()
        self.ints, self.us, self.ds = [], [], []

    def uid(self, p):
        self.n += 1
        return "%s%d" % (p, self.n)

    def ch(self, xs):
        return self.r.choice(xs)

    # ---------------------------------------------------------------- integer expressions
    def idx(self, d, lim=31):
        return "((%s) & %d)" % (self.ie(d), lim)

    def cmp(self, d):
        if self.r.random() < 0.5:
            return "(%s %s %s)" % (self.ie(d), self.ch(CMPS), self.ie(d))
        return "(%s %s %s)" % (self.ue(d), self.ch(CMPS), self.ue(d))

    def cond(self, d):
        t = self.r.random()
        if t < 0.6:
            return self.cmp(d)
        if t < 0.8:
            return "(%s %s %s)" % (self.cmp(d), self.ch(["&&", "||"]), self.cmp(d))
        if t < 0.9:
            return "(!%s)" % self.cmp(d)
        return "(%s != 0)" % self.ie(d)

    def ileaf(self):
        t = self.r.random()
        if t < 0.55 and self.ints:
            return self.ch(self.ints)
        if t < 0.7:
            return self.ch(["gi0", "gi1"])
        if t < 0.85:
            return self.ch(ICONST)
        return "(%s as int)" % self.ch(self.us or ["gu0"])

    def uleaf(self):
        t = self.r.random()
        if t < 0.55 and self.us:
            return self.ch(self.us)
        if t < 0.7:
            return "gu0"
        if t < 0.85:
            return self.ch(UCONST)
        return "(%s as u64)" % self.ch(self.ints or ["gi0"])

    def ie(self, d):
        if d <= 0 or self.r.random() < 0.1:
            return self.ileaf()
        r = self.r
        t = r.randrange(24)
        e = lambda: self.ie(d - 1)
        if t < 5:
            return "(%s %s %s)" % (e(), self.ch(["+", "-", "*", "&", "|", "^"]), e())
        if t == 5:
            return "(%s << %d)" % (e(), self.ch(SHK))
        if t == 6:
            return "(%s << (%s & 63))" % (e(), e())
        if t == 7:
            return "(%s %s %d)" % (e(), self.ch([">>", ">>>"]), self.ch(SHK))
        if t == 8:
            return "(%s %s (%s & 63))" % (e(), self.ch([">>", ">>>"]), e())
        if t == 9:
            return "(%s%s)" % (self.ch(["-", "~"]), e())
        if t == 10:
            return "((!%s) as int)" % e()
        if t == 11:
            return "(%s as int)" % self.cond(d - 1)
        if t == 12:
            return "(%s ? %s : %s)" % (self.cond(d - 1), e(), e())
        if t == 13:
            return "((%s as %s) as int)" % (e(), self.ch(["i8", "u8", "i16", "u16", "i32", "u32", "bool"]))
        if t == 14:
            return "(%s as int)" % self.ue(d - 1)
        if t == 15:
            return "(%s %s %s)" % (e(), self.ch(["/", "%"]), lit(self.ch(IDIV)))
        if t == 16:
            return "(%s %s ((%s & 255) | 1))" % (e(), self.ch(["/", "%"]), e())
        if t == 17:
            return self.ident("int", d - 1)
        if t == 18:
            return "gai[%s]" % self.idx(d - 1)
        if t == 19:
            return "(gbu[%s] as int)" % self.idx(d - 1)
        if t == 20:
            return "(gwi[%s] as int)" % self.idx(d - 1)
        if t == 21:
            return "(gsh[%s] as int)" % self.idx(d - 1)
        if t == 22:
            return "(gs.a + (gs.c as int))"
        return self.ileaf()

    def ue(self, d):
        if d <= 0 or self.r.random() < 0.1:
            return self.uleaf()
        r = self.r
        t = r.randrange(20)
        e = lambda: self.ue(d - 1)
        if t < 5:
            return "(%s %s %s)" % (e(), self.ch(["+", "-", "*", "&", "|", "^"]), e())
        if t == 5:
            return "(%s << %d)" % (e(), self.ch(SHK))
        if t == 6:
            return "(%s << (%s & 63))" % (e(), e())
        if t == 7:
            return "(%s >>> %d)" % (e(), self.ch(SHK))
        if t == 8:
            return "(%s >>> (%s & 63))" % (e(), e())
        if t == 9:
            return "(%s%s)" % (self.ch(["-", "~"]), e())
        if t == 10:
            return "(%s as u64)" % self.cond(d - 1)
        if t == 11:
            return "(%s ? %s : %s)" % (self.cond(d - 1), e(), e())
        if t == 12:
            return "((%s as %s) as u64)" % (e(), self.ch(["i8", "u8", "i16", "u16", "i32", "u32", "bool"]))
        if t == 13:
            return "(%s as u64)" % self.ie(d - 1)
        if t == 14:
            return "(%s %s %d)" % (e(), self.ch(["/", "%"]), self.ch(UDIV))
        if t == 15:
            return "(%s %s (%s | 1))" % (e(), self.ch(["/", "%"]), e())
        if t == 16:
            return self.ident("u64", d - 1)
        if t == 17:
            return "gau[%s]" % self.idx(d - 1)
        if t == 18:
            return "(gbu[%s] as u64)" % self.idx(d - 1)
        return self.uleaf()

    # ---------------------------------------------------------------- algebraic identity shapes
    def ident(self, ty, d):
        """one random identity / reassociation / strength-reduction shape, value of type ty"""
        r = self.r
        sub = self.ie if ty == "int" else self.ue
        x = sub(min(d, 1)) if r.random() < 0.7 else sub(0)
        y = sub(0)
        k = r.randrange(1, 64)
        p = r.randrange(1, 40)
        a = r.randrange(0, 32)
        b = r.randrange(0, 32)
        neg1 = "(-1)" if ty == "int" else "0xFFFFFFFFFFFFFFFF"
        div = lit(self.ch(IDIV)) if ty == "int" else str(self.ch(UDIV))
        T = [
            "{x}-{x}", "{x}^{x}", "{x}&{x}", "{x}|{x}", "{x}|0", "{x}*1", "{x}*0", "{x}+0", "{x}-0", "{x}^0",
            "{x}&0", "{x}&" + neg1, "{x}|" + neg1, "({x}+{y})-{y}", "({x}-{y})+{y}", "({x}^{y})^{y}",
            "~~{x}", "-(-{x})", "~(-{x})", "-(~{x})", "({x}<<3)>>>3", "({x}<<{k})>>>{k}", "({x}>>>{k})<<{k}",
            "{x}*" + str(1 << p % 31), "{x}*" + str((1 << p % 31) - 1), "{x}*" + str((1 << p % 31) + 1),
            "{x}*" + str(r.choice([3, 5, 6, 7, 9, 10, 12, 15, 100, 641])),
            "{x}/" + str(1 << p % 31), "{x}%" + str(1 << p % 31), "{x}/{div}", "{x}%{div}",
            "({x}+3)+({y}+5)", "({x}*3)*5", "({x}|0xF0)|0x0F", "({x}&0xF0)&0x3C", "({x}^5)^9", "({x}-7)-({y}-2)",
            "({x}<<{a})<<{b2}", "({x}>>>{a})>>>{b2}", "{x}+{x}", "{x}-{x}-{x}", "-{x}+{y}", "{y}-(-{x})",
            "({x}&{y})|({x}&~{y})", "({x}|{y})&{x}", "({x}&{y})|{x}", "({x}|{y})-({x}&{y})", "({x}^{y})+(({x}&{y})<<1)",
            "(({x}<<{k})|({x}>>>(64-{k})))", "(({x}>>>{k})|({x}<<(64-{k})))",
            "(({x}<<({y}&63))|({x}>>>((64-({y}&63))&63)))",
            "({x}=={x}) as int", "({x}<{x}) as int", "({x}<={x}) as int", "({x}!={x}) as int",
            "({x}+{y}<{x}) as int", "({x}-{y}==0) as int", "({x}&1)==1 ? {x} : -{x}",
            "({x}<{y}?{x}:{y})+({x}<{y}?{y}:{x})", "({x}>{y}?{x}:{y})-({x}<{y}?{x}:{y})",
        ]
        if ty == "int":
            T += ["{x}*(-1)", "{x}/(-2)", "{x}/(-8)", "{x}>>{k}", "({x}>>{a})>>{b2}", "({x}<0?-{x}:{x})",
                  "({x}>>63)^{x}", "(({x}>>63)^{x})-({x}>>63)", "{x}/1", "{x}%1", "({x}>>>63)", "{x}*{x}>=0 ? 1 : 0",
                  "({x}*2)/2", "({x}*8)>>3", "({x}<<{a})>>{a}"]
        else:
            T += ["{x}/1", "{x}%1", "{x}>>>{k}", "{x}%2", "({x}*2)/2", "({x}*8)>>>3", "{x}>=0 ? 1 : 0",
                  "({x}<<{a})>>>{a}", "{x}/{x2}", "{x}*{x}"]
        t = r.choice(T)
        t = t.replace("{b2}", str(min(b, 63 - a))).replace("{x2}", "(%s | 1)" % sub(0))
        s = t.replace("{x}", x).replace("{y}", y).replace("{k}", str(k)).replace("{a}", str(a)).replace("{div}", div)
        if ty == "int":
            return "(%s as int)" % ("(" + s + ")")
        return "((%s) as u64)" % s

    # ---------------------------------------------------------------- doubles
    def dleaf(self):
        t = self.r.random()
        if t < 0.35 and self.ds:
            return self.ch(self.ds)
        if t < 0.55:
            return self.ch(["0.5", "1.25", "(-2.0)", "3.0", "0.125", "2.0", "(-0.75)", "8.0", "gd0"])
        if t < 0.7:
            return "gad[%s]" % self.idx(0)
        if t < 0.85:
            return "((%s & 255) as double)" % self.ie(1)
        return "(((%s & 255) as int) as double)" % self.ue(0)

    def de(self, d):
        if d <= 0 or self.r.random() < 0.15:
            return self.dleaf()
        r = self.r
        t = r.randrange(11)
        e = lambda: self.de(d - 1)
        if t < 3:
            return "(%s %s %s)" % (e(), self.ch(["+", "-"]), e())
        if t < 5:
            # keep magnitudes small: multiply a value by a small constant or by a bounded value
            return "(%s * %s)" % (e(), self.ch(["0.5", "2.0", "(-1.0)", "4.0", "0.25", "3.0", "1.5"]))
        if t == 5:
            return "(%s * %s + %s)" % (self.ch(self.ds or ["gd0"]), self.ch(["2.0", "0.5", "4.0"]), e())
        if t == 6:
            return "(%s / %s)" % (e(), self.ch(["2.0", "4.0", "0.5", "8.0"]))
        if t == 7:
            return "(%s ? %s : %s)" % (self.dcmp(d - 1), e(), e())
        if t == 8:
            return "(-%s)" % e()
        if t == 9:
            return "fabs(%s)" % e()
        if self.inexact:
            return self.ch(["(%s * 0.1)", "(%s / 3.0)", "(%s * 1.1 + 0.3)", "fsqrt(fabs(%s))", "(%s / 7.0)"]) % e()
        return "(%s - %s)" % (e(), e())

    def dcmp(self, d):
        return "(%s %s %s)" % (self.de(d), self.ch(CMPS), self.de(d))

    def dprint(self, v):
        """integer value that can be printed for double expression v (exact scaling)"""
        return "((%s * 1024.0) as int)" % v


# ====================================================================== blocks
def with_env(g, ints=(), us=(), ds=()):
    class Ctx:
        def __enter__(s):
            s.save = (len(g.ints), len(g.us), len(g.ds))
            g.ints += list(ints); g.us += list(us); g.ds += list(ds)
        def __exit__(s, *a):
            del g.ints[s.save[0]:], g.us[s.save[1]:], g.ds[s.save[2]:]
    return Ctx()


def b_expr(g, L):
    n = g.r.randrange(3, 6)
    for i in range(n):
        if g.r.random() < 0.6:
            v = g.uid("l")
            L.append("    var %s: int = %s;" % (v, g.ie(3)))
            g.ints.append(v)
        else:
            v = g.uid("m")
            L.append("    var %s: u64 = %s;" % (v, g.ue(3)))
            g.us.append(v)
        if g.r.random() < 0.3:
            L.append("    %s = %s;" % (g.ch(g.ints), g.ie(2)))
    L.append("    gi1 = %s;" % g.ie(2))
    L.append("    gu0 = %s;" % g.ue(2))
    L.append("    return %s ^ (%s as int);" % (g.ie(3), g.ue(2)))


def b_ident(g, L):
    L.append("    var r: int = 0;")
    for i in range(g.r.randrange(5, 9)):
        ty = g.ch(["int", "u64"])
        L.append("    r = r * 31 + %s;" % (g.ident(ty, 2) if ty == "int" else "(%s as int)" % g.ident(ty, 2)))
    L.append("    return r;")


def loop_bound(g):
    return str(g.ch(TRIPS)) if g.r.random() < 0.7 else "((%s & 15) + 1)" % g.ch(g.ints)


def b_ctrl(g, L):
    L.append("    var r: int = 0;")
    g.ints.append("r")
    for _ in range(g.r.randrange(3, 6)):
        t = g.r.randrange(13)
        if t == 0:
            L.append("    if %s { r = %s; } else { r = %s; }" % (g.cond(2), g.ie(2), g.ie(2)))
        elif t == 1:
            v = g.uid("t")
            L.append("    var %s: int = %s ? %s : %s;" % (v, g.cond(1), g.ie(2), g.ie(1)))
            L.append("    r += %s;" % v)
        elif t == 2:
            x, y = g.ie(1), g.ie(1)
            L.append("    r ^= %s;" % g.ch(["(%s < %s ? %s : %s)", "(%s > %s ? %s : %s)"]) % (x, y, x, y))
            L.append("    r += (%s < 0 ? 0 - %s : %s);" % (x, x, x))
            u, w = g.ue(1), g.ue(1)
            L.append("    r += (%s < %s ? %s : %s) as int;" % (u, w, u, w))
        elif t == 3:
            L.append("    if (%s < 0) { r = 0 - r; }" % g.ie(1))
            L.append("    if %s { return r + %s; }" % (g.cond(1), g.ie(1)))
        elif t in (4, 5):
            i = g.uid("i")
            lb = loop_bound(g)
            with with_env(g, [i]):
                L.append("    for (%s in 0..%s) {" % (i, lb))
                L.append("        r = r * 3 + %s;" % g.ie(2))
                if g.r.random() < 0.7:
                    L.append("        if %s { continue; }" % g.cond(1))
                if g.r.random() < 0.6:
                    L.append("        if %s { break; }" % g.cond(1))
                if g.r.random() < 0.4:
                    j = g.uid("j")
                    with with_env(g, [j]):
                        L.append("        for (var %s = 0; %s < %s; %s++) { r ^= %s; if (%s == 2) { continue; } r += %s; }"
                                 % (j, j, g.ch(["3", "4", "5"]), j, g.ie(1), j, g.ie(1)))
                L.append("    }")
        elif t == 6:
            i = g.uid("i")
            with with_env(g, [i]):
                L.append("    var %s = 0;" % i)
                L.append("    while (%s < %s) { %s++; if %s { continue; } r += %s; }" % (i, g.ch(TRIPS), i, g.cond(1), g.ie(2)))
        elif t == 7:
            i = g.uid("i")
            with with_env(g, [i]):
                L.append("    var %s = 0;" % i)
                L.append("    do { %s += %s; %s++; } while (%s < %s);" % ("r", g.ie(2), i, i, g.ch(TRIPS)))
        elif t == 8:
            k = g.ch(["4", "6", "8"])
            s = g.ie(1)
            body = []
            labels = g.r.sample(range(-1, 9), 4)
            for lab in labels:
                body.append("case %s: r += %s;%s" % (lit(lab), g.ie(1), g.ch([" break;", " break;", ""])))
            L.append("    switch (%s & 7) { %s default: r ^= %s; }" % (s, " ".join(body), g.ie(1)))
        elif t == 9:
            s = g.ie(1)
            L.append("    switch (%s) { case 0: case 1: r += %s; break; case 100: r -= %s; break; case 1000: return r; default: r += 1; }"
                     % ("(%s & 3) * 100 + ((%s) & 1) * 900" % (s, s), g.ie(1), g.ie(1)))
        elif t == 10:
            L.append("    r += match (%s & 3) { 0 => %s, 1 | 2 => %s, _ => %s };" % (g.ie(1), g.ie(1), g.ie(1), g.ie(1)))
        elif t == 11:
            L.append("    var q%d: int = %s;" % (g.n + 1, g.ie(1)))
            q = "q%d" % (g.n + 1); g.n += 1
            g.ints.append(q)
            L.append("    if (%s > 5) { %s = %s; } else if (%s < -5) { %s = %s; } else { %s = %s; }" % (q, q, g.ie(1), q, q, g.ie(1), q, g.ie(1)))
            L.append("    r += %s;" % q)
        else:
            i = g.uid("i")
            with with_env(g, [i]):
                L.append("    for (%s in 0..%s) { for (var %s = 0; %s < %s; %s++) { r += %s; if (r %% 5 == 1) { break; } } }"
                         % (i, g.ch(["2", "3", "5"]), i + "k", i + "k", g.ch(["3", "4", "5"]), i + "k", g.ie(1) + " + " + i + "k"))
    L.append("    return r;")
    g.ints.remove("r")


KERNELS = {
    "vadd": "fn vadd(a: *int, b: *int, c: *int, n: int) { for (i in 0..n) { a[i] = b[i] + c[i]; } }",
    "vfill": "fn vfill(a: *int, v: int, n: int) { for (i in 0..n) { a[i] = v; } }",
    "vcopy": "fn vcopy(a: *int, b: *int, n: int) { for (i in 0..n) { a[i] = b[i]; } }",
    "vsum": "fn vsum(a: *int, n: int) -> int { var s = 0; for (i in 0..n) { s += a[i]; } return s; }",
    "vxor": "fn vxor(a: *int, n: int) -> int { var s = 0; for (i in 0..n) { s ^= a[i] * 3; } return s; }",
    "vcopy8": "fn vcopy8(a: *u8, b: *u8, n: int) { for (i in 0..n) { a[i] = b[i]; } }",
    "vmul32": "fn vmul32(a: *i32, b: *i32, n: int) { for (i in 0..n) { a[i] = b[i] * 3 + 1; } }",
    "dadd": "fn dadd(a: *double, b: *double, c: *double, n: int) { for (i in 0..n) { a[i] = b[i] * 2.0 + c[i]; } }",
    "dcopy": "fn dcopy(a: *double, b: *double, n: int) { for (i in 0..n) { a[i] = b[i]; } }",
    "dsum": "fn dsum(a: *double, n: int) -> double { var s = 0.0; for (i in 0..n) { s += a[i]; } return s; }",
    "dfill": "fn dfill(a: *double, v: double, n: int) { for (i in 0..n) { a[i] = v; } }",
}


def ov(g):
    return g.r.randrange(0, 5)


def b_mem(g, L):
    L.append("    var r: int = 0;")
    g.ints.append("r")
    for _ in range(g.r.randrange(3, 6)):
        t = g.r.randrange(17)
        n = g.ch(TRIPS)
        i = g.uid("i")
        if t == 0:
            v = g.uid("la")
            L.append("    var %s: int[20];" % v)
            with with_env(g, [i]):
                L.append("    for (%s in 0..20) { %s[%s] = %s; }" % (i, v, i, g.ie(1)))
                L.append("    for (%s in 0..%s) { r += %s[%s] ^ %s[19 - %s]; }" % (i, n, v, i, v, i))
        elif t == 1:
            with with_env(g, [i]):
                L.append("    for (%s in 0..%s) { gai[%s] = gi0 * 3 + %s; gi1 += gai[%s] & 7; }" % (i, n, i, g.ie(1), i))
            L.append("    r += gi1;")
        elif t == 2:
            with with_env(g, [i]):
                L.append("    for (%s in 0..%s) { gai[%s + 1] = gai[%s] + 1; }" % (i, n, i, i))
                L.append("    for (%s in 0..%s) { gai[%s] = gai[%s + 1] * 2; }" % (i, n, i, i))
            L.append("    r += gai[%d];" % g.r.randrange(0, 18))
        elif t == 3:
            with with_env(g, [i]):
                L.append("    for (%s in 0..%s) { gbu[%s] = (gbu[%s] + %s) as u8; gwi[%s] = (gwi[%s] * 3 + %s) as i32; gsh[%s] = (gsh[%s] ^ %s) as i16; }"
                         % (i, n, i, i + " * 7", i, i, i, i, i, i, g.ie(0)))
            L.append("    r += (gbu[%d] as int) + (gwi[%d] as int) + (gsh[%d] as int);" % (g.r.randrange(0, 17), g.r.randrange(0, 17), g.r.randrange(0, 17)))
        elif t == 4:
            p = g.uid("p")
            L.append("    var %s: *int = &gai[%d]; %s += %d;" % (p, g.r.randrange(0, 8), p, g.r.randrange(0, 4)))
            with with_env(g, [i]):
                L.append("    for (%s in 0..%s) { r += *(%s + %s) + %s[%s]; }" % (i, n, p, i, p, i))
            L.append("    r += (%s - &gai[0]);" % p)
        elif t == 5:
            g.helpers.add("vadd")
            L.append("    vadd(&gai[%d], &gai[%d], &gai[%d], %d);" % (ov(g), ov(g), ov(g), n))
            L.append("    r += gai[%d] ^ gai[%d];" % (g.r.randrange(0, 20), g.r.randrange(0, 20)))
        elif t == 6:
            g.helpers.update(["vcopy", "vsum", "vfill"])
            L.append("    vcopy(&gai[%d], &gai[%d], %d);" % (ov(g), ov(g), n))
            L.append("    vfill(&gai[%d], %s, %d);" % (ov(g) + 10, g.ie(1), g.ch(TRIPS)))
            L.append("    r += vsum(&gai[%d], %d);" % (ov(g), g.ch(TRIPS)))
        elif t == 7:
            g.helpers.update(["vxor", "vcopy8", "vmul32"])
            L.append("    r ^= vxor(&gai[%d], %d);" % (ov(g), n))
            L.append("    vcopy8(&gbu[%d], &gbu[%d], %d);" % (ov(g), ov(g), n))
            L.append("    vmul32(&gwi[%d], &gwi[%d], %d); r += gwi[%d];" % (ov(g), ov(g), n, g.r.randrange(0, 20)))
        elif t == 8:
            with with_env(g, [i]):
                L.append("    var s%s = 0; var x%s = 0;" % (i, i))
                L.append("    for (%s in 0..%s) { s%s += gai[%s]; x%s ^= gai[%s] + %s; }" % (i, n, i, i, i, i, i))
                L.append("    r += s%s + x%s;" % (i, i))
        elif t == 9:
            L.append("    var ls: S; ls.a = %s; ls.b = (%s) as i32; ls.c = (%s) as u8; ls.d = %s;" % (g.ie(1), g.ie(1), g.ie(1), g.ue(1)))
            L.append("    sbump(&ls, %d); sbump(&gs, %d);" % (n, g.ch(TRIPS)))
            L.append("    r += ls.a + (ls.b as int) + (ls.c as int) + (ls.d as int) + gs.a;")
            g.helpers.add("sbump")
        elif t == 10:
            with with_env(g, [i]):
                L.append("    for (%s in 0..%s) { gsa[%s & 3].a += %s; gsa[%s & 3].c = (gsa[%s & 3].c + 1) as u8; }" % (i, n, i, g.ie(1), i, i))
            L.append("    r += gsa[0].a + gsa[1].a + gsa[2].a + (gsa[3].c as int);")
        elif t == 11 and "float" in g.feats:
            g.helpers.update(["dadd", "dcopy", "dsum", "dfill"])
            L.append("    dadd(&gad[%d], &gad[%d], &gad[%d], %d);" % (ov(g), ov(g), ov(g), n))
            L.append("    dcopy(&gad[%d], &gad[%d], %d);" % (ov(g), ov(g), g.ch(TRIPS)))
            L.append("    r += %s;" % g.dprint("dsum(&gad[%d], %d)" % (ov(g), g.ch(TRIPS))))
        elif t == 12 and "float" in g.feats:
            with with_env(g, [i]):
                L.append("    for (%s in 0..%s) { gad[%s + 1] = gad[%s] * 0.5 + 1.0; }" % (i, n, i, i))
            L.append("    r += %s;" % g.dprint("gad[%d]" % g.r.randrange(0, 18)))
        elif t == 13:
            with with_env(g, [i]):
                L.append("    for (%s in 0..%s) { gau[%s] = gau[%s] * 3 + %s; gi0 = gi0 + 1; }" % (i, n, i, i, g.ue(0)))
            L.append("    r += (gau[%d] as int) + gi0;" % g.r.randrange(0, 17))
        elif t == 14:
            g.helpers.add("vsum")
            L.append("    r += vsum(&gai[0], %s) + vsum(&gai[%d], %d);" % (n, ov(g), g.ch(TRIPS)))
        else:
            with with_env(g, [i]):
                L.append("    for (%s in 0..%s) { gai[%s] = (gai[%s] << 1) | (gai[%s] >>> 62); gai[%s] ^= %s; }" % (i, n, i, i, i, i, g.ie(0)))
            L.append("    r += gai[%d];" % g.r.randrange(0, 17))
    L.append("    return r;")
    g.ints.remove("r")


CALLS = {
    "f8": "fn f8(a: int, b: int, c: int, d: int, e: int, f: int, g: int, h: int) -> int { return a + 2 * b + 3 * c + 4 * d + 5 * e + 6 * f + (g ^ 7 * h); }",
    "f9": "fn f9(a: int, b: u64, c: int, d: u64, e: int, f: int, g: u64, h: int, i: int) -> int { return a * h - (b as int) + c + (d >>> 3) as int + e + f + (g as int) * i; }",
    "fib": "fn fib(n: int) -> int { if (n < 2) { return n; } return fib(n - 1) + fib(n - 2); }",
    "fact": "fn fact(n: int) -> int { if (n <= 1) { return 1; } return n * fact(n - 1); }",
    "gcd": "fn gcd(a: int, b: int) -> int { if (b == 0) { return a; } return gcd(b, a % b); }",
    "ack": "fn ack(m: int, n: int) -> int { if (m == 0) { return n + 1; } if (n == 0) { return ack(m - 1, 1); } return ack(m - 1, ack(m, n - 1)); }",
    "sumto": "fn sumto(n: int) -> int { if (n == 0) { return 0; } return n + sumto(n - 1); }",
    "even": "fn is_even(n: int) -> int { if (n == 0) { return 1; } return is_odd(n - 1); }\nfn is_odd(n: int) -> int { if (n == 0) { return 0; } return is_even(n - 1); }",
    "bump": "fn bump(x: int) -> int { gi0 += x; gi1 = gi1 * 3 + 1; return gi0 ^ x; }",
}


def b_call(g, L):
    L.append("    var r: int = 0;")
    g.ints.append("r")
    for _ in range(g.r.randrange(3, 6)):
        t = g.r.randrange(9)
        if t == 0:
            g.helpers.add("f8")
            L.append("    r += f8(%s);" % ", ".join(g.ie(1) for _ in range(8)))
        elif t == 1:
            g.helpers.add("f9")
            L.append("    r ^= f9(%s, %s, %s, %s, %s, %s, %s, %s, %s);" % (g.ie(1), g.ue(1), g.ie(1), g.ue(1), g.ie(1), g.ie(1), g.ue(1), g.ie(1), g.ie(1)))
        elif t == 2:
            g.helpers.add("fib")
            L.append("    r += %s;" % g.ch(["fib(12)", "fib(%s & 15)" % g.ie(1), "fib(10) * 3"]))
        elif t == 3:
            g.helpers.add("fact")
            L.append("    r += fact(%s) - fact(%d);" % ("(%s & 15)" % g.ie(1), g.r.randrange(0, 21)))
        elif t == 4:
            g.helpers.add("gcd")
            L.append("    r += gcd((%s & 0xFFFF) + 1, (%s & 0xFFFF) + 1);" % (g.ie(1), g.ie(1)))
        elif t == 5:
            g.helpers.add("ack")
            L.append("    r += ack(2, (%s) & 15) + ack(1, 5);" % g.ie(1))
        elif t == 6:
            g.helpers.update(["sumto", "even"])
            L.append("    r += sumto((%s) & 255) + is_even((%s) & 63) * 7;" % (g.ie(1), g.ie(1)))
        elif t == 7:
            g.helpers.add("bump")
            v = g.uid("v")
            L.append("    var %s: int = %s;" % (v, g.ie(2)))
            L.append("    r += bump(%s) + %s; r += bump(%s) * %s;" % (g.ie(1), v, g.ie(0), v))
            g.ints.append(v)
        else:
            g.helpers.update(["f8", "fib"])
            L.append("    r += f8(fib(5), r, gi0, fib(7), %s, %s, f8(1, 2, 3, 4, 5, 6, 7, 8), %s);" % (g.ie(1), g.ie(0), g.ie(1)))
    L.append("    return r;")
    g.ints.remove("r")


def b_float(g, L):
    L.append("    var r: int = 0;")
    g.ints.append("r")
    for _ in range(g.r.randrange(3, 6)):
        t = g.r.randrange(8)
        if t <= 2:
            v = g.uid("x")
            L.append("    var %s: double = %s;" % (v, g.de(3)))
            g.ds.append(v)
            L.append("    r += %s;" % g.dprint(v))
        elif t == 3:
            L.append("    r += %s;" % g.ch(["(%s)", "(%s) ? 1 : 0"]).replace("(%s)", "(%s) as int") % g.dcmp(2))
        elif t == 4:
            i = g.uid("i")
            v = g.uid("acc")
            L.append("    var %s: double = %s;" % (v, g.de(1)))
            with with_env(g, [i]):
                with with_env(g, ds=[v]):
                    L.append("    for (%s in 0..%s) { %s = %s * 0.5 + %s; }" % (i, g.ch(TRIPS), v, v, g.de(1) if False else "(%s as double) * 0.25" % i))
                L.append("    r += %s;" % g.dprint(v))
        elif t == 5:
            # NaN semantics (README): every comparison is false except !=
            nn = g.uid("nan")
            L.append("    var %s: double = 0.0 / 0.0; var z%s: double = %s;" % (nn, nn, g.de(1)))
            L.append("    r += (%s == %s) as int + (%s < z%s) as int * 2 + (%s > z%s) as int * 4 + (%s <= z%s) as int * 8 + (%s >= z%s) as int * 16 + (%s != %s) as int * 32 + (%s != z%s) as int * 64;"
                     % (nn, nn, nn, nn, nn, nn, nn, nn, nn, nn, nn, nn, nn, nn))
            L.append("    r += (%s ? 100 : 200);" % ("(%s < z%s)" % (nn, nn)))
        elif t == 6:
            L.append("    gd0 = %s;" % g.de(2))
            L.append("    r += %s + ((%s & 4095) as double * 0.5) as int;" % (g.dprint("gd0"), g.ie(1)))
        else:
            L.append("    r += ((%s as double) * 2.0 + (%s as double)) as int;" % ("(%s & 65535)" % g.ie(1), "(%s & 65535)" % g.ie(1)))
    L.append("    return r;")
    g.ints.remove("r")


BLOCKS = {"expr": b_expr, "ident": b_ident, "ctrl": b_ctrl, "mem": b_mem, "call": b_call, "float": b_float}

PRELUDE = """struct S { a: int, b: i32, c: u8, d: u64, e: double }
var gi0: int = 12345; var gi1: int = -77; var gu0: u64 = 0x123456789ABCDEF; var gd0: double = 1.5; var ck: int = 17;
var gai: int[32]; var gbu: u8[32]; var gwi: i32[32]; var gsh: i16[32]; var gau: u64[32]; var gad: double[32];
var gs: S; var gsa: S[4];
fn pr(v: int) { var t: u8[24]; var i = 22; var neg = false; var u = v; if (v < 0) { neg = true; u = 0 - v; } if (u == 0) { t[i] = '0'; i--; } while (u > 0) { t[i] = (u % 10 + '0') as u8; u = u / 10; i--; } if (neg) { t[i] = '-'; i--; } t[23] = '\\n'; syscall(1, 1, &t[i + 1], 23 - i); }
fn chk(v: int) { pr(v); ck = ck * 31 + v; }
fn sbump(p: *S, n: int) { for (i in 0..n) { p->a += i * 3 + (p->c as int); p->b = ((p->b as int) + i) as i32; p->c = (p->c + 5) as u8; p->d = p->d * 3 + 1; } }
fn init() { for (i in 0..32) { gai[i] = i * 7 ^ 3; gbu[i] = (i * 37) as u8; gwi[i] = (i * 1000 - 9000) as i32; gsh[i] = (i * 300 - 4000) as i16; gau[i] = (i as u64) * 0x9E3779B97F4A7C15; gad[i] = (i as double) * 0.25 - 3.0; } }"""

SKEL_MAIN = ["fn main() -> int {", "    init();"]


def gen_checked(seed, feats, inexact):
    # drop trailing blocks until the program fits in 150 lines; helpers are tied to the generator state so regenerate
    nb_limit = 99
    while True:
        rng_seed = seed
        src, hdr = gen_program_limited(rng_seed, feats, inexact, nb_limit)
        if src.count("\n") <= 150 or nb_limit <= 1:
            return hdr + src
        nb_limit = nb_limit - 1 if nb_limit != 99 else 7


def gen_program_limited(seed, feats, inexact, nb_limit):
    rng = random.Random(seed)
    g = G(rng, feats, inexact)
    use = [f for f in FEATURES if f in feats]
    nb = min(rng.randrange(4, 8), nb_limit)
    chosen = [rng.choice(use) for _ in range(nb)]
    if len(use) <= nb:
        chosen[:len(use)] = use
        rng.shuffle(chosen)
    out = list(PRELUDE.split("\n"))
    funcs, mains = [], []
    for k, f in enumerate(chosen):
        g.ints, g.us, g.ds = ["a", "b"], ["c", "d"], []
        body = []
        BLOCKS[f](g, body)
        funcs += ["fn f%d(a: int, b: int, c: u64, d: u64) -> int {" % k] + body + ["}"]
        for _ in range(2):
            mains.append("    chk(f%d(%s, %s, %s, %s));" % (k, g.ch(ICONST), g.ch(ICONST), g.ch(UCONST), g.ch(UCONST)))
    out += funcs + SKEL_MAIN + mains + ["    pr(gai[3] ^ gai[20]); pr(gs.a + (gs.c as int)); pr((gau[5] ^ gu0) as int); pr(gi0 + gi1 + (gbu[9] as int) + (gwi[4] as int) + (gsh[6] as int)); pr((gad[2] * 64.0) as int);",
             "    pr(ck);", "    return ck & 127;", "}"]
    for h in sorted(g.helpers):
        if h in KERNELS or h in CALLS:
            out += (KERNELS.get(h) or CALLS.get(h)).split("\n")
    return "\n".join(out) + "\n", "// seed %d features %s\n" % (seed, ",".join(chosen))


# ====================================================================== harness
LEVELS = ["-O0", "-O2", "-O1"]


def run(cmd, timeout):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return "timeout", b"", b""


def check(seed, a):
    src = gen_checked(seed, a.feats, a.inexact)
    d = tempfile.mkdtemp(prefix="kcfz")
    path = os.path.join(d, "prog.kc")
    open(path, "w").write(src)
    problems = []
    res = {}
    levels = LEVELS + (["-O1 -mavx2"] if a.avx2 else [])
    for lv in levels:
        exe = os.path.join(d, "a" + lv[1:].replace(" ", "_"))
        rc, out, err = run([a.kcs, path] + lv.split() + ["-o", exe], a.timeout * 4)
        if rc != 0:
            problems.append("compile %s failed (%s): %s" % (lv, rc, err.decode(errors="replace")[:300].strip()))
            continue
        rc, out, err = run([exe], a.timeout)
        res[lv] = (rc, out)
        if rc == "timeout" or (isinstance(rc, int) and rc < 0):
            problems.append("run %s: %s" % (lv, "timeout" if rc == "timeout" else "killed by signal %d" % -rc))
    if not problems:
        ref = res["-O0"]
        for lv in levels[1:]:
            if res[lv] != ref:
                problems.append("MISMATCH -O0 vs %s: exit %s/%s, stdout %s" % (
                    lv, ref[0], res[lv][0], "differs" if ref[1] != res[lv][1] else "same"))
    keep = a.keep or os.path.join(tempfile.gettempdir(), "kc_fuzz_o1")
    saved = None
    if problems or a.keep:
        os.makedirs(keep, exist_ok=True)
        saved = os.path.join(keep, "fuzz_%d.kc" % seed)
        open(saved, "w").write(src)
        if problems and res.get("-O0"):
            for lv in LEVELS:
                if lv in res:
                    open(os.path.join(keep, "fuzz_%d%s.out" % (seed, lv)), "wb").write(res[lv][1] + ("\nexit=%s\n" % res[lv][0]).encode())
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    os.rmdir(d)
    return seed, problems, saved


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--count", type=int, default=100)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--kcs", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bin", "kcs"))
    ap.add_argument("--keep", default=None, help="directory in which every generated program is kept")
    ap.add_argument("--only-gen", action="store_true", help="only generate (write to --keep dir or stdout), do not compile")
    ap.add_argument("--features", default=",".join(FEATURES), help="comma list of: " + " ".join(FEATURES))
    ap.add_argument("--inexact", action="store_true", help="also generate inexact float shapes (division, 0.1, fsqrt)")
    ap.add_argument("--fma", action="store_true", help="fusing-safe floats only (this is already the default; conflicts with --inexact)")
    ap.add_argument("--avx2", action="store_true", help="also compare -O1 -mavx2 (needs an AVX2 CPU)")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--timeout", type=float, default=5.0)
    a = ap.parse_args()
    a.feats = [f for f in a.features.split(",") if f]
    bad = [f for f in a.feats if f not in FEATURES]
    if bad:
        ap.error("unknown feature(s): %s" % ",".join(bad))
    if a.fma and a.inexact:
        ap.error("--fma and --inexact conflict")
    a.kcs = os.path.abspath(a.kcs)
    seeds = [a.seed + i for i in range(a.count)]
    if a.only_gen:
        for s in seeds:
            src = gen_checked(s, a.feats, a.inexact)
            if a.keep:
                os.makedirs(a.keep, exist_ok=True)
                open(os.path.join(a.keep, "fuzz_%d.kc" % s), "w").write(src)
            else:
                sys.stdout.write(src)
        return 0
    fails = 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for done, (seed, problems, saved) in enumerate(ex.map(lambda s: check(s, a), seeds), 1):
            if problems:
                fails += 1
                print("FAIL seed=%d  program: %s" % (seed, saved))
                for p in problems:
                    print("    " + p)
            if done % 50 == 0:
                print("... %d/%d programs, %d failing" % (done, len(seeds), fails), flush=True)
    print("%d programs, %d failing (levels: %s)" % (len(seeds), fails, " ".join(LEVELS)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
