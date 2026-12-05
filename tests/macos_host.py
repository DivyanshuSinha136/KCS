#!/usr/bin/env python3
"""Run a static x86-64 Mach-O program (made by kcs) in the unicorn CPU emulator with a *macOS host* underneath: the BSD system calls
a program such as kcs.macos uses (files, directories, stat64, getdirentries64, fcntl F_GETPATH, sockets, fork/execve/wait4, ...) are
answered by the real operating system, with macOS's numbers, structures, flags and error convention (carry flag + positive errno).

   macos_host.py program [args...]        the exit status is passed on

   fork is a real fork of this process (the emulator state is copied by the kernel); execve of a Mach-O starts a new emulator,
   execve of anything else is a real exec. EMU_FORK_MODE=A|B chooses what a forked child sees in rax (its own pid | its parent's pid),
   because macOS tells parent and child apart in rdx, which the compiler's `syscall` cannot see.
   This is a model of macOS built from its documented ABI: a test of the logic of the code, not a replacement for a Mac."""
import errno, os, socket, struct, sys, time
import lief
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64, UC_HOOK_INSN, UcError
from unicorn.x86_const import *

MACHO_MAGICS = (b"\xcf\xfa\xed\xfe",)
# Linux errno -> macOS errno (the ones kcs can meet)
E_MAP = {errno.EAGAIN: 35, errno.ETIMEDOUT: 60, errno.ECONNREFUSED: 61, errno.ENOTEMPTY: 66, errno.ENAMETOOLONG: 63, errno.ELOOP: 62,
         errno.EADDRINUSE: 48, errno.ENETUNREACH: 51, errno.ECONNRESET: 54, errno.EPIPE: 32, errno.ENOTCONN: 57, errno.EHOSTUNREACH: 65,
         errno.EINPROGRESS: 36, errno.EALREADY: 37, errno.ENOTSOCK: 38}


def run(path, argv, envp):
    b = lief.parse(path)
    raw = open(path, "rb").read()
    mu = Uc(UC_ARCH_X86, UC_MODE_64)
    for s in b.segments:
        if s.name == "__PAGEZERO" or s.virtual_size == 0:
            continue
        lo = s.virtual_address & ~0xFFF
        hi = (s.virtual_address + s.virtual_size + 0xFFF) & ~0xFFF
        mu.mem_map(lo, hi - lo)
        mu.mem_write(s.virtual_address, raw[s.file_offset:s.file_offset + s.file_size])
    STACK = 0x7ff000000000
    mu.mem_map(STACK - 0x800000, 0x800000)
    sp = STACK - 0x1000
    def push_str(sp, s):
        sp -= len(s) + 1
        mu.mem_write(sp, s.encode() + b"\0")
        return sp
    a_ptrs = []; e_ptrs = []
    sp = push_str(sp, os.path.abspath(path))                       # the "apple" string (executable_path=...)
    for a in reversed(argv): sp = push_str(sp, a); a_ptrs.append(sp)
    for e in reversed(envp): sp = push_str(sp, e); e_ptrs.append(sp)
    a_ptrs.reverse(); e_ptrs.reverse()
    sp &= ~15
    words = [len(argv)] + a_ptrs + [0] + e_ptrs + [0, 0]
    sp -= 8 * len(words); sp &= ~15
    mu.mem_write(sp, b"".join(w.to_bytes(8, "little") for w in words))
    mu.reg_write(UC_X86_REG_RSP, sp)

    status = [None]; heap = [0x200000000000]
    dirs = {}                      # fd -> remaining dirent bytes (getdirentries64)
    paths = {}                     # fd -> path it was opened with (fcntl F_GETPATH)
    socks = {}                     # fd -> socket object
    fork_mode = os.environ.get("EMU_FORK_MODE", "A")

    def rd(addr, n): return bytes(mu.mem_read(addr, n))
    def cstr(addr):
        out = bytearray()
        while True:
            c = rd(addr + len(out), 1)
            if c == b"\0": return out.decode("utf-8", "surrogateescape")
            out += c
            if len(out) > 65536: raise ValueError("unterminated string")
    def ptr_list(addr):
        out = []
        while addr:
            p = int.from_bytes(rd(addr + 8 * len(out), 8), "little")
            if p == 0: break
            out.append(cstr(p))
        return out
    def err(e):
        eno = e.errno if hasattr(e, "errno") and e.errno else errno.EIO
        mu.reg_write(UC_X86_REG_RAX, E_MAP.get(eno, eno))
        mu.reg_write(UC_X86_REG_EFLAGS, mu.reg_read(UC_X86_REG_EFLAGS) | 1)           # carry set: an error
    def ok(v=0):
        mu.reg_write(UC_X86_REG_RAX, v & 0xFFFFFFFFFFFFFFFF)
        mu.reg_write(UC_X86_REG_EFLAGS, mu.reg_read(UC_X86_REG_EFLAGS) & ~1)

    def open_flags(f):
        o = f & 3
        if f & 0x200: o |= os.O_CREAT
        if f & 0x400: o |= os.O_TRUNC
        if f & 0x8: o |= os.O_APPEND
        if f & 0x800: o |= os.O_EXCL
        if f & 0x100000: o |= os.O_DIRECTORY
        return o

    def pack_stat(st):
        m = bytearray(144)
        struct.pack_into("<iHHQIIi", m, 0, st.st_dev & 0x7FFFFFFF, st.st_mode & 0xFFFF, st.st_nlink, st.st_ino, st.st_uid, st.st_gid, 0)
        for off, t in ((32, st.st_atime_ns), (48, st.st_mtime_ns), (64, st.st_ctime_ns), (80, st.st_ctime_ns)):
            struct.pack_into("<qq", m, off, t // 10**9, t % 10**9)
        struct.pack_into("<qqi", m, 96, st.st_size, st.st_blocks, 4096)
        return bytes(m)

    def dirents(path):
        out = bytearray()
        for name in [".", ".."] + sorted(os.listdir(path)):
            nb = name.encode("utf-8", "surrogateescape")
            reclen = (21 + len(nb) + 1 + 7) & ~7
            ino = os.lstat(os.path.join(path, name)).st_ino if name not in (".", "..") else 1
            d = struct.pack("<QQHHB", ino, 0, reclen, len(nb), 4) + nb + b"\0"
            out += d.ljust(reclen, b"\0")
        return bytes(out)

    def on_syscall(uc, ud):
        n = uc.reg_read(UC_X86_REG_RAX)
        if (n >> 24) != 2:
            sys.stderr.write("macos_host: not a BSD system call: %#x\n" % n); status[0] = 98; uc.emu_stop(); return
        n &= 0xFFFFFF
        a1 = uc.reg_read(UC_X86_REG_RDI); a2 = uc.reg_read(UC_X86_REG_RSI); a3 = uc.reg_read(UC_X86_REG_RDX)
        a4 = uc.reg_read(UC_X86_REG_R10); a5 = uc.reg_read(UC_X86_REG_R8); a6 = uc.reg_read(UC_X86_REG_R9)
        try:
            if n == 1:                                                   # exit
                status[0] = a1 & 255; uc.emu_stop()
            elif n == 2:                                                 # fork: a real fork of this process
                sys.stdout.flush(); sys.stderr.flush()
                pid = os.fork()
                if pid == 0:
                    ok(os.getpid() if fork_mode == "A" else os.getppid())
                    uc.reg_write(UC_X86_REG_RDX, 1)
                else:
                    ok(pid)
                    uc.reg_write(UC_X86_REG_RDX, 0)
            elif n == 3:                                                 # read
                data = os.read(a1, a3); mu.mem_write(a2, data) if data else None; ok(len(data))
            elif n == 4:                                                 # write
                ok(os.write(a1, rd(a2, a3)))
            elif n == 5:                                                 # open
                p = cstr(a1); fd = os.open(p, open_flags(a2), a3 or 0o666); paths[fd] = os.path.abspath(p); ok(fd)
            elif n == 6:                                                 # close
                fd = a1
                if fd in socks: socks.pop(fd).close()
                else: os.close(fd)
                dirs.pop(fd, None); paths.pop(fd, None); ok()
            elif n == 7:                                                 # wait4(pid, &status, options, rusage)
                pid, st = os.waitpid(a1 if a1 < 1 << 63 else a1 - (1 << 64), a3)
                if pid and a2: mu.mem_write(a2, struct.pack("<i", st))
                ok(pid)
            elif n == 10: os.unlink(cstr(a1)); ok()                      # unlink
            elif n == 12: os.chdir(cstr(a1)); ok()                       # chdir
            elif n == 15: os.chmod(cstr(a1), a2); ok()                   # chmod
            elif n == 20: ok(os.getpid())
            elif n == 39: ok(os.getppid())
            elif n == 37:                                                # kill (a negative pid: a process group)
                pid = a1 if a1 < 1 << 63 else a1 - (1 << 64)
                os.killpg(-pid, a2) if pid < 0 else os.kill(pid, a2); ok()
            elif n == 54: raise OSError(errno.ENOTTY, "not a tty")        # ioctl TIOCGETA: never a terminal here
            elif n == 59:                                                # execve: a Mach-O runs in a fresh emulator, anything else is a real exec
                p = cstr(a1); av = ptr_list(a2); ev = ptr_list(a3)
                head = open(p, "rb").read(4)
                sys.stdout.flush(); sys.stderr.flush()
                if head in MACHO_MAGICS: os.execve(sys.executable, [sys.executable, os.path.abspath(__file__), p] + av[1:], dict(e.split("=", 1) for e in ev if "=" in e))
                os.execve(p, av, dict(e.split("=", 1) for e in ev if "=" in e))
            elif n == 73: ok()                                           # munmap
            elif n == 82: os.setpgid(0, 0); ok()                         # setpgid
            elif n == 90: ok(os.dup2(a1, a2))                            # dup2
            elif n == 92:                                                # fcntl
                if a2 == 50:                                             # F_GETPATH
                    p = paths.get(a1) or os.readlink("/proc/self/fd/%d" % a1)
                    mu.mem_write(a3, p.encode() + b"\0"); ok()
                else: raise OSError(errno.EINVAL, "fcntl")
            elif n == 93:                                                # select: kcs only sleeps with it
                tv = struct.unpack("<qi", rd(a5, 12)) if a5 else (0, 0)
                time.sleep(tv[0] + tv[1] / 1e6); ok()
            elif n == 97:                                                # socket
                s = socket.socket(a1, a2, a3); socks[s.fileno()] = s; ok(s.fileno())
            elif n == 98:                                                # connect(fd, sockaddr{len, family, port, addr}, len)
                sa = rd(a2, 16)
                if sa[0] != 16 or sa[1] != 2: raise OSError(errno.EAFNOSUPPORT, "sockaddr_in needs sin_len=16, sin_family=2")
                s = socks[a1]; s.connect((socket.inet_ntoa(sa[4:8]), struct.unpack(">H", sa[2:4])[0])); ok()
            elif n == 105:                                               # setsockopt(fd, level, opt, val, len)
                if a2 == 0xFFFF and a3 in (0x1005, 0x1006):
                    sec, usec = struct.unpack("<qi", rd(a4, 12))
                    socks[a1].setsockopt(socket.SOL_SOCKET, socket.SO_RCVTIMEO if a3 == 0x1006 else socket.SO_SNDTIMEO, struct.pack("ll", sec, usec))
                elif a2 == 0xFFFF and a3 == 0x1022: pass                 # SO_NOSIGPIPE
                else: raise OSError(errno.ENOPROTOOPT, "setsockopt")
                ok()
            elif n == 116:                                               # gettimeofday(&tv, tz, mach_time)
                t = time.time(); mu.mem_write(a1, struct.pack("<qi", int(t), int((t % 1) * 1e6)) + bytes(4)); ok()
            elif n == 133:                                               # sendto(fd, buf, len, flags, to, tolen)
                s = socks[a1]; data = rd(a2, a3)
                if a5:
                    sa = rd(a5, 16)
                    if sa[0] != 16 or sa[1] != 2: raise OSError(errno.EAFNOSUPPORT, "sockaddr_in")
                    ok(s.sendto(data, (socket.inet_ntoa(sa[4:8]), struct.unpack(">H", sa[2:4])[0])))
                else: ok(s.send(data))
            elif n == 29:                                                # recvfrom(fd, buf, len, flags, from, fromlen)
                try: data = socks[a1].recv(a3)
                except socket.timeout: raise OSError(errno.EAGAIN, "timed out")
                if data: mu.mem_write(a2, data)
                ok(len(data))
            elif n == 136: os.mkdir(cstr(a1), a2); ok()                  # mkdir
            elif n == 137: os.rmdir(cstr(a1)); ok()                      # rmdir
            elif n == 199: ok(os.lseek(a1, a2, a3))                      # lseek
            elif n == 197:                                               # mmap: anonymous memory only
                if not (a4 & 0x1000): raise OSError(errno.ENOSYS, "mmap of a file")
                ln = (a2 + 0xFFF) & ~0xFFF; addr = heap[0]; heap[0] += ln
                uc.mem_map(addr, ln); ok(addr)
            elif n == 336:                                               # proc_info(PROC_INFO_CALL_PIDINFO=2, pid, PROC_PIDPATHINFO=11, 0, buf, size)
                if a1 == 2 and a3 == 11 and not os.environ.get("EMU_NO_PROC_INFO"):
                    p = os.path.abspath(path).encode(); mu.mem_write(a5, p + b"\0"); ok(len(p))
                else: raise OSError(errno.EPERM, "proc_info")
            elif n == 338:                                               # stat64
                mu.mem_write(a2, pack_stat(os.stat(cstr(a1)))); ok()
            elif n == 344:                                               # getdirentries64(fd, buf, size, &basep)
                if a1 not in dirs: dirs[a1] = dirents(paths[a1])
                rest = dirs[a1]; out = b""
                while rest:
                    reclen = struct.unpack_from("<H", rest, 16)[0]
                    if len(out) + reclen > a3: break
                    out += rest[:reclen]; rest = rest[reclen:]
                dirs[a1] = rest
                if out: mu.mem_write(a2, out)
                ok(len(out))
            elif n == 500: mu.mem_write(a1, os.urandom(a2)); ok()        # getentropy
            else:
                sys.stderr.write("macos_host: unimplemented BSD system call %d\n" % n); status[0] = 98; uc.emu_stop()
        except OSError as e:
            err(e)
        except (KeyError, ValueError) as e:
            sys.stderr.write("macos_host: bad argument to system call %d: %r\n" % (n, e)); status[0] = 98; uc.emu_stop()

    mu.hook_add(UC_HOOK_INSN, on_syscall, None, 1, 0, UC_X86_INS_SYSCALL)
    try:
        mu.emu_start(b.entrypoint, 0)
    except UcError as e:
        sys.stderr.write("emulation error: %s\n" % e)
        return 99
    return status[0] if status[0] is not None else 97


if __name__ == "__main__":
    prog = sys.argv[1]
    env = [k + "=" + v for k, v in os.environ.items()]
    code = run(prog, [prog] + sys.argv[2:], env)
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(code)
