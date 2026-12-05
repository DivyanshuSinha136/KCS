/* harness_exe_win.c -- run a kcc-built Windows .exe on Linux, without wine.
 *
 * It is a miniature PE loader: maps the image at a base DIFFERENT from the preferred one (so the .reloc table is
 * really exercised), resolves the import table to msvcrt-compatible shims (compiled with the Win64 calling
 * convention, __attribute__((ms_abi))), and jumps to the file's real entry point exactly as the Windows loader
 * would (return-address slot on the stack, rsp = 8 mod 16). The program's exit code is this process's exit code.
 *
 *   gcc -O1 harness_exe_win.c -o harness_exe_win && ./harness_exe_win prog.exe [args...]
 */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>

#define MS __attribute__((ms_abi))

static int g_argc;
static char **g_argv;

static MS int sh_puts(const char *s) { return puts(s); }
static MS size_t sh_strlen(const char *s) { return strlen(s); }
static MS void sh_exit(int code) { fflush(stdout); exit(code); }
static MS long long sh_ticks(void) { return 123456; }
#include <sys/mman.h>
static MS void *sh_valloc(void *addr, size_t size, unsigned type, unsigned prot) { (void)addr; (void)type; (void)prot; void *p = mmap(0, size, PROT_READ | PROT_WRITE | PROT_EXEC, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); return p == MAP_FAILED ? 0 : p; }
static MS int sh_getmainargs(int *argc, char ***argv, char ***envp, int wild, void *si) {
    (void)wild; (void)si;
    static char *empty[] = { NULL };
    *argc = g_argc; *argv = g_argv; *envp = empty;
    return 0;
}
/* just enough printf for the tests: %d %i %u %ld %lld %x %s %c %% */
static MS int sh_printf(const char *fmt, ...) {
    __builtin_ms_va_list ap;
    __builtin_ms_va_start(ap, fmt);
    int n = 0;
    for (; *fmt; fmt++) {
        if (*fmt != '%') { putchar(*fmt); n++; continue; }
        fmt++;
        int longs = 0;
        while (*fmt == 'l') { longs++; fmt++; }
        char buf[32];
        switch (*fmt) {
        case 'd': case 'i': n += printf("%lld", longs ? __builtin_va_arg(ap, long long) : (long long)__builtin_va_arg(ap, int)); break;
        case 'u': n += printf("%llu", longs ? __builtin_va_arg(ap, unsigned long long) : (unsigned long long)__builtin_va_arg(ap, unsigned)); break;
        case 'x': n += printf("%llx", longs ? __builtin_va_arg(ap, unsigned long long) : (unsigned long long)__builtin_va_arg(ap, unsigned)); break;
        case 's': n += printf("%s", __builtin_va_arg(ap, char *)); break;
        case 'c': putchar(__builtin_va_arg(ap, int)); n++; break;
        case '%': putchar('%'); n++; break;
        default: snprintf(buf, sizeof buf, "<%%%c?>", *fmt); fputs(buf, stdout); n += (int)strlen(buf);
        }
    }
    __builtin_ms_va_end(ap);
    return n;
}

#include <fcntl.h>
#include <unistd.h>
static MS int sh_open(const char *path, int flags, int mode) {
    int f = 0;
    if ((flags & 3) == 1) f |= O_WRONLY;
    if (flags & 0x100) f |= O_CREAT;
    if (flags & 0x200) f |= O_TRUNC;
    return open(path, f, 0644);
}
static MS int sh_read(int fd, void *b, unsigned n) { return (int)read(fd, b, n); }
static MS int sh_write(int fd, const void *b, unsigned n) { return (int)write(fd, b, n); }
static MS int sh_close(int fd) { return close(fd); }
#include <sys/stat.h>
/* kernel32 / msvcrt file-system shims: GetFileAttributesA, CreateDirectoryA, _chdir, _getcwd (what `kcs init` / `kcs new` use) */
static MS unsigned sh_getattr(const char *path) {
    struct stat st;
    if (stat(path, &st) != 0) return 0xFFFFFFFFu;               /* INVALID_FILE_ATTRIBUTES */
    return S_ISDIR(st.st_mode) ? 0x10u : 0x80u;                 /* FILE_ATTRIBUTE_DIRECTORY / _NORMAL */
}
static MS int sh_mkdir(const char *path, void *sec) { (void)sec; return mkdir(path, 0755) == 0; }
static char g_exe[4096];
static MS unsigned sh_pid(void) { return (unsigned)getpid(); }
static MS unsigned sh_modname(void *h, char *buf, unsigned n) { (void)h; snprintf(buf, n, "%s", g_exe); return (unsigned)strlen(buf); }
static MS int sh_delfile(const char *p) { return unlink(p) == 0; }
static MS int sh_rmdir(const char *p) { return rmdir(p) == 0; }
static MS char *sh_getenv(const char *n) { return getenv(n); }
static MS long sh_osfh(int fd) { return fd; }
static MS long sh_stdh(int n) { return n == -10 ? 0 : n == -11 ? 1 : 2; }
static MS void sh_sleep(unsigned ms) { usleep(ms * 1000); }
static MS int sh_closeh(long h) { (void)h; return 1; }
#include <dirent.h>
#include <sys/wait.h>
#include <signal.h>
static MS long sh_findfirst(const char *pat, char *data) {          /* "<dir>/*" */
    char dir[4096]; snprintf(dir, sizeof dir, "%s", pat);
    size_t n = strlen(dir); if (n >= 2 && dir[n - 1] == '*') dir[n - 2] = 0;
    DIR *d = opendir(dir); if (!d) return -1;
    struct dirent *e = readdir(d); if (!e) { closedir(d); return -1; }
    memset(data, 0, 320); snprintf(data + 44, 260, "%s", e->d_name);
    return (long)d;
}
static MS int sh_findnext(long h, char *data) {
    struct dirent *e = readdir((DIR *)h); if (!e) return 0;
    memset(data, 0, 320); snprintf(data + 44, 260, "%s", e->d_name);
    return 1;
}
static MS int sh_findclose(long h) { return closedir((DIR *)h) == 0; }
static MS int sh_getattrex(const char *path, int level, unsigned char *d) {   /* WIN32_FILE_ATTRIBUTE_DATA */
    struct stat st; (void)level;
    if (stat(path, &st) != 0) return 0;
    memset(d, 0, 36);
    unsigned long long ft = ((unsigned long long)st.st_mtime + 11644473600ULL) * 10000000ULL;
    *(unsigned *)(d + 20) = (unsigned)ft; *(unsigned *)(d + 24) = (unsigned)(ft >> 32);
    *(unsigned *)(d + 32) = (unsigned)((unsigned long long)st.st_size >> 32); *(unsigned *)(d + 36) = (unsigned)st.st_size;
    return 1;
}
static int g_stat_pid[64], g_stat_val[64];
static MS int sh_createproc(const char *app, char *cmd, void *pa, void *ta, int inherit, unsigned flags, void *env, const char *cwd, unsigned char *si, unsigned char *pi) {
    (void)app; (void)pa; (void)ta; (void)inherit; (void)flags; (void)env; (void)cwd;
    char *av[64]; int n = 0; char *c = cmd;
    av[n++] = g_argv[-1] ? g_argv[-1] : (char *)"h_exe";
    int exe = 0;
    while (*c && n < 60) {                                  /* split like the Windows command line: spaces, "quotes", \" */
        while (*c == ' ') c++;
        if (!*c) break;
        char *w = c, *o = c; int q = 0;
        while (*c && (q || *c != ' ')) {
            if (*c == '"') { q = !q; c++; }
            else if (*c == '\\' && c[1] == '"') { *o++ = '"'; c += 2; }
            else *o++ = *c++;
        }
        if (*c) c++;
        *o = 0;
        if (n == 1) { for (char *t = w; *t; t++) if (*t == '\\') *t = '/'; exe = strlen(w) > 4 && !strcmp(w + strlen(w) - 4, ".exe"); }
        av[n++] = w;
    }
    av[n] = NULL;
    fflush(stdout); fflush(stderr);
    int pid = fork();
    if (pid < 0) return 0;
    if (pid == 0) {
        if (*(unsigned *)(si + 60) & 0x100) { dup2((int)*(long *)(si + 88), 1); dup2((int)*(long *)(si + 96), 2); }
        if (exe) execv("/proc/self/exe", av);
        else execvp(av[1], av + 1);
        _exit(127);
    }
    *(long *)pi = pid; *(long *)(pi + 8) = 0;
    return 1;
}
static MS unsigned sh_wait(long h, unsigned ms) {
    int st = 0, pid = (int)h;
    for (int i = 0; i < 64; i++) if (g_stat_pid[i] == pid) return 0;
    int r = waitpid(pid, &st, ms == 0 ? WNOHANG : 0);
    if (r != pid) return 0x102;
    int code = WIFEXITED(st) ? WEXITSTATUS(st) : 0xC0000005;
    for (int i = 0; i < 64; i++) if (!g_stat_pid[i]) { g_stat_pid[i] = pid; g_stat_val[i] = code; break; }
    return 0;
}
static MS int sh_exitcode(long h, unsigned *out) {
    for (int i = 0; i < 64; i++) if (g_stat_pid[i] == (int)h) { *out = (unsigned)g_stat_val[i]; return 1; }
    *out = 259; return 1;
}
static MS int sh_termproc(long h, unsigned code) { (void)code; return kill((int)h, SIGKILL) == 0; }

/* ---- what KTLS and the network layer import: kernel32 memory/time, bcrypt, ws2_32 (over BSD sockets), crypt32 (roots read from the PEM file KCS_TEST_ROOTS) ---- */
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/random.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <netdb.h>
#include <errno.h>
static MS int sh_vfree(void *a, unsigned long long n, unsigned t) { (void)a; (void)n; (void)t; return 1; }   /* the size is unknown here: leak */
static MS void *sh_curproc(void) { return (void *)-1; }
static MS int sh_bcrypt(void *alg, unsigned char *buf, unsigned n, unsigned flags) { (void)alg; (void)flags; return getrandom(buf, n, 0) == (ssize_t)n ? 0 : 1; }
static MS int sh_wsastartup(unsigned short v, void *d) { (void)v; memset(d, 0, 408); return 0; }
static MS long sh_socket(int af, int ty, int pr) { int s = socket(af, ty, pr); return s < 0 ? -1 : s; }
static MS int sh_connect(long s, void *sa, int len) { return connect((int)s, sa, len); }
static MS int sh_send(long s, const void *b, int n, int fl) { return (int)send((int)s, b, n, fl | MSG_NOSIGNAL); }
static MS int sh_recv(long s, void *b, int n, int fl) { return (int)recv((int)s, b, n, fl); }
static MS int sh_closesock(long s) { return close((int)s); }
static MS int sh_setsockopt(long s, int lvl, int opt, const void *v, int len) {
    if (lvl == 0xFFFF && (opt == 0x1006 || opt == 0x1005)) { unsigned ms = *(const unsigned *)v; struct timeval tv = { ms / 1000, (ms % 1000) * 1000 }; return setsockopt((int)s, SOL_SOCKET, opt == 0x1006 ? SO_RCVTIMEO : SO_SNDTIMEO, &tv, sizeof tv); }
    (void)len; return 0;
}
static MS void *sh_gethostbyname(const char *n) { return gethostbyname(n); }   /* hostent: h_addr_list sits at offset 24 on both ABIs */
static unsigned char *g_roots[256]; static unsigned g_root_len[256]; static int g_n_roots, g_root_pos;
static int b64v(int c) { if (c >= 'A' && c <= 'Z') return c - 'A'; if (c >= 'a' && c <= 'z') return c - 'a' + 26; if (c >= '0' && c <= '9') return c - '0' + 52; if (c == '+') return 62; if (c == '/') return 63; return -1; }
static void load_test_roots(void) {
    const char *path = getenv("KCS_TEST_ROOTS"); if (!path || g_n_roots) return;
    FILE *f = fopen(path, "r"); if (!f) return; char line[256]; unsigned char *cur = 0; unsigned n = 0, cap = 0;
    while (fgets(line, sizeof line, f)) {
        if (!strncmp(line, "-----BEGIN", 10)) { cur = malloc(cap = 8192); n = 0; }
        else if (!strncmp(line, "-----END", 8)) { if (cur && g_n_roots < 256) { g_roots[g_n_roots] = cur; g_root_len[g_n_roots++] = n; } cur = 0; }
        else if (cur) { unsigned acc = 0; int bits = 0; for (char *p = line; *p; p++) { int v = b64v(*p); if (v < 0) continue; acc = acc << 6 | v; bits += 6; if (bits >= 8) { bits -= 8; if (n < cap) cur[n++] = (acc >> bits) & 255; } } }
    }
    fclose(f);
}
static MS long sh_certopen(int prov, const char *name) { (void)prov; (void)name; load_test_roots(); g_root_pos = 0; return 1; }
static MS void *sh_certenum(long store, void *prev) {
    (void)store; (void)prev; if (g_root_pos >= g_n_roots) return 0;
    unsigned char *c = calloc(1, 64); *(unsigned char **)(c + 8) = g_roots[g_root_pos]; *(unsigned *)(c + 16) = g_root_len[g_root_pos]; g_root_pos++; return c;
}
static MS int sh_certclose(long store, unsigned fl) { (void)store; (void)fl; return 1; }
static MS int sh_chdir(const char *path) { return chdir(path); }
static MS char *sh_getcwd(char *buf, int n) { return getcwd(buf, (size_t)n); }
#include <time.h>
static MS void sh_filetime(unsigned long long *ft) { *ft = ((unsigned long long)time(NULL) + 11644473600ULL) * 10000000ULL; }
static MS void *sh_calloc(size_t n, size_t s) { return calloc(n, s); }

static void *shim_for(const char *name) {
    static const struct { const char *n; void *f; } tab[] = {
        { "puts", (void *)sh_puts }, { "printf", (void *)sh_printf }, { "exit", (void *)sh_exit }, { "_exit", (void *)sh_exit }, { "GetTickCount64", (void *)sh_ticks }, { "VirtualAlloc", (void *)sh_valloc },
        { "strlen", (void *)sh_strlen }, { "_open", (void *)sh_open }, { "_read", (void *)sh_read }, { "_write", (void *)sh_write },
        { "_close", (void *)sh_close }, { "calloc", (void *)sh_calloc }, { "GetSystemTimeAsFileTime", (void *)sh_filetime }, { "__getmainargs", (void *)sh_getmainargs },
        { "GetCurrentProcessId", (void *)sh_pid }, { "GetModuleFileNameA", (void *)sh_modname }, { "DeleteFileA", (void *)sh_delfile }, { "RemoveDirectoryA", (void *)sh_rmdir },
        { "getenv", (void *)sh_getenv }, { "_get_osfhandle", (void *)sh_osfh }, { "GetStdHandle", (void *)sh_stdh }, { "Sleep", (void *)sh_sleep }, { "CloseHandle", (void *)sh_closeh },
        { "FindFirstFileA", (void *)sh_findfirst }, { "FindNextFileA", (void *)sh_findnext }, { "FindClose", (void *)sh_findclose }, { "GetFileAttributesExA", (void *)sh_getattrex },
        { "CreateProcessA", (void *)sh_createproc }, { "WaitForSingleObject", (void *)sh_wait }, { "GetExitCodeProcess", (void *)sh_exitcode }, { "TerminateProcess", (void *)sh_termproc },
        { "VirtualFree", (void *)sh_vfree }, { "GetCurrentProcess", (void *)sh_curproc }, { "BCryptGenRandom", (void *)sh_bcrypt },
        { "WSAStartup", (void *)sh_wsastartup }, { "socket", (void *)sh_socket }, { "connect", (void *)sh_connect }, { "send", (void *)sh_send }, { "recv", (void *)sh_recv }, { "closesocket", (void *)sh_closesock }, { "setsockopt", (void *)sh_setsockopt }, { "gethostbyname", (void *)sh_gethostbyname },
        { "CertOpenSystemStoreA", (void *)sh_certopen }, { "CertEnumCertificatesInStore", (void *)sh_certenum }, { "CertCloseStore", (void *)sh_certclose },
        { "GetFileAttributesA", (void *)sh_getattr }, { "CreateDirectoryA", (void *)sh_mkdir }, { "_chdir", (void *)sh_chdir }, { "_getcwd", (void *)sh_getcwd },
    };
    for (unsigned i = 0; i < sizeof tab / sizeof tab[0]; i++) if (!strcmp(tab[i].n, name)) return tab[i].f;
    return NULL;
}

static uint16_t u16(const uint8_t *p) { uint16_t v; memcpy(&v, p, 2); return v; }
static uint32_t u32(const uint8_t *p) { uint32_t v; memcpy(&v, p, 4); return v; }
static uint64_t u64(const uint8_t *p) { uint64_t v; memcpy(&v, p, 8); return v; }
#define CHECK(c, msg) do { if (!(c)) { fprintf(stderr, "harness: %s\n", msg); return 99; } } while (0)

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: %s prog.exe [args]\n", argv[0]); return 2; }
    g_argc = argc - 1; g_argv = argv + 1; if (!realpath(argv[1], g_exe)) snprintf(g_exe, sizeof g_exe, "%s", argv[1]);
    FILE *f = fopen(argv[1], "rb");
    CHECK(f, "cannot open the .exe");
    fseek(f, 0, SEEK_END); long fsz = ftell(f); fseek(f, 0, SEEK_SET);
    uint8_t *file = malloc(fsz);
    CHECK(fread(file, 1, fsz, f) == (size_t)fsz, "short read");
    fclose(f);

    CHECK(file[0] == 'M' && file[1] == 'Z', "no MZ");
    const uint8_t *pe = file + u32(file + 0x3C);
    CHECK(!memcmp(pe, "PE\0\0", 4), "no PE signature");
    CHECK(u16(pe + 4) == 0x8664, "not x86-64");
    int nsec = u16(pe + 6);
    uint16_t chars = u16(pe + 22);
    CHECK((chars & 0x0002) && !(chars & 0x2000), "not an executable image (DLL flag set or EXECUTABLE_IMAGE missing)");
    const uint8_t *opt = pe + 24;
    CHECK(u16(opt) == 0x20B, "not PE32+");
    uint32_t entry = u32(opt + 16);
    uint64_t pref = u64(opt + 24);
    uint32_t image_size = u32(opt + 56), hdr_size = u32(opt + 60);
    const uint8_t *dd = opt + 112;                 /* data directories */
    const uint8_t *sec = opt + u16(pe + 20);

    uint64_t want = pref + 0x10000000;             /* deliberately not the preferred base */
    uint8_t *img = mmap((void *)want, image_size, PROT_READ | PROT_WRITE | PROT_EXEC,
                        MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
    CHECK(img != MAP_FAILED, "cannot map the image");
    memcpy(img, file, hdr_size);
    for (int i = 0; i < nsec; i++) {
        const uint8_t *s = sec + 40 * i;
        uint32_t rva = u32(s + 12), rawsz = u32(s + 16), raw = u32(s + 20);
        if (rawsz) memcpy(img + rva, file + raw, rawsz);
    }
    int64_t delta = (int64_t)((uint64_t)img - pref);

    /* base relocations */
    uint32_t rrva = u32(dd + 5 * 8), rsz = u32(dd + 5 * 8 + 4);
    int nrel = 0;
    for (uint32_t o = 0; o < rsz;) {
        uint32_t page = u32(img + rrva + o), blk = u32(img + rrva + o + 4);
        CHECK(blk >= 8, "bad reloc block");
        for (uint32_t e = 8; e < blk; e += 2) {
            uint16_t ent = u16(img + rrva + o + e);
            if ((ent >> 12) == 10) { uint64_t *p = (uint64_t *)(img + page + (ent & 0xFFF)); *p += delta; nrel++; }
            else CHECK((ent >> 12) == 0, "unsupported relocation type");
        }
        o += blk;
    }

    /* imports */
    uint32_t irva = u32(dd + 1 * 8);
    for (const uint8_t *d = img + irva; u32(d + 12); d += 20) {
        const char *dll = (const char *)img + u32(d + 12);
        uint64_t *ilt = (uint64_t *)(img + (u32(d) ? u32(d) : u32(d + 16)));
        uint64_t *iat = (uint64_t *)(img + u32(d + 16));
        for (; *ilt; ilt++, iat++) {
            CHECK(!(*ilt >> 63), "import by ordinal not supported by the harness");
            const char *name = (const char *)img + (*ilt & 0x7FFFFFFF) + 2;
            void *fn = shim_for(name);
            if (!fn) { fprintf(stderr, "harness: no shim for %s!%s\n", dll, name); return 99; }
            *iat = (uint64_t)fn;
        }
    }
    fprintf(stderr, "harness: image at %p (preferred %#llx), %d base relocations applied\n", (void *)img, (unsigned long long)pref, nrel);

    ((MS void (*)(void))(img + entry))();          /* never returns: the stub ends in exit() */
    fprintf(stderr, "harness: entry point returned\n");
    return 98;
}
