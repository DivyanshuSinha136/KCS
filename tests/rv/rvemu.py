#!/usr/bin/env python3
"""Tiny RISC-V emulator for the kcs test-suite: RV32IM[A] / RV64IM[A], machine mode, UART at 0x10000000, Linux ecalls
(write=64, exit=93) for riscv64 executables.   usage: rvemu.py [--xlen 32|64] [--base A] [--timer N] [--linux] image [args...]
Image: raw binary (loaded at --base, pc = base), Intel HEX or ELF (detected).  Prints the UART / stdout bytes, exits with
the program's exit code (Linux) or 0 when the program reaches `wfi` with no interrupt pending."""
import sys, struct, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from periph import Sim, GPIO, OCI2C, SIM, UART, UTX

def sx(v, b): return v - (1 << b) if v & (1 << (b - 1)) else v

class Mem:
    def __init__(s): s.p = {}
    def page(s, a):
        k = a >> 12
        if k not in s.p: s.p[k] = bytearray(4096)
        return s.p[k]
    def rd(s, a, n):
        v = 0
        for i in range(n): v |= s.page(a + i)[(a + i) & 4095] << (8 * i)
        return v
    def wr(s, a, n, v):
        for i in range(n): s.page(a + i)[(a + i) & 4095] = (v >> (8 * i)) & 255
    def load(s, a, data):
        for i, b in enumerate(data): s.page(a + i)[(a + i) & 4095] = b

class Halt(Exception): pass

class CPU:
    def __init__(s, xlen, linux=False, timer=0):
        s.x = [0] * 32; s.pc = 0; s.xlen = xlen; s.m = Mem(); s.mask = (1 << xlen) - 1
        s.csr = {}; s.out = bytearray(); s.linux = linux; s.res = None; s.steps = 0
        s.timer = timer; s.ticks = 0; s.in_irq = False; s.f = [0] * 32; s.mtimecmp = (1 << 64) - 1; s.plic = {}; s.sim = Sim()
    def csr_r(s, n):
        if n in (0xC00, 0xB00): return s.steps & s.mask
        return s.csr.get(n, 0)
    def uart(s, c): s.out.append(c & 255)
    def lw(s, a, n, signed):
        u = s.sim.uart
        if 0x10000000 <= a < 0x10000008:                       # 16550
            o = a - 0x10000000
            if o == 0: return (u['dll'] if u['lcr'] & 0x80 else (u['rx'].pop(0) if u['rx'] else 0))
            if o == 1: return u['dlm'] if u['lcr'] & 0x80 else u['ier']
            if o == 2: return 0xC4 if (u['rx'] and u['ier'] & 1) else 0xC1
            if o == 3: return u['lcr']
            if o == 4: return u['mcr']
            if o == 5: return 0x60 | (1 if u['rx'] else 0)
            if o == 6: return 0xB0
            return u['scr']
        if GPIO <= a < GPIO + 12:
            s.sim.settle(s.steps)
            return s.sim.lv if a == GPIO else (s.sim.out if a == GPIO + 4 else s.sim.dir)
        if OCI2C <= a < OCI2C + 0x14: return s.sim.oc.read(a - OCI2C)
        if SIM <= a < SIM + 0x20:
            o = a - SIM
            if o == 0xC: return len(s.sim.uart_peer.decode()) - s.sim.uart_peer.consumed
            if o == 0x10:
                d = s.sim.uart_peer.decode(); k = s.sim.uart_peer.consumed
                if k < len(d): s.sim.uart_peer.consumed += 1; return d[k]
                return 0xFFFF
            return {0: s.sim.spi_mode, 4: s.sim.uart_period}.get(o, 0)
        if 0x0200BFF8 <= a < 0x0200C000:           # CLINT mtime (one tick per instruction)
            t = s.steps; v = (t >> (8 * (a - 0x0200BFF8))) & ((1 << (8 * n)) - 1); return sx(v, 8 * n) & s.mask if signed else v
        if 0x02004000 <= a < 0x02004008:
            v = (s.mtimecmp >> (8 * (a - 0x02004000))) & ((1 << (8 * n)) - 1); return sx(v, 8 * n) & s.mask if signed else v
        if a == 0x0C200000 + 4 and False: return 0
        v = s.m.rd(a, n)
        return sx(v, 8 * n) & s.mask if signed else v
    def sw(s, a, n, v):
        u = s.sim.uart
        if 0x10000000 <= a < 0x10000008:
            o = a - 0x10000000; v &= 255
            if o == 0:
                if u['lcr'] & 0x80: u['dll'] = v
                elif u['mcr'] & 0x10: u['rx'].append(v)         # loopback
                else: s.uart(v)
            elif o == 1:
                if u['lcr'] & 0x80: u['dlm'] = v
                else: u['ier'] = v
            elif o == 2:
                if v & 2: u['rx'].clear()
            elif o == 3: u['lcr'] = v
            elif o == 4: u['mcr'] = v
            elif o == 7: u['scr'] = v
            return
        if GPIO <= a < GPIO + 12:
            if a == GPIO + 4: s.sim.out = v & 0xFFFFFFFF
            elif a == GPIO + 8: s.sim.dir = v & 0xFFFFFFFF
            s.sim.settle(s.steps); return
        if OCI2C <= a < OCI2C + 0x14: s.sim.oc.write(a - OCI2C, v & 255); return
        if SIM <= a < SIM + 0x20:
            o = a - SIM
            if o == 0: s.sim.spi_mode = v & 3
            elif o == 4: s.sim.uart_period = v
            elif o == 8: s.sim.uart_peer.send(s.steps, v & 255)
            return
        if 0x02004000 <= a < 0x02004008:
            sh = 8 * (a - 0x02004000); mask = ((1 << (8 * n)) - 1) << sh
            s.mtimecmp = (s.mtimecmp & ~mask) | ((v << sh) & mask); return
        if a == 0x100000: raise Halt(0 if (v & 0xFFFF) == 0x5555 else (v >> 16) or 1)
        s.m.wr(a, n, v)
    def step(s):
        x = s.x; m = s.mask; xl = s.xlen
        s.steps += 1
        if (s.csr.get(0x300, 0) & 8) and (s.csr.get(0x304, 0) & 0x80) and s.steps >= s.mtimecmp:     # CLINT machine-timer interrupt
            s.csr[0x341] = s.pc; s.csr[0x342] = (1 << (xl_ := s.xlen - 1)) | 7; s.csr[0x300] = s.csr.get(0x300, 0) & ~8
            s.pc = s.csr.get(0x305, 0); s.in_irq = True
        elif s.timer and not s.in_irq and (s.csr.get(0x300, 0) & 8) and s.steps % s.timer == 0:
            s.csr[0x341] = s.pc; s.csr[0x342] = (1 << (xl - 1)) | 7; s.csr[0x300] = s.csr.get(0x300, 0) & ~8
            s.pc = s.csr.get(0x305, 0); s.in_irq = True
        i = s.m.rd(s.pc, 4); op = i & 0x7F; rd = (i >> 7) & 31; f3 = (i >> 12) & 7; r1 = (i >> 15) & 31; r2 = (i >> 20) & 31; f7 = i >> 25
        npc = s.pc + 4
        a = x[r1]; b = x[r2]
        immi = sx(i >> 20, 12)
        def w(v):
            if rd: x[rd] = v & m
        if op == 0x37: w(sx(i & 0xFFFFF000, 32))
        elif op == 0x17: w(s.pc + sx(i & 0xFFFFF000, 32))
        elif op == 0x6F:
            imm = sx(((i >> 31) << 20) | (((i >> 12) & 255) << 12) | (((i >> 20) & 1) << 11) | (((i >> 21) & 1023) << 1), 21)
            w(npc); npc = s.pc + imm
        elif op == 0x67: t = (a + immi) & ~1; w(npc); npc = t & m
        elif op == 0x63:
            imm = sx(((i >> 31) << 12) | (((i >> 7) & 1) << 11) | (((i >> 25) & 63) << 5) | (((i >> 8) & 15) << 1), 13)
            sa, sb = sx(a, xl), sx(b, xl)
            t = {0: a == b, 1: a != b, 4: sa < sb, 5: sa >= sb, 6: a < b, 7: a >= b}[f3]
            if t: npc = s.pc + imm
        elif op == 0x03:
            ad = (a + immi) & m
            w({0: lambda: s.lw(ad, 1, True), 1: lambda: s.lw(ad, 2, True), 2: lambda: s.lw(ad, 4, True), 3: lambda: s.lw(ad, 8, True),
               4: lambda: s.lw(ad, 1, False), 5: lambda: s.lw(ad, 2, False), 6: lambda: s.lw(ad, 4, False)}[f3]())
        elif op == 0x23:
            imm = sx(((i >> 25) << 5) | ((i >> 7) & 31), 12)
            s.sw((a + imm) & m, 1 << f3, b)
        elif op == 0x13:
            sh = (i >> 20) & (63 if xl == 64 else 31)
            if f3 == 0: w(a + immi)
            elif f3 == 2: w(1 if sx(a, xl) < immi else 0)
            elif f3 == 3: w(1 if a < (immi & m) else 0)
            elif f3 == 4: w(a ^ immi)
            elif f3 == 6: w(a | immi)
            elif f3 == 7: w(a & immi)
            elif f3 == 1: w(a << sh)
            else: w(sx(a, xl) >> sh if (i >> 30) & 1 else a >> sh)
        elif op == 0x1B and xl == 64:
            if f3 == 0: w(sx((a + immi) & 0xFFFFFFFF, 32))
            else: raise Exception("op-imm-32 f3 %d" % f3)
        elif op == 0x33:
            sa, sb = sx(a, xl), sx(b, xl)
            if f7 == 1:
                if f3 == 0: w(sa * sb)
                elif f3 == 1: w((sa * sb) >> xl)
                elif f3 == 3: w((a * b) >> xl)
                elif f3 == 4: w(m if b == 0 else (-(abs(sa) // abs(sb)) if (sa < 0) != (sb < 0) else abs(sa) // abs(sb)) if not (sa == -(1 << (xl - 1)) and sb == -1) else sa)
                elif f3 == 5: w(m if b == 0 else a // b)
                elif f3 == 6: w(a if b == 0 else (0 if (sa == -(1 << (xl - 1)) and sb == -1) else (abs(sa) % abs(sb)) * (-1 if sa < 0 else 1)))
                elif f3 == 7: w(a if b == 0 else a % b)
                else: raise Exception("mul f3")
            else:
                sh = b & (xl - 1)
                if f3 == 0: w(a - b if f7 == 32 else a + b)
                elif f3 == 1: w(a << sh)
                elif f3 == 2: w(1 if sa < sb else 0)
                elif f3 == 3: w(1 if a < b else 0)
                elif f3 == 4: w(a ^ b)
                elif f3 == 5: w(sa >> sh if f7 == 32 else a >> sh)
                elif f3 == 6: w(a | b)
                else: w(a & b)
        elif op == 0x07:                                     # flw / fld: the registers hold raw bit patterns
            ad = (a + immi) & m
            s.f[rd] = s.m.rd(ad, 4 if f3 == 2 else 8)
        elif op == 0x27:
            imm = sx(((i >> 25) << 5) | ((i >> 7) & 31), 12)
            s.sw((a + imm) & m, 4 if f3 == 2 else 8, s.f[r2])
        elif op == 0x53:
            dbl = (f7 & 3) == 1; f5 = f7 >> 2
            def unp(v): return struct.unpack('<d', struct.pack('<Q', v & (2**64 - 1)))[0] if dbl else struct.unpack('<f', struct.pack('<I', v & 0xFFFFFFFF))[0]
            def pk(v):
                if dbl: return struct.unpack('<Q', struct.pack('<d', v))[0]
                try: return struct.unpack('<I', struct.pack('<f', v))[0]
                except OverflowError: return 0x7F800000 if v > 0 else 0xFF800000
            fa, fb = unp(s.f[r1]), unp(s.f[r2])
            if f7 in (0x70, 0x71): w(sx(s.f[r1] & 0xFFFFFFFF, 32) if f7 == 0x70 else s.f[r1])
            elif f7 in (0x78, 0x79): s.f[rd] = (a & 0xFFFFFFFF) if f7 == 0x78 else a
            elif f7 in (0x68, 0x69): s.f[rd] = pk(float(sx(a & 0xFFFFFFFF, 32) if r2 == 0 else sx(a, 64)))
            elif f7 in (0x60, 0x61):
                lim = (1 << (xl - 1)) if r2 == 0 and xl == 32 or r2 == 0 else (1 << 63)
                bits = 32 if r2 == 0 else 64
                v = 0 if fa != fa else (int(fa) if math.isfinite(fa) else (2**63 if fa > 0 else -2**63))
                v = max(-(1 << (bits - 1)), min((1 << (bits - 1)) - 1, v))
                w(sx(v & ((1 << bits) - 1), bits))
            elif f7 == 0x20 and r2 == 1: s.f[rd] = struct.unpack('<I', struct.pack('<f', fa if (r1 or True) else 0))[0] if False else struct.unpack('<I', struct.pack('<f', struct.unpack('<d', struct.pack('<Q', s.f[r1]))[0]))[0]
            elif f7 == 0x20 and r2 == r1: s.f[rd] = s.f[r1]
            elif f7 == 0x21: s.f[rd] = struct.unpack('<Q', struct.pack('<d', struct.unpack('<f', struct.pack('<I', s.f[r1] & 0xFFFFFFFF))[0]))[0]
            elif f5 == 0: s.f[rd] = pk(fa + fb)
            elif f5 == 1: s.f[rd] = pk(fa - fb)
            elif f5 == 2: s.f[rd] = pk(fa * fb)
            elif f5 == 3: s.f[rd] = pk((fa / fb) if fb != 0 else (math.copysign(math.inf, fa) * math.copysign(1, fb) if fa == fa and fa != 0 else math.nan))
            elif f5 == 0x0B: s.f[rd] = pk(math.sqrt(fa) if fa >= 0 else math.nan)
            elif f5 == 0x14:
                w({2: fa == fb, 1: fa < fb, 0: fa <= fb}[f3] and 1 or 0)
            else: raise Exception("fp op %08x" % i)
        elif op == 0x0F: pass
        elif op == 0x2F:
            n = 4 if f3 == 2 else 8; f5 = i >> 27; ad = a
            old = s.lw(ad, n, True)
            if f5 == 2: w(old); s.res = ad
            elif f5 == 3:
                if s.res == ad: s.sw(ad, n, b); w(0)
                else: w(1)
                s.res = None
            else:
                nv = {1: b, 0: old + b}[f5]; s.sw(ad, n, nv & m); w(old)
        elif op == 0x73:
            if f3 == 0:
                if i == 0x73:
                    if s.linux:
                        n = x[17]
                        if n == 93: raise Halt(x[10] & 255)
                        if n == 64: s.out += bytes(s.m.rd(x[11] + k, 1) for k in range(x[12])); x[10] = x[12]
                        elif n == 222:
                            ln = (x[11] + 4095) & ~4095; s.mmap_at = getattr(s, 'mmap_at', 0x40000000); x[10] = s.mmap_at; s.mmap_at += ln
                        elif n == 215: x[10] = 0
                        elif n == 113:
                            s.m.wr(x[11], 8, s.steps // 10000000); s.m.wr(x[11] + 8, 8, (s.steps * 100) % 1000000000); x[10] = 0
                        elif n == 63: x[10] = 0
                        elif n == 172: x[10] = 100
                        elif n == 129: raise Halt(134)
                        else: x[10] = m
                    else: raise Halt(0)
                elif i == 0x10500073:
                    raise Halt(x[10] & 255)
                elif i == 0x30200073: npc = s.csr.get(0x341, 0); s.csr[0x300] = s.csr.get(0x300, 0) | 8; s.in_irq = False
                elif i == 0x00100073: raise Exception("ebreak at %x" % s.pc)
                else: raise Exception("system %x" % i)
            else:
                c = (i >> 20) & 0xFFF; old = s.csr_r(c); src = r1 if f3 >= 5 else a
                if f3 in (1, 5): new = src
                elif f3 in (2, 6): new = old | src
                else: new = old & ~src
                if not (f3 in (2, 3, 6, 7) and r1 == 0): s.csr[c] = new & m
                w(old)
        else: raise Exception("illegal instruction %08x at %x" % (i, s.pc))
        x[0] = 0
        s.pc = npc & m


# ----------------------------------------------------------------------------------------------- AArch64 (subset kcs emits)
M64 = (1 << 64) - 1
class A64(CPU):
    """AArch64 little-endian EL1/EL0 subset: integer, loads/stores, branches, FP double/single, exclusives, a few system registers."""
    def __init__(s, linux=False, timer=0):
        CPU.__init__(s, 64, linux, timer)
        s.sp = 0; s.n = s.z = s.c = s.v = 0; s.sr = {}; s.irq_en = False; s.excl = None
    # PL011 UART at 0x09000000
    def lw(s, a, n, signed):
        if a == 0x09000018: return 0x10                 # flag register: transmit FIFO not full, receive FIFO empty
        return CPU.lw(s, a, n, signed)
    def sw(s, a, n, v):
        if a == 0x09000000: s.uart(v); return
        CPU.sw(s, a, n, v)
    def r(s, i, sp=False):
        if i == 31: return s.sp if sp else 0
        return s.x[i]
    def w(s, i, v, sp=False):
        v &= M64
        if i == 31:
            if sp: s.sp = v
        else: s.x[i] = v
    def addc(s, a, b, cin, sub):
        if sub: b = (~b) & M64
        t = a + b + cin; res = t & M64
        s.n = res >> 63; s.z = 1 if res == 0 else 0; s.c = 1 if t > M64 else 0
        sa, sb, sr_ = a >> 63, b >> 63, res >> 63
        s.v = 1 if (sa == sb and sr_ != sa) else 0
        return res
    def cond(s, c):
        t = {0: s.z == 1, 1: s.z == 0, 2: s.c == 1, 3: s.c == 0, 4: s.n == 1, 5: s.n == 0, 6: s.v == 1, 7: s.v == 0,
             8: s.c == 1 and s.z == 0, 9: s.c == 0 or s.z == 1, 10: s.n == s.v, 11: s.n != s.v,
             12: s.z == 0 and s.n == s.v, 13: s.z == 1 or s.n != s.v, 14: True, 15: True}[c >> 1 << 1 if False else c]
        return t
    def fd(s, i): return struct.unpack('<d', struct.pack('<Q', s.f[i] & M64))[0]
    def fs(s, i): return struct.unpack('<f', struct.pack('<I', s.f[i] & 0xFFFFFFFF))[0]
    def setd(s, i, v): s.f[i] = struct.unpack('<Q', struct.pack('<d', v))[0]
    def sets(s, i, v):
        try: s.f[i] = struct.unpack('<I', struct.pack('<f', v))[0]
        except OverflowError: s.f[i] = 0x7F800000 if v > 0 else 0xFF800000
    def sysreg(s, i):
        idv = (i >> 5) & 0xFFFF
        return idv
    def step(s):
        s.steps += 1
        if s.timer and s.irq_en and not s.in_irq and s.steps % s.timer == 0:
            s.sr['elr'] = s.pc; s.in_irq = True; s.irq_en = False
            s.pc = s.sr.get(0xC600, 0) + 0x280
        i = s.m.rd(s.pc, 4); pc = s.pc; npc = pc + 4
        rd = i & 31; rn = (i >> 5) & 31; rm = (i >> 16) & 31
        sf = i >> 31
        top = (i >> 24) & 0xFF
        def sxt(v, b): return v - (1 << b) if v & (1 << (b - 1)) else v
        if (i & 0x1F000000) == 0x10000000:                                   # adr / adrp
            imm = sxt((((i >> 5) & 0x7FFFF) << 2) | ((i >> 29) & 3), 21)
            if i >> 31: s.w(rd, (pc & ~4095) + (imm << 12))
            else: s.w(rd, pc + imm)
        elif (i & 0x1F800000) == 0x11000000:                                 # add/sub immediate
            imm = ((i >> 10) & 0xFFF) << (12 if (i >> 22) & 1 else 0)
            op = (i >> 30) & 1; S = (i >> 29) & 1
            a = s.r(rn, True)
            if S: res = s.addc(a, imm, 1 if op else 0, op); s.w(rd, res)
            else: s.w(rd, (a - imm) if op else (a + imm), True)
        elif (i & 0x1F800000) == 0x12800000:                                 # move wide
            opc = (i >> 29) & 3; hw = (i >> 21) & 3; imm = (i >> 5) & 0xFFFF
            if opc == 0: s.w(rd, ~(imm << (16 * hw)))
            elif opc == 2: s.w(rd, imm << (16 * hw))
            else:
                v = s.r(rd) & ~(0xFFFF << (16 * hw)); s.w(rd, v | (imm << (16 * hw)))
        elif (i & 0x1F800000) == 0x13000000:                                 # bitfield
            opc = (i >> 29) & 3; immr = (i >> 16) & 63; imms = (i >> 10) & 63; src = s.r(rn)
            if imms >= immr:
                wd = imms - immr + 1; res = (src >> immr) & ((1 << wd) - 1)
                if opc == 0 and (res >> (wd - 1)) & 1: res |= (M64 << wd) & M64
            else:
                wd = imms + 1; res = ((src & ((1 << wd) - 1)) << (64 - immr)) & M64
                if opc == 0 and (src >> imms) & 1: res |= (M64 << (64 - immr + wd)) & M64
                    # sign-extension above the field
            s.w(rd, res)
        elif (i & 0x7C000000) == 0x14000000:                                 # b / bl
            imm = sxt(i & 0x3FFFFFF, 26) << 2
            if i >> 31: s.x[30] = npc
            npc = pc + imm
        elif (i & 0xFF000010) == 0x54000000:                                 # b.cond
            if s.cond(i & 15): npc = pc + (sxt((i >> 5) & 0x7FFFF, 19) << 2)
        elif (i & 0x7E000000) == 0x34000000:                                 # cbz / cbnz
            v = s.r(rd) if sf else s.r(rd) & 0xFFFFFFFF
            if (v == 0) != bool((i >> 24) & 1): npc = pc + (sxt((i >> 5) & 0x7FFFF, 19) << 2)
        elif (i & 0xFE000000) == 0xD6000000:                                 # br / blr / ret / eret
            opc = (i >> 21) & 15
            if opc == 4: npc = s.sr.get('elr', 0); s.in_irq = False; s.irq_en = True
            else:
                if opc == 1: s.x[30] = npc
                npc = s.r(rn)
        elif (i & 0xFFE0001F) == 0xD4000001:                                 # svc
            s.svc()
        elif (i & 0xFFE0001F) == 0xD4200000: raise Exception("brk at %x" % pc)
        elif (i & 0xFFC00000) == 0xD5000000 or (i & 0xFFF00000) == 0xD5300000 or (i & 0xFFF00000) == 0xD5100000:
            if (i & 0xFFFFF01F) == 0xD503201F:
                op2 = (i >> 5) & 7; crm = (i >> 8) & 15
                if crm == 0 and op2 == 3: raise Halt(s.x[0] & 255)          # wfi
            elif (i & 0xFFFFF0FF) == 0xD50340DF: pass
            elif (i & 0xFFFFFFDF) == 0xD50342DF: s.irq_en = bool(i & 0x20)  # msr daifclr/daifset, #2 (bit 5 distinguishes clr / set)
            elif (i & 0xFFF00000) == 0xD5300000 or (i & 0xFFF00000) == 0xD5100000:
                idv = (i >> 5) & 0xFFFF
                if (i >> 21) & 1:                                            # mrs
                    if idv == 0xDF02: s.w(rd, s.steps)
                    elif idv == 0xC201: s.w(rd, s.sr.get('elr', 0))
                    else: s.w(rd, s.sr.get(idv, 0))
                else: s.sr[idv] = s.r(rd)
            else: pass                                                       # barriers, dc / ic
        elif (i & 0x3F000000) == 0x08000000:                                 # ldxr / stxr
            L = (i >> 22) & 1; ad = s.r(rn, True)
            if L: s.w(rd, s.lw(ad, 8, False)); s.excl = ad
            else:
                if s.excl == ad: s.sw(ad, 8, s.r(rd)); s.w(rm, 0)
                else: s.w(rm, 1)
                s.excl = None
        elif (i & 0x3B000000) == 0x18000000 and ((i >> 30) == 1):            # ldr literal (x)
            s.w(rd, s.lw(pc + (sxt((i >> 5) & 0x7FFFF, 19) << 2), 8, False))
        elif (i & 0x3E000000) == 0x28000000:                                 # ldp / stp
            L = (i >> 22) & 1; idx = (i >> 23) & 3; imm = sxt((i >> 15) & 0x7F, 7) << 3; rt2 = (i >> 10) & 31
            ad = s.r(rn, True)
            if idx in (2, 3): ad += imm
            if L: s.w(rd, s.lw(ad & M64, 8, False)); s.w(rt2, s.lw((ad + 8) & M64, 8, False))
            else: s.sw(ad & M64, 8, s.r(rd)); s.sw((ad + 8) & M64, 8, s.r(rt2))
            if idx == 1: s.w(rn, ad + imm, True)
            elif idx == 3: s.w(rn, ad, True)
        elif (i & 0x3A000000) == 0x38000000:                                 # ldr / str (immediate, all forms), V = bit 26
            size = (i >> 30) & 3; V = (i >> 26) & 1; opc = (i >> 22) & 3
            if (i >> 24) & 1: ad = s.r(rn, True) + (((i >> 10) & 0xFFF) << size); wb = None
            else:
                imm9 = sxt((i >> 12) & 0x1FF, 9); mode = (i >> 10) & 3; base = s.r(rn, True)
                if mode == 0: ad = base + imm9; wb = None
                elif mode == 1: ad = base; wb = base + imm9
                else: ad = base + imm9; wb = ad
            ad &= M64; nb = 1 << size
            if V:
                if opc == 1: s.f[rd] = s.m.rd(ad, nb)
                else: s.sw(ad, nb, s.f[rd])
            elif opc == 0: s.sw(ad, nb, s.r(rd))
            elif opc == 1: s.w(rd, s.lw(ad, nb, False))
            else: s.w(rd, sxt(s.lw(ad, nb, False), 8 * nb))
            if wb is not None: s.w(rn, wb, True)
        elif (i & 0x1F000000) == 0x0A000000:                                 # logical shifted register
            opc = (i >> 29) & 3; N = (i >> 21) & 1; sh = (i >> 10) & 63
            b = (s.r(rm) << sh) & M64 if ((i >> 22) & 3) == 0 else s.r(rm)
            if N: b = ~b & M64
            a = s.r(rn)
            res = a & b if opc in (0, 3) else (a | b if opc == 1 else a ^ b)
            if opc == 3: s.n = res >> 63; s.z = int(res == 0); s.c = s.v = 0
            s.w(rd, res)
        elif (i & 0x1F000000) == 0x0B000000:                                 # add/sub shifted or extended register
            op = (i >> 30) & 1; S = (i >> 29) & 1
            if (i >> 21) & 1:                                                # extended: UXTX only
                b = (s.r(rm) << ((i >> 10) & 7)) & M64; a = s.r(rn, True)
            else:
                assert ((i >> 22) & 3) == 0
                b = (s.r(rm) << ((i >> 10) & 63)) & M64; a = s.r(rn)
            if S: res = s.addc(a, b, 1 if op else 0, op); s.w(rd, res)
            else: s.w(rd, (a - b) if op else (a + b), (i >> 21) & 1)
        elif (i & 0x1F000000) == 0x1B000000:                                 # madd / msub
            ra = (i >> 10) & 31; o0 = (i >> 15) & 1
            p = s.r(rn) * s.r(rm)
            s.w(rd, s.r(ra) - p if o0 else s.r(ra) + p)
        elif (i & 0x1FE00000) == 0x1AC00000:                                 # udiv sdiv lslv lsrv asrv
            opc = (i >> 10) & 63; a = s.r(rn); b = s.r(rm)
            sa = a - (1 << 64) if a >> 63 else a; sb = b - (1 << 64) if b >> 63 else b
            if opc == 2: s.w(rd, 0 if b == 0 else a // b)
            elif opc == 3: s.w(rd, 0 if b == 0 else int(abs(sa) // abs(sb)) * (-1 if (sa < 0) != (sb < 0) else 1))
            elif opc == 8: s.w(rd, a << (b & 63))
            elif opc == 9: s.w(rd, a >> (b & 63))
            elif opc == 10: s.w(rd, sa >> (b & 63))
            else: raise Exception("dp2 %08x" % i)
        elif (i & 0x1FE00000) == 0x1A800000:                                 # csel / csinc
            cc = (i >> 12) & 15; op = (i >> 30) & 1; o2 = (i >> 10) & 1
            s.w(rd, s.r(rn) if s.cond(cc) else (s.r(rm) + 1 if o2 else s.r(rm)))
        elif (i & 0xFFFFFC00) == 0x9E660000: s.w(rd, s.f[rn] & M64)         # fmov x, d
        elif (i & 0xFFFFFC00) == 0x9E670000: s.f[rd] = s.r(rn)               # fmov d, x
        elif (i & 0xFFFFFC00) == 0x9E620000: s.setd(rd, float(s.r(rn) - (1 << 64) if s.r(rn) >> 63 else s.r(rn)))
        elif (i & 0xFFFFFC00) == 0x9E780000:
            v = s.fd(rn)
            iv = 0 if v != v else (int(v) if abs(v) < 2 ** 63 else (2 ** 63 - 1 if v > 0 else -2 ** 63)); s.w(rd, iv)
        elif (i & 0xFFE0FC00) in (0x1E602800, 0x1E603800, 0x1E600800, 0x1E601800):
            a, b = s.fd(rn), s.fd(rm); k = i & 0xFFE0FC00
            if k == 0x1E602800: s.setd(rd, a + b)
            elif k == 0x1E603800: s.setd(rd, a - b)
            elif k == 0x1E600800: s.setd(rd, a * b)
            else: s.setd(rd, (a / b) if b != 0 else (float('nan') if a == 0 or a != a else float('inf') * (1 if (a > 0) == (str(b)[0] != '-') else -1)))
        elif (i & 0xFFFFFC00) == 0x1E61C000: v = s.fd(rn); s.setd(rd, math.sqrt(v) if v >= 0 else float('nan'))
        elif (i & 0xFFFFFC00) == 0x1E624000: s.sets(rd, s.fd(rn))
        elif (i & 0xFFFFFC00) == 0x1E22C000: s.setd(rd, s.fs(rn))
        elif (i & 0xFFE0FC1F) == 0x1E602000:
            a, b = s.fd(rn), s.fd(rm)
            if a != a or b != b: s.n, s.z, s.c, s.v = 0, 0, 1, 1
            elif a == b: s.n, s.z, s.c, s.v = 0, 1, 1, 0
            elif a < b: s.n, s.z, s.c, s.v = 1, 0, 0, 0
            else: s.n, s.z, s.c, s.v = 0, 0, 1, 0
        else: raise Exception("illegal / unsupported A64 instruction %08x at %x" % (i, pc))
        s.pc = npc & M64
    def svc(s):
        x = s.x; n = x[8]; m = M64
        if not s.linux: raise Exception("svc in bare metal")
        if n in (93, 94): raise Halt(x[0] & 255)
        if n == 64: s.out += bytes(s.m.rd(x[1] + k, 1) for k in range(x[2])); x[0] = x[2]
        elif n == 222:
            ln = (x[1] + 4095) & ~4095; s.mmap_at = getattr(s, 'mmap_at', 0x40000000); x[0] = s.mmap_at; s.mmap_at += ln
        elif n == 215: x[0] = 0
        elif n == 113: s.m.wr(x[1], 8, s.steps // 10000000); s.m.wr(x[1] + 8, 8, (s.steps * 100) % 1000000000); x[0] = 0
        elif n == 63: x[0] = 0
        elif n == 172: x[0] = 100
        elif n == 129: raise Halt(134)
        else: x[0] = m

def load_image(cpu, path, base):
    d = open(path, 'rb').read()
    if d[:4] == b'\x7fELF':
        is64 = d[4] == 2
        if is64: phoff, = struct.unpack_from('<Q', d, 32); entry, = struct.unpack_from('<Q', d, 24); phent, phn = struct.unpack_from('<HH', d, 54)
        else: phoff, = struct.unpack_from('<I', d, 28); entry, = struct.unpack_from('<I', d, 24); phent, phn = struct.unpack_from('<HH', d, 42)
        for k in range(phn):
            o = phoff + k * phent
            if is64: t, fl, off, va, pa, fs, ms, al = struct.unpack_from('<IIQQQQQQ', d, o)
            else: t, off, va, pa, fs, ms, fl, al = struct.unpack_from('<IIIIIIII', d, o)
            if t == 1: cpu.m.load(va, d[off:off + fs])
        return entry
    if d[:1] == b':':
        ent = base; up = 0
        for ln in d.decode().split():
            n = int(ln[1:3], 16); a = int(ln[3:7], 16); t = int(ln[7:9], 16); dat = bytes.fromhex(ln[9:9 + 2 * n])
            assert sum(bytes.fromhex(ln[1:])) & 255 == 0, "bad hex checksum"
            if t == 0: cpu.m.load(up + a, dat)
            elif t == 4: up = int.from_bytes(dat, 'big') << 16
            elif t == 5: ent = int.from_bytes(dat, 'big')
        return ent
    cpu.m.load(base, d); return base

def main():
    arch = 'riscv'; a = sys.argv[1:]; xlen = 32; base = 0x80000000; linux = False; timer = 0; stack = 0
    while a and a[0].startswith('--'):
        o = a.pop(0)
        if o == '--xlen': xlen = int(a.pop(0))
        elif o == '--base': base = int(a.pop(0), 0)
        elif o == '--timer': timer = int(a.pop(0))
        elif o == '--stack': stack = int(a.pop(0), 0)
        elif o == '--linux': linux = True
        elif o == '--arch': arch = a.pop(0)
    cpu = A64(linux, timer) if arch == 'aarch64' else CPU(xlen, linux, timer)
    cpu.pc = load_image(cpu, a[0], base)
    if linux:
        sp = stack or 0x7FFF0000
        args = a[1:] if False else a[:1] + a[1:]
        ptrs = []; top = sp
        for s_ in args:
            top -= len(s_) + 1; cpu.m.load(top, s_.encode() + b'\0'); ptrs.append(top)
        top &= ~15; top -= 8 * (len(ptrs) + 3); cpu.m.wr(top, 8, len(ptrs))
        for k, p in enumerate(ptrs): cpu.m.wr(top + 8 + 8 * k, 8, p)
        if arch == 'aarch64': cpu.sp = top
        else: cpu.x[2] = top
    code = 0
    try:
        for _ in range(200_000_000): cpu.step()
        print("rvemu: step limit", file=sys.stderr); code = 99
    except Halt as h: code = h.args[0]
    sys.stdout.buffer.write(bytes(cpu.out)); sys.stdout.flush()
    sys.exit(code)
main()
