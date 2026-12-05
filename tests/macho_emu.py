#!/usr/bin/env python3
"""Run a static x86-64 Mach-O executable made by kcs in the unicorn CPU emulator (no macOS needed).
usage: macho_emu.py exe [args...]   BSD system calls: write (4), mmap (197, anonymous), munmap (73) and exit (1); the exit status is passed on."""
import sys, lief
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_INSN, UcError
from unicorn.x86_const import *
path, args = sys.argv[1], sys.argv[1:]
b = lief.parse(path)
raw = open(path, 'rb').read()
mu = Uc(UC_ARCH_X86, UC_MODE_64)
for s in b.segments:
    if s.name == '__PAGEZERO' or s.virtual_size == 0: continue
    lo = s.virtual_address & ~0xFFF; hi = (s.virtual_address + s.virtual_size + 0xFFF) & ~0xFFF
    mu.mem_map(lo, hi - lo)
    mu.mem_write(s.virtual_address, raw[s.file_offset:s.file_offset + s.file_size])
STACK = 0x7ff000000000
mu.mem_map(STACK - 0x100000, 0x100000)
sp = STACK - 0x1000; ptrs = []
for a in reversed(args):
    sp -= len(a) + 1; mu.mem_write(sp, a.encode() + b'\0'); ptrs.append(sp)
ptrs.reverse(); sp &= ~15
sp -= 8 * (len(ptrs) + 3)
mu.mem_write(sp, len(args).to_bytes(8, 'little') + b''.join(p.to_bytes(8, 'little') for p in ptrs) + bytes(16))
mu.reg_write(UC_X86_REG_RSP, sp)
status = [None]; heap = [0x200000000000]
def on_syscall(uc, ud):
    n = uc.reg_read(UC_X86_REG_RAX); a1 = uc.reg_read(UC_X86_REG_RDI); a2 = uc.reg_read(UC_X86_REG_RSI); a3 = uc.reg_read(UC_X86_REG_RDX)
    if n == 0x2000004:
        sys.stdout.buffer.write(bytes(uc.mem_read(a2, a3))); sys.stdout.buffer.flush(); uc.reg_write(UC_X86_REG_RAX, a3)
    elif n == 0x20000c5:                      # mmap(addr, len, prot, flags, fd, off): anonymous memory only
        ln = (a2 + 0xFFF) & ~0xFFF
        addr = heap[0]; heap[0] += ln
        uc.mem_map(addr, ln); uc.reg_write(UC_X86_REG_RAX, addr)
    elif n == 0x2000049:                      # munmap: nothing to do
        uc.reg_write(UC_X86_REG_RAX, 0)
    elif n == 0x2000001:
        status[0] = a1 & 255; uc.emu_stop()
    else:
        sys.stderr.write("unexpected system call %#x\n" % n); status[0] = 98; uc.emu_stop()
mu.hook_add(UC_HOOK_INSN, on_syscall, None, 1, 0, UC_X86_INS_SYSCALL)
entry = b.entrypoint
try: mu.emu_start(entry, 0, count=3_000_000_000)
except UcError as e: sys.stderr.write("emulation error: %s\n" % e); sys.exit(99)
sys.exit(status[0] if status[0] is not None else 97)
