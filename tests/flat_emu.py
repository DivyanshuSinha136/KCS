#!/usr/bin/env python3
"""Run a flat x86-64 image (kcs --target=flat) in the unicorn CPU emulator.
usage: flat_emu.py image.bin [--base 0x10000] [--stack 0x90000]
Serial port 0x3F8 -> stdout, a write to port 0xF4 ends the run (its value is the exit status)."""
import sys
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_INSN, UC_HOOK_CODE, UcError
from unicorn.x86_const import UC_X86_INS_OUT, UC_X86_REG_RAX, UC_X86_REG_RDX
a = sys.argv[1:]
img = a[0]; base = 0x10000
if '--base' in a: base = int(a[a.index('--base') + 1], 0)
code = open(img, 'rb').read()
mu = Uc(UC_ARCH_X86, UC_MODE_64)
mu.mem_map(0, 0x400000)
mu.mem_write(base, code)
out = bytearray(); status = [None]
def on_out(uc, port, size, value, ud):
    if port == 0x3F8: out.append(value & 255)
    elif port == 0xF4: status[0] = value & 255; uc.emu_stop()
from unicorn.x86_const import UC_X86_INS_OUT
mu.hook_add(UC_HOOK_INSN, on_out, None, 1, 0, UC_X86_INS_OUT)
# unicorn's OUT hook needs the instruction operands: use the version that passes port, size, value
try:
    mu.emu_start(base, base + len(code), timeout=20_000_000, count=5_000_000)
except UcError as e:
    sys.stderr.write("emulation error: %s\n" % e); sys.stdout.write(out.decode('latin1')); sys.exit(99)
sys.stdout.write(out.decode('latin1'))
sys.exit(0 if status[0] == 0 else (status[0] if status[0] is not None else 98))
