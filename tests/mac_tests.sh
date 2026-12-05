# mac_tests.sh -- sourced by run.sh: kcs as a macOS program (Mach-O) on an emulated macOS host (tests/macos_host.py)
# needs: $kcs $tmp $here ok() bad(); python3 with the unicorn and lief packages (skipped without)
# The macOS host is a MODEL of macOS built from its documented ABI (BSD system call numbers, struct stat / dirent layouts, carry-flag errors,
# fork's rdx convention): it tests the logic of the port, not a real Mac. Run the smoke test on a real Mac too (see the README).

python3 -c "import unicorn, lief" 2>/dev/null || { echo "  skip  macOS host tests (python3 with the unicorn and lief packages is needed)"; return 0 2>/dev/null || true; }

mt="$tmp/mac"; mkdir -p "$mt"; km="$mt/kcs.macos"; mh="$here/macos_host.py"
"$kcs" "$here/../src/main.kc" --target=macos -o "$km" 2>/dev/null && [ "$(head -c4 "$km" | od -An -tx1 | tr -d ' ')" = "cffaedfe" ] && ok "kcs compiles itself for macOS (a Mach-O x86-64 executable, $(stat -c%s "$km") bytes)" || bad "kcs for macOS"
M() { python3 "$mh" "$km" "$@"; }
M version 2>/dev/null | grep -q "Host target: x86_64-apple-darwin" && ok "kcs.macos knows it runs on macOS (host target x86_64-apple-darwin)" || bad "mac host target"
M "$here/../src/main.kc" --target=macos -o "$mt/kcs.self" -q >/dev/null 2>&1; cmp -s "$mt/kcs.self" "$km" && ok "the macOS-hosted kcs rebuilds itself byte for byte (BSD system calls, stat64, getdirentries64, mmap, the carry-flag error convention)" || bad "mac self-rebuild"
printf 'fn main() -> int { println("hello mac"); return 7; }\n' > "$mt/hello.kc"
( cd "$mt" && M hello.kc -o hello -q >/dev/null 2>&1 && python3 "$mh" ./hello | grep -q "hello mac" ); [ "$(cd "$mt" && python3 "$mh" ./hello >/dev/null; echo $?)" = "7" ] && ok "a program compiled by kcs.macos is a Mach-O that runs and returns its status" || bad "mac hello"
export KCS_HOME="$mt/home"
mkdir -p "$mt/pj" && ( cd "$mt/pj" && M init -q >/dev/null 2>&1 && [ -f kcs.toml ] && ! M init >/dev/null 2>&1 && M new n -q >/dev/null 2>&1 && ! M new n >/dev/null 2>&1 && cd n && M run -q 2>/dev/null | grep -q "Hello from KingCobra" ) && ok "kcs.macos: init, new (refuses twice), run (fork, execve, wait4)" || bad "mac project lifecycle"
( cd "$mt/pj/n" && printf 'fn main() -> int { return 3; }\n' > tests/bad.kc && M test > "$mt/t.out" 2>&1; [ $? -eq 1 ] && grep -q "tests/smoke.kc ... ok" "$mt/t.out" && grep -q "tests/bad.kc ... FAILED (exit 3)" "$mt/t.out" && M clean -q >/dev/null 2>&1 && [ ! -d build ] ) && ok "kcs.macos: test (fork, dup2 redirect, exit statuses) and clean" || bad "mac test/clean"
( cd "$mt/pj/n" && printf 'fn main() -> int { return 0; }\n' > tests/bad.kc && EMU_FORK_MODE=B M test 2>&1 | grep -q "2 passed; 0 failed" ) && ok "fork works whichever pid the child sees in rax (the macOS rdx convention is detected through getpid/getppid)" || bad "mac fork mode B"
( cd "$here/../build" 2>/dev/null; true )
( cd "$mt" && EMU_NO_PROC_INFO=1 python3 "$mh" ./kcs.macos paths 2>&1 | grep -q "standard library: " ) && ok "the executable's own path is found without proc_info (argv[0])" || bad "mac argv0"
mkdir -p "$mt/pk" && printf '[package]\nname = "macpk"\nversion = "1.0.0"\n' > "$mt/pk/kcs.toml" && printf 'fn macpk_v() -> int { return 41; }\n' > "$mt/pk/macpk.kc"
( M install "$mt/pk" -q >/dev/null 2>&1 && M list | grep -q "^macpk  *1.0.0\*" && [ "$(M hash "$mt/pk" | cut -d' ' -f1)" = "$("$kcs" hash "$mt/pk" | cut -d' ' -f1)" ] && M uninstall macpk -q >/dev/null 2>&1 ) && ok "kcs.macos: install, list, uninstall; the package hash equals the Linux one (directory listing, stat and reads agree)" || bad "mac packages"
printf 'import "rv.kc";\nfn main() -> int { return 0; }\n' > "$mt/imp.kc"
mkdir -p "$mt/lay/bin" && cp "$km" "$mt/lay/bin/kcs.macos" && cp -r "$here/../lib" "$mt/lay/lib"
python3 "$mh" "$mt/lay/bin/kcs.macos" check "$mt/imp.kc" --target=riscv32 2>&1 | grep -q "Finished no errors" && ok "kcs.macos finds the standard library next to itself (<bin>/../lib)" || bad "mac stdlib"
if command -v git >/dev/null; then
  export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
  mkdir -p "$mt/repo" && ( cd "$mt/repo" && { git init -q . 2>/dev/null; true; } && printf '[package]\nname = "gdep"\nversion = "1.0.0"\nlicense = "MIT"\n' > kcs.toml && printf 'fn gdep_v() -> int { return 5; }\n' > gdep.kc && git add -A && git commit -q -m x && git tag v1.0.0 )
  mkdir -p "$mt/gp" && ( cd "$mt/gp" && M init -q >/dev/null 2>&1 && printf 'import "gdep.kc";\nfn main() -> int { return gdep_v(); }\n' > src/main.kc && printf '\n[dependencies]\ngdep = "%s@1.0.0"\n' "$mt/repo" >> kcs.toml && M run -q >/dev/null 2>&1; [ $? -eq 5 ] && grep -q '^git .* sha256-' kcs.lock && cp kcs.lock "$mt/mac.lock" && rm -rf "$KCS_HOME" kcs.lock && "$kcs" fetch -q >/dev/null 2>&1 && cmp -s kcs.lock "$mt/mac.lock" ) && ok "git dependencies on macOS: fetched by the real git (fork + execve), built, and kcs.lock is byte-identical to the one Linux writes" || bad "mac git dependency"
fi
if python3 -c "import cryptography" 2>/dev/null; then
  start_tls "$mt/s" ; p=$SRV_PORT; unset SSL_CERT_FILE; export KCS_CA_FILE="$mt/s/ca.pem"
  [ "$(M get https://localhost:$p/ok 2>&1)" = "hello kcs" ] && ok "kcs.macos get https://: TLS 1.3 with getentropy and gettimeofday on the macOS system-call layer" || bad "mac https"
  [ "$(M get https://localhost:$p/chunked 2>/dev/null | md5sum | cut -d' ' -f1)" = "$want_md5" ] && ok "kcs.macos: chunked download is byte-exact" || bad "mac chunked"
  M get https://localhost:$p/big -o "$mt/big.bin" -q >/dev/null 2>&1; [ "$(sha256sum "$mt/big.bin" | cut -d' ' -f1)" = "$want_big" ] && ok "kcs.macos: a 5 MB download over TLS is byte-exact" || bad "mac big"
  KCS_CA_FILE=/etc/ssl/certs/ca-certificates.crt M get https://localhost:$p/ok 2>&1 | grep -q "not trusted" && M get https://localhost:1/ok 2>&1 | grep -q "connection refused" && ok "kcs.macos: untrusted certificates are refused; macOS errno values (ECONNREFUSED 61) are understood" || bad "mac errors"
  kill $SRV_PID 2>/dev/null; wait $SRV_PID 2>/dev/null; unset KCS_CA_FILE
fi
unset KCS_HOME GIT_CONFIG_GLOBAL GIT_CONFIG_SYSTEM
