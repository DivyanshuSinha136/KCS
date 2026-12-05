# gc_tests.sh -- sourced by run.sh: -fgc-functions, the removal of functions that main cannot reach (executables only)
# needs: $kcs $kcs_exe $tmp $here ok() bad()

gt="$tmp/gc"; mkdir -p "$gt"
cat > "$gt/lib.kc" <<'KC'
fn used_helper(x: int) -> int { return x * 2; }
fn lib_unused_a(x: int) -> int { return lib_unused_b(x) + 1; }
fn lib_unused_b(x: int) -> int { var s = 0; for (i in 0..x) { s += i * 3; } return s; }
fn only_via_ptr(x: int) -> int { return x + 40; }
KC
cat > "$gt/m.kc" <<'KC'
import "lib.kc";
fn dead(x: int) -> int { return lib_unused_a(x) + dead2(x); }
fn dead2(x: int) -> int { println("never printed"); return 7; }
fn main() -> int {
    let f = fnaddr(only_via_ptr);
    return used_helper(3) + callp(f, 2);
}
KC
gc_ok=1
for o in -O0 -O1 -O2; do
  "$kcs" "$gt/m.kc" $o -fno-gc-functions -o "$gt/keep" 2>/dev/null; "$gt/keep"; a=$?
  rep="$("$kcs" "$gt/m.kc" $o -fgc-report -o "$gt/pruned" 2>&1 >/dev/null)"; "$gt/pruned"; b=$?
  [ $a -eq 48 ] && [ $b -eq 48 ] && echo "$rep" | grep -q "removed 4 unused functions" || { gc_ok=0; echo "    $o: exits $a/$b: $rep" | head -3; }
done
[ $gc_ok -eq 1 ] && ok "-fgc-functions: unreachable functions are dropped at -O0/-O1/-O2 (a chain of dead callers, a library, a built-in only they use) and the program behaves the same" || bad "gc functions"
echo "$rep" | grep -q "lib_unused_a" && echo "$rep" | grep -q "lib_unused_b" && echo "$rep" | grep -q "  dead2" && ! echo "$rep" | grep -q "only_via_ptr\|used_helper" && ok "the report names exactly the dead functions: fnaddr targets and direct callees are kept" || bad "gc report"
"$kcs" "$gt/m.kc" -O2 -fno-gc-functions -fgc-report -o "$gt/x" 2>&1 | grep -q "removed" && bad "-fno-gc-functions still removed something" || ok "-fno-gc-functions keeps everything"
sz_keep="$("$kcs" "$gt/m.kc" --flat -o "$gt/k.bin" 2>/dev/null; echo $?)"
# bytes of code: the report says how much went away
"$kcs" "$gt/m.kc" -O2 -fgc-report -o "$gt/x" 2>&1 | grep -qE "\([1-9][0-9]+ bytes of code\)" && ok "the report counts the bytes of code removed" || bad "gc bytes"
# diagnostics still cover the dead code
printf 'fn dead() -> int { return nope; }\nfn main() -> int { return 0; }\n' > "$gt/e.kc"
"$kcs" "$gt/e.kc" -o "$gt/e" 2>&1 | grep -q "undefined name 'nope'" && ok "an error inside a function that is dropped is still reported" || bad "dead code diagnostics"
printf 'fn lonely() -> int { return 1; }\nfn main() -> int { return 0; }\n' > "$gt/w.kc"
"$kcs" "$gt/w.kc" -Wall -o "$gt/w" 2>&1 | grep -q "never used" || true
# shared libraries, objects and flat images are not pruned
"$kcs" "$gt/lib.kc" --shared -o "$gt/a.so" 2>/dev/null && "$kcs" "$gt/lib.kc" --shared -fno-gc-functions -o "$gt/b.so" 2>/dev/null && cmp -s "$gt/a.so" "$gt/b.so" \
  && "$kcs" "$gt/lib.kc" -c -o "$gt/a.o" 2>/dev/null && "$kcs" "$gt/lib.kc" -c -fno-gc-functions -o "$gt/b.o" 2>/dev/null && cmp -s "$gt/a.o" "$gt/b.o" \
  && ok "shared libraries and object files keep every function (byte-identical with and without -fno-gc-functions)" || bad "libraries are pruned"
printf 'fn dead() -> int { return 5; }\nfn kmain() -> int { return 1; }\nfn main() -> int { return 1; }\n' > "$gt/f.kc"
"$kcs" "$gt/f.kc" --flat -o "$gt/a.bin" 2>/dev/null && "$kcs" "$gt/f.kc" --flat -fno-gc-functions -o "$gt/b.bin" 2>/dev/null && cmp -s "$gt/a.bin" "$gt/b.bin" \
  && "$kcs" "$gt/f.kc" --target=riscv32 -o "$gt/a.rv" 2>/dev/null && "$kcs" "$gt/f.kc" --target=riscv32 -fno-gc-functions -o "$gt/b.rv" 2>/dev/null && cmp -s "$gt/a.rv" "$gt/b.rv" \
  && ok "flat and bare-metal images are never pruned (interrupt handlers and vector tables are reached by hardware)" || bad "flat image pruned"
# the other executable formats, and the same bytes from kcs and kcs.exe
for tg in windows macos riscv64 aarch64; do
  "$kcs" "$gt/m.kc" --target=$tg -O2 -o "$gt/a.$tg" 2>/dev/null && "$kcs" "$gt/m.kc" --target=$tg -O2 -fno-gc-functions -o "$gt/b.$tg" 2>/dev/null && ! cmp -s "$gt/a.$tg" "$gt/b.$tg" && [ "$(stat -c%s "$gt/a.$tg")" -lt "$(stat -c%s "$gt/b.$tg")" ] \
    && echo ok-$tg >> "$gt/tg" || echo bad-$tg >> "$gt/tg"
done
[ "$(grep -c '^ok' "$gt/tg")" = "4" ] && ok "Windows PE, macOS Mach-O and RISC-V 64 / AArch64 Linux executables are pruned too (smaller than with -fno-gc-functions)" || bad "gc on windows/macos"
if [ -x "$tmp/h_exe16" ] && [ -f "$kcs_exe" ]; then
  "$kcs" "$gt/m.kc" --target=windows -O2 -o "$gt/w.exe" 2>/dev/null && "$tmp/h_exe16" "$gt/w.exe" >/dev/null 2>&1; [ $? -eq 48 ] \
    && "$tmp/h_exe16" "$kcs_exe" "$gt/m.kc" --target=windows -O2 -o "$gt/w2.exe" >/dev/null 2>&1 && cmp -s "$gt/w.exe" "$gt/w2.exe" \
    && ok "a pruned Windows program runs (exit 48) and kcs.exe produces the identical image" || bad "gc windows run"
fi
# a package: only the functions the program uses end up in the binary
export KCS_HOME="$gt/home"; mkdir -p "$gt/pk"; printf '[package]\nname = "gcpk"\nversion = "1.0.0"\n' > "$gt/pk/kcs.toml"; cp "$gt/lib.kc" "$gt/pk/gcpk.kc"
"$kcs" install "$gt/pk" -q >/dev/null 2>&1; printf 'import "gcpk.kc";\nfn main() -> int { return used_helper(21); }\n' > "$gt/use.kc"
"$kcs" "$gt/use.kc" -fgc-report -o "$gt/use" 2>&1 | grep -q "removed 3 unused functions" && "$gt/use"; [ $? -eq 42 ] && ok "an installed package contributes only the functions that are used (3 of 4 dropped)" || bad "package pruning"
unset KCS_HOME
