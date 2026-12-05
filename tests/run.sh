#!/bin/sh
# KCC regression suite. usage: sh tests/run.sh   (uses bin/kcs; set KCS=path to test another build)
here="$(cd "$(dirname "$0")" && pwd)"
kcs="${KCS:-$here/../bin/kcs}"
tmp="$(mktemp -d)"; fail=0
kcs_exe="${KCS_EXE:-$here/../bin/kcs.exe}"
ok()   { echo "  ok    $1"; }
bad()  { echo "  FAIL  $1"; fail=1; }
echo "kcs tests ($kcs)"
# 1. language features: output must match the stage-0 (kcc) build byte for byte
"$kcs" "$here/features.kc" -o "$tmp/f" && "$tmp/f" a b > "$tmp/f.out"
cmp -s "$tmp/f.out" "$here/features.expected" && ok "features (executable)" || bad "features (executable)"
# 2. string-initialised arrays
"$kcs" "$here/strarr.kc" -o "$tmp/s" && "$tmp/s"; [ $? -eq 220 ] && ok "string-initialised arrays" || bad "string-initialised arrays"
# 3. relocatable object linked by gcc and called from C
"$kcs" "$here/lib.kc" --obj -o "$tmp/lib.o" && gcc "$here/lib_main.c" "$tmp/lib.o" -o "$tmp/libt" -no-pie 2>/dev/null \
  && "$tmp/libt" | grep -q "^16 285 .* 7 7 .* from kcs 2" && ok "object file linked with gcc" || bad "object file linked with gcc"
# 4. shared library loaded with dlopen
"$kcs" "$here/lib.kc" --so -o "$tmp/liblib.so" && gcc "$here/so_main.c" -o "$tmp/sot" -ldl 2>/dev/null \
  && "$tmp/sot" "$tmp/liblib.so" | grep -q "add=16 slen=7 counter=5 msg=from kcs many=285" && ok "shared library (dlopen)" || bad "shared library (dlopen)"
# 5. flat binary
"$kcs" "$here/kernel.kc" --flat --base 0x10000 --stack 0x90000 -o "$tmp/k.bin" && [ "$(head -c1 "$tmp/k.bin" | xxd -p)" = "fa" ] && ok "flat binary" || bad "flat binary"
# 6. diagnostics
printf 'fn main() -> int { return x; }\n' > "$tmp/e.kc"
"$kcs" "$tmp/e.kc" -o "$tmp/e" 2>&1 | grep -q "e.kc:1:27: error: undefined name" && ok "diagnostics carry file:line:col" || bad "diagnostics"
# 7. self-hosting: kcs compiles itself reproducibly
"$kcs" "$here/../src/main.kc" -o "$tmp/k2" && "$tmp/k2" "$here/../src/main.kc" -o "$tmp/k3" && cmp -s "$tmp/k2" "$tmp/k3" && ok "kcs compiles kcs (fixed point)" || bad "self-compilation"
# 8. Windows PE: .exe and .dll run in miniature PE loaders (relocated to a non-preferred base, imports bound to msvcrt shims)
if gcc "$here/harness_exe_win.c" -o "$tmp/h_exe" 2>/dev/null && gcc "$here/harness_dll_win.c" -o "$tmp/h_dll" 2>/dev/null; then
  "$kcs" "$here/windows.kc" -o "$tmp/w.exe" && "$tmp/h_exe" "$tmp/w.exe" one two 2>/dev/null | grep -q "six=91 tab=9 argc=3"; [ $? -eq 0 ] && "$tmp/h_exe" "$tmp/w.exe" x >/dev/null 2>&1; [ $? -eq 37 ] && ok "Windows .exe (PE32+)" || bad "Windows .exe (PE32+)"
  "$kcs" "$here/lib.kc" --dll -o "$tmp/l.dll" && "$tmp/h_dll" "$tmp/l.dll" 2>/dev/null | grep -q "add=16 many=285 slen=7 counter=5 msg=from kcs table1=2" && ok "Windows .dll (exports, imports, relocations)" || bad "Windows .dll"
else echo "  skip  Windows tests (gcc needed for the loader harnesses)"; fi
# 10. language additions: structs by value, methods, defer/match, function pointers, generics, namespaces, preprocessor, try/throw, floats
expect() { # name file expected-exit [flags...]
  n="$1"; f="$2"; want="$3"; shift 3
  "$kcs" "$f" "$@" -o "$tmp/x" 2>"$tmp/err" && "$tmp/x" >/dev/null 2>&1; got=$?
  [ "$got" -eq "$want" ] && ok "$n" || { bad "$n (exit $got, expected $want; $(head -c 150 "$tmp/err"))"; }
}
expect "struct values (literals, by-value parameters and results)" "$here/structs.kc" 20
expect "impl methods" "$here/impl.kc" 143
expect "defer and match" "$here/defer_match.kc" 97
expect "function pointers and lambdas" "$here/fnptr.kc" 130
expect "generic functions" "$here/generics.kc" 115
expect "namespaced imports" "$here/ns/main.kc" 69
expect "preprocessor" "$here/pp.kc" 105 -DUSER=9
expect "try / catch / throw" "$here/try.kc" 92
"$kcs" "$here/floats.kc" --obj -o "$tmp/fl.o" && gcc -no-pie "$tmp/fl.o" -o "$tmp/flt" -lm 2>/dev/null && "$tmp/flt"; [ $? -eq 70 ] && ok "floating point (SysV ABI, libm, varargs, NaN, f32)" || bad "floating point"
if [ -x "$tmp/h_exe" ]; then
  "$kcs" "$here/floats_pure.kc" --win -o "$tmp/f.exe" && "$tmp/h_exe" "$tmp/f.exe" >/dev/null 2>&1; [ $? -eq 95 ] && ok "floating point (Win64 ABI)" || bad "floating point (Win64 ABI)"
fi
# 12. command line: GCC-style options and diagnostics
cli="$here/cli"
out="$("$kcs" --version)"; echo "$out" | grep -q "kcs (KingCobra Compiler Suite)" && ok "--version" || bad "--version"
"$kcs" --help | grep -q -- "-Werror" && ok "--help" || bad "--help"
[ "$("$kcs" -dumpmachine)" = "x86_64-linux-gnu" ] && [ "$("$kcs" --target=windows -dumpmachine)" = "x86_64-w64-mingw32" ] && ok "-dumpmachine / --target" || bad "-dumpmachine"
printf 'fn main() -> int {\n    let y = 1 +;\n    return y;\n}\n' > "$tmp/e.kc"
"$kcs" "$tmp/e.kc" -o "$tmp/e" 2>"$tmp/e.err"; [ $? -eq 1 ] && grep -q "e.kc:2:16: error: expected an expression" "$tmp/e.err" && grep -q "let y = 1 +;" "$tmp/e.err" && grep -q "^ *| *\^" "$tmp/e.err" && ok "diagnostic with source line and caret" || bad "diagnostic with source line and caret"
"$kcs" "$tmp/e.kc" -fdiagnostics-color=always -o "$tmp/e" 2>&1 | grep -q "$(printf '\033')\[1;31merror" && ok "colored diagnostics" || bad "colored diagnostics"
"$kcs" --shred x.kc 2>&1 | grep -q "did you mean '--shared'" && ok "unknown option suggestion" || bad "unknown option suggestion"
"$kcs" "$cli/warn.kc" -Wall -Wextra -Wshadow -o "$tmp/w" 2>"$tmp/w.err"; [ $? -eq 0 ] && [ "$(grep -c warning "$tmp/w.err")" -eq 5 ] && ok "-Wall -Wextra -Wshadow (5 warnings)" || bad "warnings ($(grep -c warning "$tmp/w.err"))"
rm -f "$tmp/w2"; "$kcs" "$cli/warn.kc" -Wall -Werror -o "$tmp/w2" 2>/dev/null; [ $? -eq 1 ] && [ ! -e "$tmp/w2" ] && ok "-Werror writes nothing" || bad "-Werror"
"$kcs" "$cli/warn.kc" -Wall -w -o "$tmp/w3" 2>&1 | grep -q warning && bad "-w" || ok "-w silences warnings"
"$kcs" "$cli/imports.kc" -o "$tmp/i0" 2>/dev/null; [ $? -eq 1 ] && ok "missing import is an error" || bad "missing import"
"$kcs" "$cli/imports.kc" -I "$cli/inc" -o "$tmp/i1" && "$tmp/i1"; [ $? -eq 24 ] && "$kcs" "$cli/imports.kc" -I"$cli/inc" -DFAST -o "$tmp/i2" && "$tmp/i2"; [ $? -eq 14 ] && ok "-I and -D" || bad "-I / -D"
"$kcs" "$cli/imports.kc" -I "$cli/inc" -E | grep -q "fn mode ( ) -> int { return 2 ; }" && ok "-E" || bad "-E"
"$kcs" "$cli/imports.kc" -I "$cli/inc" -M -o prog | tr -d '\\\n' | grep -q "^prog: .*imports.kc .*inc.kc" && ok "-M" || bad "-M"
(cd "$tmp" && "$kcs" "$cli/imports.kc" -I "$cli/inc" -MD -MP -o dep_prog && grep -q "^dep_prog:" dep_prog.d && grep -q "inc.kc:$" dep_prog.d) && ok "-MD -MP" || bad "-MD -MP"
rm -f "$tmp/so1"; "$kcs" "$cli/imports.kc" -I "$cli/inc" -fsyntax-only -o "$tmp/so1"; [ $? -eq 0 ] && [ ! -e "$tmp/so1" ] && ok "-fsyntax-only" || bad "-fsyntax-only"
(cd "$tmp" && "$kcs" "$cli/imports.kc" -I "$cli/inc" -c && [ -f imports.o ]) && ok "-c names the object after the input" || bad "-c default name"
"$kcs" "$here/features.kc" -O0 -o "$tmp/f0" && "$kcs" "$here/features.kc" -O2 -o "$tmp/f2" && "$tmp/f0" a b > "$tmp/o0" && "$tmp/f2" a b > "$tmp/o2" && cmp -s "$tmp/o0" "$tmp/o2" && [ "$(wc -c < "$tmp/f0")" -gt "$(wc -c < "$tmp/f2")" ] && ok "-O0 and -O2 behave the same; -O0 is larger" || bad "-O0 / -O2"
if command -v nm >/dev/null; then "$kcs" "$here/features.kc" -g -o "$tmp/fg" && nm "$tmp/fg" | grep -q " T fib" && "$tmp/fg" a b | cmp -s - "$tmp/o2" && ok "-g symbol table (nm)" || bad "-g"; fi
printf -- '-O0\n-o "%s/multi out"\n' "$tmp" > "$tmp/rsp.txt"; printf 'fn two() -> int { return 2; }\n' > "$tmp/b.kc"; printf 'fn main() -> int { return two() + 40; }\n' > "$tmp/a.kc"
"$kcs" @"$tmp/rsp.txt" "$tmp/a.kc" "$tmp/b.kc" && "$tmp/multi out"; [ $? -eq 42 ] && ok "response file and several inputs" || bad "response file / several inputs"
"$kcs" "$here/features.kc" --target=windows -c -o "$tmp/x.obj" 2>&1 | grep -q "only produced for the Linux target" && ok "-c rejected for non-ELF targets" || bad "-c on windows"
if command -v readelf >/dev/null; then "$kcs" "$here/lib.kc" -shared -lm -o "$tmp/libm_dep.so" && readelf -d "$tmp/libm_dep.so" | grep -q "libm.so.6" && ok "-lm adds a dependency" || bad "-lm"; fi
# 9. Mach-O (validated structurally with LIEF; macOS itself is not available here)
if python3 -c "import lief" 2>/dev/null; then
  "$kcs" "$here/features.kc" --macho -o "$tmp/m1" && python3 "$here/check_macho.py" static "$tmp/m1" >/dev/null && ok "Mach-O static executable" || bad "Mach-O static executable"
  "$kcs" "$here/macho_imp.kc" --macho -o "$tmp/m2" && python3 "$here/check_macho.py" dynamic "$tmp/m2" >/dev/null && ok "Mach-O executable against libSystem" || bad "Mach-O dynamic executable"
  "$kcs" "$here/lib.kc" --dylib -o "$tmp/l.dylib" && python3 "$here/check_macho.py" dylib "$tmp/l.dylib" >/dev/null && ok "Mach-O dylib (exports, binds, rebases)" || bad "Mach-O dylib"
else echo "  skip  Mach-O tests (python3 + lief needed)"; fi
# 11. the Windows-native compiler (bin/kcs.exe) run in the PE loader: it must compile like the Linux one, and rebuild itself
if [ -x "$tmp/h_exe" ] && [ -f "$here/../bin/kcs.exe" ]; then
  cp "$here/features.kc" "$tmp/wf.kc"
  "$tmp/h_exe" "$here/../bin/kcs.exe" "$tmp/wf.kc" --target=linux -o "$tmp/wf_exe" >/dev/null 2>&1 && "$kcs" "$tmp/wf.kc" -o "$tmp/wf_lin" && cmp -s "$tmp/wf_exe" "$tmp/wf_lin" && ok "kcs.exe compiles like kcs (byte-identical output)" || bad "kcs.exe compile"
  "$tmp/h_exe" "$here/../bin/kcs.exe" "$here/../src/main.kc" --target=windows -o "$tmp/self.exe" >/dev/null 2>&1 && cmp -s "$tmp/self.exe" "$here/../bin/kcs.exe" && ok "kcs.exe rebuilds itself (identical)" || bad "kcs.exe self-rebuild"
fi
# 13. language additions of kcs 2.1: function-like macros, goto, defaults, ??, static locals, for-in, comma lists
expect "function-like macros (#x, a##b, __VA_ARGS__, continuation lines)" "$here/macros.kc" 135
expect "goto, labels, labeled break and continue" "$here/goto.kc" 139
expect "default arguments" "$here/defaults.kc" 3
expect "??, unsafe, static locals, for-in over arrays and strings, comma lists" "$here/lang2.kc" 0
expect "closures, ...rest, slices, destructuring, generic structs" "$here/lang3.kc" 0
if [ -x "$tmp/h_exe3" ] || gcc "$here/harness_exe_win.c" -o "$tmp/h_exe3" 2>/dev/null; then
  "$kcs" "$here/lang3.kc" --target=windows -o "$tmp/l3.exe" && "$tmp/h_exe3" "$tmp/l3.exe" >/dev/null 2>&1 && ok "closures, ...rest, slices, destructuring, generic structs on Windows" || bad "lang3 on Windows"
fi
# 14. the built-in functions (builtins.kc): print / str / len / typeof / int / float / assert / alloc / f-strings
"$kcs" "$here/bi_main.kc" -Wall -Wextra -Wshadow -Werror -o "$tmp/bi" && "$tmp/bi" > "$tmp/bi.out" 2>&1; cmp -s "$tmp/bi.out" "$here/bi_main.expected" && ok "built-ins and f-strings (output matches the interpreter's formatting)" || bad "built-ins and f-strings"
"$kcs" "$here/bi_main.kc" -O0 -o "$tmp/bi0" && "$tmp/bi0" 2>&1 | cmp -s - "$here/bi_main.expected" && ok "built-ins at -O0" || bad "built-ins at -O0"
expect "a program's own functions replace the built-in ones" "$here/bi_override.kc" 30
expect "import \"builtins.kc\"" "$here/bi_import.kc" 4
"$kcs" "$here/bi_main.kc" -ffreestanding -o "$tmp/bx" 2>&1 | grep -q "needs the runtime" && ok "-ffreestanding refuses the built-ins with a hint" || bad "-ffreestanding"
# 14b. the C/B standard library of the interpreter (printf, strings, ctype, math, qsort ...): same output as the interpreter
"$kcs" "$here/bi_clib.kc" -o "$tmp/cl" && "$tmp/cl" 2>&1 | cmp -s - "$here/bi_clib.expected" && ok "clib built-ins (output identical to the interpreter's)" || bad "clib built-ins"
"$kcs" "$here/bi_printf.kc" -o "$tmp/pf" && "$tmp/pf" 2>&1 | cmp -s - "$here/bi_printf.expected" && ok "printf: 1700 integer/float conversions identical to C" || bad "printf conversions"
"$kcs" "$here/bi_math.kc" -o "$tmp/ma" && "$tmp/ma" >/dev/null 2>&1 && ok "math: sin cos tan exp log pow atan2 ... within 2 ulp of libm" || bad "math"
"$kcs" "$here/bi_mem.kc" -o "$tmp/me" && "$tmp/me" 2>&1 | grep -q "mem ok" && ok "alloc bookkeeping: is_freed, quarantine, mem_stats, mem_report" || bad "memory API"
printf 'fn main() -> int { let p = alloc(8); free(p); free(p); return 0; }\n' > "$tmp/df.kc"; "$kcs" "$tmp/df.kc" -o "$tmp/df" && "$tmp/df" 2>&1 | grep -q "double free" && ok "double free is detected" || bad "double free"
printf 'fn main() -> int { println(1); return 0; }\n' > "$tmp/h.kc"; "$kcs" "$tmp/h.kc" -o "$tmp/h" && [ "$(wc -c < "$tmp/h")" -lt 12288 ] && ok "only the built-ins in use are linked (hello: $(wc -c < "$tmp/h") bytes)" || bad "built-ins are not pruned"
printf 'fn shout(n: int) -> int { println("n =", n); return n * 2; }\n' > "$tmp/bl.kc"
"$kcs" "$tmp/bl.kc" --obj -o "$tmp/bl.o" && printf 'extern long shout(long); int main(void){ return (int)shout(21); }\n' > "$tmp/bm.c" && gcc "$tmp/bm.c" "$tmp/bl.o" -o "$tmp/blt" -no-pie 2>/dev/null && "$tmp/blt" | grep -q "n = 21" && ok "built-ins inside a linked object file" || bad "built-ins in an object file"
if [ -n "$h_exe_ok" ] || gcc "$here/harness_exe_win.c" -o "$tmp/h_exe2" 2>/dev/null; then
  hx="${h_exe:-$tmp/h_exe2}"; [ -x "$hx" ] || hx="$tmp/h_exe2"
  "$kcs" "$here/bi_main.kc" --target=windows -o "$tmp/bi.exe" && "$hx" "$tmp/bi.exe" 2>/dev/null | cmp -s - "$here/bi_main.expected" && ok "built-ins on Windows (same output)" || bad "built-ins on Windows"
  for w in bi_clib bi_printf; do "$kcs" "$here/$w.kc" --target=windows -o "$tmp/$w.exe" && "$hx" "$tmp/$w.exe" 2>/dev/null | cmp -s - "$here/$w.expected" && ok "$w on Windows (identical output)" || bad "$w on Windows"; done
fi
# 15. builtins.kc is compiled into kcs from src/builtins_src.kc: keep the two in sync
cp "$here/../src/builtins_src.kc" "$tmp/embed.before"; sh "$here/../contrib/embed-builtins.sh" 2>/dev/null; cmp -s "$tmp/embed.before" "$here/../src/builtins_src.kc" && ok "src/builtins_src.kc is up to date" || bad "src/builtins_src.kc is stale (run contrib/embed-builtins.sh and bootstrap)"
# 8b. -O1 (the new optimizer): same behaviour as -O0, plus its own fixed point
for t in o1_vec o1_vec2 o1_licm o1_fold o1_cmov o1_try o1_tce o1_misc o1_avx o1_sel o1_tensor; do
  "$kcs" "$here/$t.kc" -O0 -o "$tmp/q0" && "$kcs" "$here/$t.kc" -O1 -o "$tmp/q1" && "$tmp/q0" > "$tmp/q0.out"; "$tmp/q1" > "$tmp/q1.out"; cmp -s "$tmp/q0.out" "$tmp/q1.out" && ok "-O1 matches -O0 ($t)" || bad "-O1 $t"
done
if grep -qw avx2 /proc/cpuinfo 2>/dev/null; then
  for t in o1_vec o1_vec2 o1_avx o1_sel o1_tensor; do
    "$kcs" "$here/$t.kc" -O0 -o "$tmp/q0" && "$kcs" "$here/$t.kc" -O1 -mavx2 -o "$tmp/q1" && "$tmp/q0" > "$tmp/q0.out"; "$tmp/q1" > "$tmp/q1.out"; cmp -s "$tmp/q0.out" "$tmp/q1.out" && ok "-O1 -mavx2 matches -O0 ($t)" || bad "-O1 -mavx2 $t"
  done
  "$kcs" "$here/../src/main.kc" -O1 -mavx2 -o "$tmp/k_av" && "$tmp/k_av" "$here/../src/main.kc" -o "$tmp/k_av2" && "$kcs" "$here/../src/main.kc" -o "$tmp/k_ref3" && cmp -s "$tmp/k_av2" "$tmp/k_ref3" && ok "-O1 -mavx2-built compiler emits identical default output" || bad "-O1 -mavx2 compiler output"
fi
"$kcs" "$here/o1_fma.kc" -O1 -mfma -o "$tmp/qf" && "$tmp/qf" >/dev/null && ok "-O1 -mfma runs" || bad "-O1 -mfma"
"$kcs" "$here/../src/main.kc" -O1 -o "$tmp/k_o1" && "$tmp/k_o1" "$here/../src/main.kc" -O1 -o "$tmp/k_o1b" && cmp -s "$tmp/k_o1" "$tmp/k_o1b" && ok "-O1 compiler reproduces itself" || bad "-O1 self-compile"
"$kcs" "$here/../src/main.kc" -o "$tmp/k_ref" && "$tmp/k_o1" "$here/../src/main.kc" -o "$tmp/k_ref2" && cmp -s "$tmp/k_ref" "$tmp/k_ref2" && ok "-O1-built compiler emits identical default output" || bad "-O1 compiler output"
# 16. RISC-V (RV32IM / RV64IM): programs run in tests/rv/rvemu.py (a small emulator: UART, timer interrupt, Linux ecalls)
if command -v python3 >/dev/null 2>&1; then
  emu="python3 $here/rv/rvemu.py"; rv="$here/rv"
  rvx() { # name file expected-exit target xlen [flags]
    n="$1"; f="$2"; want="$3"; t="$4"; xl="$5"; shift 5; lin=""; [ "$t" = riscv64 ] && lin="--linux"
    "$kcs" "$f" --target=$t "$@" -o "$tmp/r.bin" 2>/dev/null && $emu --xlen $xl $lin "$tmp/r.bin" >/dev/null 2>&1; got=$?
    [ "$got" -eq "$want" ] && ok "$n ($t)" || bad "$n ($t, exit $got, expected $want)"
  }
  for t in riscv32:32 riscv64:64 riscv64-elf:64; do
    tg="${t%:*}"; xl="${t#*:}"
    rvx "RISC-V structs" "$here/structs.kc" 20 $tg $xl
    rvx "RISC-V impl methods" "$here/impl.kc" 143 $tg $xl
    rvx "RISC-V defer/match" "$here/defer_match.kc" 97 $tg $xl
    rvx "RISC-V function pointers" "$here/fnptr.kc" 130 $tg $xl
    rvx "RISC-V generics" "$here/generics.kc" 115 $tg $xl
    rvx "RISC-V namespaces" "$here/ns/main.kc" 69 $tg $xl
  done
  "$kcs" "$rv/mcu.kc" --target=riscv32 -march=rv32ima -o "$tmp/m32.bin" && $emu --xlen 32 --timer 50 "$tmp/m32.bin" | cmp -s - "$rv/mcu32.expected" && ok "RISC-V mcu test (rv32, flat)" || bad "RISC-V mcu test (rv32)"
  "$kcs" "$rv/mcu.kc" --target=riscv64-elf -o "$tmp/m64.elf" && $emu --xlen 64 --timer 50 "$tmp/m64.elf" | cmp -s - "$rv/mcu64.expected" && ok "RISC-V mcu test (rv64, ELF)" || bad "RISC-V mcu test (rv64)"
  for fmt in bin hex elf; do
    "$kcs" "$rv/mcu.kc" --target=riscv32 -march=rv32ima --base 0x08000000 --ram 0x20000000 --ram-size 0x10000 -o "$tmp/sp.$fmt" && $emu --xlen 32 --base 0x08000000 --timer 50 "$tmp/sp.$fmt" | cmp -s - "$rv/mcu32.expected" && ok "RISC-V ROM/RAM split ($fmt)" || bad "RISC-V ROM/RAM split ($fmt)"
  done
  rvx "RISC-V try/catch" "$here/try.kc" 92 riscv32 32
  rvx "RISC-V try/catch" "$here/try.kc" 92 riscv64 64
  rvx "RISC-V try/catch" "$here/try.kc" 92 riscv64-elf 64
  "$kcs" "$rv/fp.kc" --target=riscv64-elf -march=rv64imafd -o "$tmp/fp64.bin" && $emu --xlen 64 "$tmp/fp64.bin" | cmp -s - "$rv/fp.expected" && ok "RISC-V floating point (rv64, double)" || bad "RISC-V floating point (rv64)"
  "$kcs" "$rv/fp.kc" --target=riscv32 -march=rv32imf -o "$tmp/fp32.bin" && $emu --xlen 32 "$tmp/fp32.bin" | cmp -s - "$rv/fp.expected" && ok "RISC-V floating point (rv32, single)" || bad "RISC-V floating point (rv32)"
  "$kcs" "$rv/builtins.kc" -o "$tmp/bi_x" && "$tmp/bi_x" > "$tmp/bi_x.out"
  "$kcs" "$rv/builtins.kc" --target=riscv64 -o "$tmp/bi_l" && $emu --xlen 64 --linux "$tmp/bi_l" | cmp -s - "$tmp/bi_x.out" && ok "RISC-V built-ins on Linux (output identical to x86-64)" || bad "RISC-V built-ins on Linux"
  "$kcs" "$rv/builtins.kc" --target=riscv64-elf -march=rv64imafd -DKCS_EXIT=0x100000 -o "$tmp/bi_b.bin" && $emu --xlen 64 "$tmp/bi_b.bin" | cmp -s - "$tmp/bi_x.out" && ok "RISC-V built-ins on bare metal (UART + static heap)" || bad "RISC-V built-ins on bare metal"
  # AArch64 (Raspberry Pi class): the same checks on the A64 back end
  ea="python3 $here/rv/rvemu.py --arch aarch64"
  for t in aarch64 aarch64-elf; do
    lin=""; bs="--base 0x40000000"; [ "$t" = aarch64 ] && { lin="--linux"; bs=""; }
    for spec in "structs 20" "impl 143" "defer_match 97" "fnptr 130" "generics 115" "try 92"; do
      set -- $spec
      "$kcs" "$here/$1.kc" --target=$t -o "$tmp/a.bin" 2>/dev/null && $ea $lin $bs "$tmp/a.bin" >/dev/null 2>&1; got=$?
      [ "$got" -eq "$2" ] && ok "AArch64 $1 ($t)" || bad "AArch64 $1 ($t, exit $got, expected $2)"
    done
  done
  "$kcs" "$rv/a64.kc" --target=aarch64-elf -o "$tmp/a64.bin" && $ea --base 0x40000000 --timer 50 "$tmp/a64.bin" | cmp -s - "$rv/a64.expected" && ok "AArch64 mcu test (flat, atomics, floats, interrupt)" || bad "AArch64 mcu test"
  for fmt in bin hex elf; do
    "$kcs" "$rv/a64.kc" --target=aarch64-elf --base 0x40000000 --ram 0x50000000 --ram-size 0x10000 -o "$tmp/a64s.$fmt" && $ea --base 0x40000000 --timer 50 "$tmp/a64s.$fmt" | cmp -s - "$rv/a64.expected" && ok "AArch64 ROM/RAM split ($fmt)" || bad "AArch64 ROM/RAM split ($fmt)"
  done
  "$kcs" "$rv/builtins.kc" --target=aarch64 -o "$tmp/a64l" && $ea --linux "$tmp/a64l" | cmp -s - "$tmp/bi_x.out" && ok "AArch64 built-ins on Linux (output identical to x86-64)" || bad "AArch64 built-ins on Linux"
  "$kcs" "$rv/builtins.kc" --target=aarch64-elf -DKCS_EXIT=0x100000 -o "$tmp/a64b.bin" && $ea --base 0x40000000 "$tmp/a64b.bin" | cmp -s - "$tmp/bi_x.out" && ok "AArch64 built-ins on bare metal (PL011 + static heap)" || bad "AArch64 built-ins on bare metal"
  "$kcs" "$rv/helpers.kc" --target=riscv32 -march=rv32ima -I "$here/../lib" -o "$tmp/h32.bin" && $emu --xlen 32 "$tmp/h32.bin" | cmp -s - "$rv/helpers.expected" && ok "RISC-V helper library lib/rv.kc + lib/mcu.kc (rv32: CLINT timer irq, crc, ring, fixed point, ...)" || bad "RISC-V helper library (rv32)"
  "$kcs" "$rv/helpers.kc" --target=riscv64-elf -march=rv64ima -I "$here/../lib" -o "$tmp/h64.bin" && $emu --xlen 64 "$tmp/h64.bin" | cmp -s - "$rv/helpers.expected" && ok "RISC-V helper library (rv64: same output)" || bad "RISC-V helper library (rv64)"
  # peripheral drivers (lib/i2c.kc spi.kc uart.kc can.kc usb.kc) against the simulated devices of tests/rv/periph.py: same output on three back ends
  for t in i2c spi can suart uart usb; do
    for tg in riscv32:32 riscv64-elf:64 aarch64-elf:a64; do
      tgt="${tg%:*}"; xl="${tg#*:}"; opts="--xlen $xl"; [ "$xl" = a64 ] && opts="--arch aarch64 --base 0x40000000"
      "$kcs" "$rv/t_$t.kc" --target=$tgt -I "$here/../lib" -o "$tmp/p.bin" 2>/dev/null && $emu $opts "$tmp/p.bin" 2>/dev/null | cmp -s - "$rv/t_$t.expected" && ok "driver $t ($tgt)" || bad "driver $t ($tgt)"
    done
  done
  printf 'fn main() -> int { let x: float = 1.5; return 0; }\n' > "$tmp/fl.kc"
  "$kcs" "$tmp/fl.kc" --target=riscv32 -o "$tmp/fl.bin" 2>&1 | grep -q "needs the F extension" && ok "RISC-V: floats without -march=...f give a message" || bad "RISC-V float message"
else echo "  skip  RISC-V tests (python3 needed)"; fi
# 13. the command layer (kcs 2.4): subcommands, project file, cache, test runner, error codes, suggestions
w="$tmp/proj"; mkdir -p "$w"; here_cwd="$(pwd)"
export KCS_CACHE_DIR="$tmp/cache"
printf 'fn main() -> int {\n    var count = 1;\n    return cuont;\n}\n' > "$tmp/sg.kc"
"$kcs" "$tmp/sg.kc" -o "$tmp/sg" 2>"$tmp/sg.err"; grep -q "undefined name 'cuont' \[KC0201\]" "$tmp/sg.err" && grep -q "did you mean 'count'" "$tmp/sg.err" && ok "error codes and name suggestions" || bad "error codes and name suggestions"
"$kcs" "$tmp/sg.kc" -o "$tmp/sg" -fdiagnostics-format=json 2>&1 | grep -q '"code":"KC0201".*"suggestion":"count"' && ok "JSON diagnostics" || bad "JSON diagnostics"
"$kcs" "$tmp/sg.kc" -o "$tmp/sg" -fno-diagnostics-hints 2>&1 | grep -q "= help" && bad "-fno-diagnostics-hints" || ok "-fno-diagnostics-hints"
"$kcs" explain KC0201 | grep -q "Example that triggers it" && "$kcs" --explain 201 | grep -q "^KC0201:" && ok "kcs explain" || bad "kcs explain"
"$kcs" explain KC9999 >/dev/null 2>&1; [ $? -eq 1 ] && ok "kcs explain (unknown code)" || bad "kcs explain unknown"
"$kcs" biuld 2>&1 | grep -q "did you mean 'build'" && ok "command typo suggestion" || bad "command typo suggestion"
"$kcs" targets | grep -q "riscv32" && "$kcs" help project | grep -q "profile.release" && ok "kcs targets / help" || bad "kcs targets / help"
for sh in bash zsh fish; do "$kcs" completions $sh | grep -q "build" || bad "completions $sh"; done; "$kcs" completions bash | bash -n && ok "shell completions (generated)" || bad "completions bash syntax"
"$kcs" doctor | grep -q "kcs 2\." && ok "kcs doctor" || bad "kcs doctor"
( cd "$w" && "$kcs" init demo >/dev/null && [ -f kcs.toml ] && [ -f src/main.kc ] && [ -f tests/smoke.kc ] ) && ok "kcs init" || bad "kcs init"
( cd "$w" && "$kcs" build 2>"$tmp/b.err" && [ -x build/debug/demo ] && grep -q "Compiling demo v0.1.0" "$tmp/b.err" && grep -q "Finished build/debug/demo" "$tmp/b.err" ) && ok "kcs build (project, debug profile)" || bad "kcs build (project)"
( cd "$w" && "$kcs" build 2>&1 | grep -q "Fresh" && "$kcs" run 2>/dev/null | grep -q "Hello from KingCobra" ) && ok "build cache hit + kcs run" || bad "build cache / run"
( cd "$w/src" && "$kcs" build --release -q && [ -x ../build/release/demo ] ) && ok "kcs build --release from a subdirectory" || bad "release / project discovery"
( cd "$w" && printf 'fn main(argc: int, argv: **u8) -> int { return argc + 40; }\n' > a.kc && "$kcs" run a.kc -q -- x y; [ $? -eq 43 ] && "$kcs" run a.kc -q --no-cache -- x; [ $? -eq 42 ] ) && ok "kcs run file -- args (exit status passes through)" || bad "kcs run args"
( cd "$w" && "$kcs" check 2>&1 | grep -q "Finished no errors" && "$kcs" check a.kc >/dev/null 2>&1 ) && ok "kcs check" || bad "kcs check"
( cd "$w" && printf 'fn main() -> int { assert(1 == 2, "boom"); return 0; }\n' > tests/bad.kc && printf 'fn main() -> int { return nope; }\n' > tests/syn.kc && "$kcs" test >"$tmp/t.out" 2>&1; [ $? -eq 1 ] && grep -q "tests/smoke.kc ... ok" "$tmp/t.out" && grep -q "tests/bad.kc ... FAILED (exit" "$tmp/t.out" && grep -q "tests/syn.kc ... FAILED (compile error)" "$tmp/t.out" && grep -q "1 passed; 2 failed" "$tmp/t.out" ) && ok "kcs test (pass, fail, compile error)" || bad "kcs test"
( cd "$w" && printf '\n[build]\noptt = 1\n' >> kcs.toml && "$kcs" check 2>&1 | grep -q "did you mean the key 'build.opt'" ) && ok "project file: unknown key suggestion" || bad "project key suggestion"
( cd "$w" && "$kcs" clean | grep -q "Removed" && [ ! -d build ] ) && ok "kcs clean" || bad "kcs clean"
printf 'fn main() -> int { var u = 1; return 0; }\n' > "$tmp/u.kc"; KCS_FLAGS="-Wall -Werror" "$kcs" "$tmp/u.kc" -o "$tmp/u" >/dev/null 2>&1; [ $? -eq 1 ] && ok "KCS_FLAGS" || bad "KCS_FLAGS"
"$kcs" "$tmp/u.kc" -ftime-report -o "$tmp/u" 2>&1 | grep -q "type check + code" && ok "-ftime-report" || bad "-ftime-report"
( cd "$w" && ( "$kcs" watch check a.kc >"$tmp/watch.out" 2>&1 & echo $! > "$tmp/watch.pid" ); sleep 1; touch a.kc; sleep 1; kill "$(cat "$tmp/watch.pid")"; grep -q "Changed a.kc" "$tmp/watch.out" && grep -q "run 2" "$tmp/watch.out" ) && ok "kcs watch reruns when a file changes" || bad "kcs watch"
unset KCS_CACHE_DIR
# 14. flat and macOS output actually executed in the unicorn CPU emulator (pip install unicorn lief)
if python3 -c "import unicorn, lief" 2>/dev/null; then
  for o in -O0 -O2 -O1; do for b in 0x10000 0x200000; do
    "$kcs" "$here/flat_x86.kc" --target=flat --base $b --stack 0x3F0000 $o -o "$tmp/fx.bin" && python3 "$here/flat_emu.py" "$tmp/fx.bin" --base $b | tr '\n' ' ' | grep -q "^610 87 25 4950 done" && ok "flat x86-64 image runs ($o, base $b)" || bad "flat image ($o, base $b)"
  done; done
  for o in -O0 -O2 -O1; do
    "$kcs" "$here/macho_x.kc" --macho $o -o "$tmp/mx" && python3 "$here/macho_emu.py" "$tmp/mx" one two | tr '\n' ' ' | grep -q "^hello macho 6765 23 169 3" ; python3 "$here/macho_emu.py" "$tmp/mx" one two >/dev/null; [ $? -eq 7 ] && ok "Mach-O static executable runs ($o)" || bad "Mach-O run ($o)"
  done
  for t in bi_main bi_clib bi_math; do
    "$kcs" "$here/$t.kc" -o "$tmp/l_$t" && "$tmp/l_$t" > "$tmp/$t.lin" 2>&1; "$kcs" "$here/$t.kc" --macho -o "$tmp/m_$t" && python3 "$here/macho_emu.py" "$tmp/m_$t" 2>&1 | cmp -s - "$tmp/$t.lin" && ok "Mach-O built-in runtime ($t): output identical to Linux" || bad "Mach-O built-ins ($t)"
  done
else echo "  skip  flat / Mach-O execution tests (pip install unicorn lief)"; fi
# 16. kcs 2.5 additions: Windows host layer, cross-target bit-for-bit, fuzz
if gcc "$here/harness_exe_win.c" -o "$tmp/h_exe16" 2>/dev/null; then
  hx16="$tmp/h_exe16"
  # 16a. Windows compiler test: the 32-bit return values of msvcrt/kernel32 are handled (the old `kcs init` bug)
  "$kcs" "$here/win_host.kc" --target=windows -o "$tmp/wh.exe" && "$hx16" "$tmp/wh.exe" >/dev/null 2>&1 && ok "Windows host layer: 32-bit results, missing file, directory attributes" || bad "win_host"
  # 16b. kcs.exe project lifecycle in the PE loader: init / new refuse to overwrite, build writes .exe, run, test, clean
  wk="$tmp/winproj"; mkdir -p "$wk/p"
  ( cd "$wk/p" && "$hx16" "$kcs_exe" init >/dev/null 2>&1 && [ -f kcs.toml ] && [ -f src/main.kc ] \
    && ! "$hx16" "$kcs_exe" init >/dev/null 2>&1 && "$hx16" "$kcs_exe" new n >/dev/null 2>&1 && [ -f n/kcs.toml ] \
    && ! "$hx16" "$kcs_exe" new n >/dev/null 2>&1 \
    && "$hx16" "$kcs_exe" build -q >/dev/null 2>&1 && [ -f build/debug/p.exe ] \
    && "$hx16" "$kcs_exe" run -q 2>/dev/null | grep -q "Hello from KingCobra" \
    && printf 'fn main() -> int { return 3; }\n' > tests/bad.kc && printf 'fn main() -> int { return nope; }\n' > tests/syn.kc \
    && { "$hx16" "$kcs_exe" test > "$wk/t.out" 2>&1; [ $? -eq 1 ]; } \
    && grep -q "tests/smoke.kc ... ok" "$wk/t.out" && grep -q "tests/bad.kc ... FAILED (exit 3)" "$wk/t.out" \
    && grep -q "tests/syn.kc ... FAILED (compile error)" "$wk/t.out" && grep -q "1 passed; 2 failed" "$wk/t.out" \
    && "$hx16" "$kcs_exe" clean 2>/dev/null | grep -q "Removed" && [ ! -d build ] ) && ok "kcs.exe: init/new/build/run/test/clean in the PE loader" || bad "kcs.exe project lifecycle"
  # 16c. bit for bit: the Windows image from the Linux kcs and from kcs.exe (run in the PE loader) are identical, at every -O level
  for t in lang3 bi_main bi_clib o1_misc; do
    for o in -O0 -O1 -O2; do
      "$kcs" "$here/$t.kc" --target=windows $o -o "$tmp/bb_lin.exe" 2>/dev/null && "$hx16" "$kcs_exe" "$here/$t.kc" --target=windows $o -o "$tmp/bb_exe.exe" >/dev/null 2>&1 \
        && cmp -s "$tmp/bb_lin.exe" "$tmp/bb_exe.exe" || { bad "bit-for-bit $t $o (kcs vs kcs.exe)"; continue 2; }
    done
    ok "bit-for-bit: kcs and kcs.exe emit the same Windows image for $t (-O0 -O1 -O2)"
  done
fi
# 16d. every compile is deterministic: the same input twice gives the same bytes, at each level and target
det=1
for t in lang3 bi_clib bi_main o1_misc; do
  for o in -O0 -O1 -O2; do for tg in linux windows; do
    "$kcs" "$here/$t.kc" --target=$tg $o -o "$tmp/d1" 2>/dev/null && "$kcs" "$here/$t.kc" --target=$tg $o -o "$tmp/d2" 2>/dev/null && cmp -s "$tmp/d1" "$tmp/d2" || { det=0; echo "    not deterministic: $t $o $tg"; }
  done; done
done
[ $det -eq 1 ] && ok "deterministic output (4 programs x 3 levels x 2 targets)" || bad "deterministic output"
# 16e. differential fuzz (-O0 / -O2 / -O1 must agree): a fixed seed range, so a failure is reproducible
if command -v python3 >/dev/null; then
  python3 "$here/fuzz_o1.py" --count 150 --seed 20261130 --kcs "$kcs" 2>&1 | tail -1 | grep -q " 0 failing" && ok "fuzz: 150 random programs agree at -O0, -O2 and -O1" || bad "fuzz (python3 tests/fuzz_o1.py --count 150 --seed 20261130 reproduces)"
fi
# 17. packages (kcs 2.5): the install store, the import search path, versions side by side
pk="$tmp/pk"; mkdir -p "$pk/hal1" "$pk/hal2" "$pk/app" "$pk/extra"; export KCS_HOME="$pk/home"
printf '[package]\nname = "hal"\nversion = "0.4.0"\n' > "$pk/hal1/kcs.toml"; printf 'fn hal_add(a: int, b: int) -> int { return a + b + 100; }\n' > "$pk/hal1/hal.kc"
printf '[package]\nname = "hal"\nversion = "0.10.0"\n' > "$pk/hal2/kcs.toml"; printf 'fn hal_add(a: int, b: int) -> int { return a + b + 200; }\n' > "$pk/hal2/hal.kc"
printf 'import "hal.kc" as h;\nfn main() -> int { return h.hal_add(1, 2) - 200; }\n' > "$pk/app/new.kc"
printf 'import "hal/hal.kc";\nfn main() -> int { return hal_add(1, 2) - 100; }\n' > "$pk/app/old.kc"
printf 'fn extra_fn() -> int { return 7; }\n' > "$pk/extra/ex.kc"; printf 'import "ex.kc";\nfn main() -> int { return extra_fn(); }\n' > "$pk/app/useex.kc"
"$kcs" list | grep -q "No packages installed" && "$kcs" install "$pk/hal1" -q && "$kcs" install "$pk/hal2" -q && "$kcs" list | grep -q "^hal  *0.4.0 0.10.0\* " && ok "kcs install / list: versions side by side, numeric order, * marks the default" || bad "kcs install / list"
( cd "$pk/app" && "$kcs" run new.kc -q; [ $? -eq 3 ] ) && ok "import finds the default version of an installed package (import \"hal.kc\" as h)" || bad "import of an installed package"
"$kcs" use hal@0.4.0 >/dev/null 2>&1 && ( cd "$pk/app" && "$kcs" run old.kc -q; [ $? -eq 3 ] ) && ok "kcs use switches the default version (import \"hal/hal.kc\")" || bad "kcs use"
( cd "$pk/app" && KCS_PATH="$pk/extra" "$kcs" run useex.kc -q; [ $? -eq 7 ] ) && ( cd "$pk/app" && "$kcs" run useex.kc -q 2>&1 | grep -q "no such file (looked next to the importing file, in KCS_PATH, the installed packages and the standard library)" ) && ok "KCS_PATH is searched; a missing import says where it looked" || bad "KCS_PATH"
printf 'import "i2c.kc";\nfn main() -> int { return 0; }\n' > "$pk/app/std.kc"; ( cd "$pk/app" && "$kcs" check std.kc --target=riscv32 2>&1 | grep -q "Finished no errors" ) && ok "the standard library (lib/) is found without -I" || bad "standard library lookup"
"$kcs" install "$pk/nothing" 2>&1 | grep -q "not a directory" && printf '[package]\nversion = "1"\n' > "$pk/hal1/bad.toml" && mkdir -p "$pk/noname" && printf '[package]\nversion = "1"\n' > "$pk/noname/kcs.toml" && "$kcs" install "$pk/noname" 2>&1 | grep -q "name is missing" && ok "kcs install refuses a missing directory and a package without a name" || bad "kcs install errors"
"$kcs" uninstall hal@0.4.0 -q >/dev/null 2>&1; "$kcs" list | grep -q "^hal  *0.10.0\* " && "$kcs" uninstall hal >/dev/null 2>&1 && "$kcs" list | grep -q "No packages installed" && ok "kcs uninstall: the default moves to the highest remaining version; removing all empties the store" || bad "kcs uninstall"
if [ -x "$tmp/h_exe16" ]; then
  wl="$tmp/wlay"; mkdir -p "$wl/bin"; cp "$kcs_exe" "$wl/bin/kcs.exe"; cp -r "$here/../lib" "$wl/lib"; export KCS_HOME="$pk/winhome"
  ( cd "$pk" && "$tmp/h_exe16" "$wl/bin/kcs.exe" install hal2 -q >/dev/null 2>&1 && "$tmp/h_exe16" "$wl/bin/kcs.exe" list 2>/dev/null | grep -q "^hal  *0.10.0\* " \
    && cd app && "$tmp/h_exe16" "$wl/bin/kcs.exe" run new.kc -q >/dev/null 2>&1; [ $? -eq 3 ] ) && ok "kcs.exe: install, list and import of a package in the PE loader" || bad "kcs.exe packages"
  ( cd "$pk/app" && printf 'import "rv.kc";\nfn main() -> int { return 0; }\n' > rvimp.kc && "$tmp/h_exe16" "$wl/bin/kcs.exe" check rvimp.kc --target=riscv32 2>&1 | grep -q "Finished no errors" ) && ok "kcs.exe finds the standard library next to itself" || bad "kcs.exe standard library"
  ( cd "$pk/app" && printf 'fn main() -> int { return 5; }\n' > adhoc.kc && "$tmp/h_exe16" "$wl/bin/kcs.exe" run adhoc.kc -q >/dev/null 2>&1; [ $? -eq 5 ] && "$tmp/h_exe16" "$wl/bin/kcs.exe" run adhoc.kc -q >/dev/null 2>&1; [ $? -eq 5 ] ) && ok "kcs.exe run file.kc (first run and cache hit)" || bad "kcs.exe adhoc run"
fi
unset KCS_HOME
# 18. dependencies: hashing, git sources, kcs.lock, vendor/, [patch], the registry
. "$here/dep_tests.sh"
# 19. the built-in HTTPS client and DNS resolver
. "$here/net_tests.sh"
# 20. removal of unreachable functions in executables
. "$here/gc_tests.sh"
# 21. kcs on macOS (a Mach-O) over an emulated macOS host
. "$here/mac_tests.sh"
rm -rf "$tmp"
[ $fail -eq 0 ] && echo "all passed" || { echo "FAILURES"; exit 1; }
