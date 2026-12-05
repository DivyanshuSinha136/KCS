#!/bin/sh
# macos_smoke.sh -- run this ON A MAC (Intel, or Apple Silicon through Rosetta 2) to check kcs.macos on real hardware:
#     sh tests/macos_smoke.sh [path/to/kcs.macos]
# The macOS port was built and tested on a model of macOS (tests/macos_host.py); this is the part only a Mac can answer.
# If the first step is killed ("Killed: 9" / "Bad CPU type" / "cannot be opened"), see the README: xattr -d com.apple.quarantine, codesign -s - ...
kcs="${1:-$(dirname "$0")/../bin/kcs.macos}"
[ -x "$kcs" ] || chmod +x "$kcs"
tmp="$(mktemp -d)"; fail=0
ok()  { echo "  ok    $1"; }
bad() { echo "  FAIL  $1"; fail=1; }
cd "$tmp" || exit 1
export KCS_HOME="$tmp/home"

"$kcs" version 2>&1 | grep -q "x86_64-apple-darwin" && ok "kcs.macos starts and reports host x86_64-apple-darwin" || { bad "kcs.macos does not start (see the README: quarantine / code signing)"; echo; echo "1 step failed; the rest depends on it"; exit 1; }
printf 'fn main() -> int { println("hello mac"); return 7; }\n' > hello.kc
"$kcs" hello.kc -o hello -q && ./hello | grep -q "hello mac"; [ "$(./hello >/dev/null; echo $?)" = "7" ] && ok "compile and run a program (a Mach-O made by kcs runs on this Mac)" || bad "compile/run hello"
mkdir pj && cd pj && "$kcs" init -q && ! "$kcs" init >/dev/null 2>&1 && ok "kcs init (and it refuses a second time)" || bad "kcs init"
"$kcs" run -q | grep -q "Hello from KingCobra" && ok "kcs run (fork + execve + wait4)" || bad "kcs run"
printf 'fn main() -> int { return 3; }\n' > tests/bad.kc; "$kcs" test >out.txt 2>&1; [ $? -eq 1 ] && grep -q "FAILED (exit 3)" out.txt && grep -q "smoke.kc ... ok" out.txt && ok "kcs test (fork, redirection, statuses)" || bad "kcs test"
"$kcs" clean -q && [ ! -d build ] && ok "kcs clean" || bad "kcs clean"
cd ..
mkdir -p pk && printf '[package]\nname = "macpk"\nversion = "1.0.0"\n' > pk/kcs.toml && printf 'fn macpk_v() -> int { return 41; }\n' > pk/macpk.kc
"$kcs" install pk -q && "$kcs" list | grep -q "macpk" && "$kcs" uninstall macpk -q && ok "kcs install / list / uninstall (directories, stat, getdirentries64)" || bad "packages"
a="$("$kcs" hash pk | cut -d' ' -f1)"; [ "${#a}" = 71 ] && ok "kcs hash <dir>: $a" || bad "kcs hash"
printf 'import "rv.kc";\nfn main() -> int { return 0; }\n' > imp.kc
"$kcs" check imp.kc --target=riscv32 2>&1 | grep -q "Finished no errors" && ok "the standard library is found next to the executable" || bad "standard library lookup (proc_info and the argv[0] fallback)"
if command -v git >/dev/null 2>&1; then
  mkdir -p repo && ( cd repo && git init -q . && printf '[package]\nname = "gdep"\nversion = "1.0.0"\nlicense = "MIT"\n' > kcs.toml && printf 'fn gdep_v() -> int { return 5; }\n' > gdep.kc && git add -A && git -c user.name=t -c user.email=t@t commit -q -m x && git tag v1.0.0 )
  mkdir -p gp && cd gp && "$kcs" init -q && printf 'import "gdep.kc";\nfn main() -> int { return gdep_v(); }\n' > src/main.kc && printf '\n[dependencies]\ngdep = "%s@1.0.0"\n' "$tmp/repo" >> kcs.toml
  "$kcs" run -q >/dev/null 2>&1; [ $? -eq 5 ] && grep -q "sha256-" kcs.lock && ok "a git dependency is fetched, locked (kcs.lock) and built" || bad "git dependency"
  cd ..
fi
"$kcs" get https://example.org/ 2>&1 | grep -qi "example domain" && ok "kcs get https://example.org: TLS 1.3, system roots (/etc/ssl/cert.pem), DNS from /etc/resolv.conf" || bad "https download (see the README: roots, DNS; KCS_CA_FILE, KCS_USE_CURL=1)"
cd / && { [ -n "$KCS_KEEP" ] || rm -rf "$tmp"; }
echo
[ $fail -eq 0 ] && echo "all passed on this Mac" || { echo "some steps failed: please send the lines above (and the output of: sw_vers; uname -m)"; exit 1; }
