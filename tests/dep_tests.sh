# dep_tests.sh -- sourced by run.sh: SHA-256 and tree hash, git dependencies, kcs.lock, vendor/, [patch], the registry, kcs.exe
# needs: $kcs  $kcs_exe  $tmp  $here  ok()  bad()   (git is optional: the git/registry tests are skipped without it)

# ---- SHA-256 (kcs hash) against sha256sum / hashlib, around every block boundary
sh_ok=1
mkdir -p "$tmp/shat"
for n in 0 1 3 55 56 57 63 64 65 119 120 121 128 1000 100001; do
  head -c $n /dev/urandom > "$tmp/shat/f" 2>/dev/null
  want="$(sha256sum "$tmp/shat/f" 2>/dev/null | cut -d' ' -f1)"
  [ -z "$want" ] && want="$(python3 -c "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$tmp/shat/f")"
  got="$("$kcs" hash "$tmp/shat/f" | cut -d' ' -f1)"
  [ "$got" = "$want" ] || { sh_ok=0; echo "    sha256 differs at $n bytes"; }
done
[ $sh_ok -eq 1 ] && ok "kcs hash: SHA-256 agrees with sha256sum at 15 lengths (0..100001 bytes, every block boundary)" || bad "kcs hash"

# ---- the package hash: same as a reference implementation of the documented format
if command -v python3 >/dev/null; then
  th="$tmp/thash"; mkdir -p "$th/sub/deep" "$th/build" "$th/tests" "$th/.git"
  printf 'one\n' > "$th/a.kc"; printf 'two\r\n' > "$th/sub/b.kc"; printf '' > "$th/sub/deep/empty.kc"; printf 'x' > "$th/build/skip"; printf 'x' > "$th/tests/skip"; printf 'x' > "$th/.git/skip"
  ref="$(python3 - "$th" <<'PY'
import hashlib, os, sys
root = sys.argv[1]
skip = {"build", ".git", ".kcs-cache", "vendor", "tests", ".kcs-verified"}
files = []
for d, ds, fs in os.walk(root):
    ds[:] = [x for x in ds if x not in skip]
    for f in fs:
        if f in skip: continue
        files.append(os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/"))
h = hashlib.sha256()
for rel in sorted(files):
    data = open(os.path.join(root, rel), "rb").read()
    h.update(rel.encode() + b"\n" + str(len(data)).encode() + b"\n" + data + b"\n")
print("sha256-" + h.hexdigest())
PY
)"
  got="$("$kcs" hash "$th" | cut -d' ' -f1)"
  [ "$got" = "$ref" ] && ok "kcs hash <directory>: the package hash equals the reference implementation (skips build, .git, tests; CRLF kept)" || bad "package hash ($got vs $ref)"
fi

# ---- kcs.toml: inline tables and quoted keys
it="$tmp/inl"; mkdir -p "$it/src"
printf '[package]\nname = "inl"\nversion = "0.1.0"\n\n[dependencies]\na = { path = "../a", version = "1" }\n"b-c" = "x/y@1"\n\n[patch]\n"github.com/u/r" = "../r"\n' > "$it/kcs.toml"; printf 'fn main() -> int { return 0; }\n' > "$it/src/main.kc"
( cd "$it" && "$kcs" check -q 2>&1 | grep -q "warning" ) && bad "inline tables and quoted keys in kcs.toml (an unknown-key warning)" || ok "kcs.toml accepts inline tables, quoted keys, [dependencies] and [patch] without warnings"

command -v git >/dev/null || { echo "  skip  git dependencies and the registry (git is not installed)"; return 0 2>/dev/null || true; }

export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@t GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@t GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
dw="$tmp/dep"; mkdir -p "$dw/repos"; export KCS_HOME="$dw/home"
mkrepo() { # name version body extra-toml
  mkdir -p "$dw/repos/$1" && ( cd "$dw/repos/$1" && { git init -q . 2>/dev/null; true; }
    printf '[package]\nname = "%s"\nversion = "%s"\nlicense = "MIT"\nrepository = "%s"\n%s\n' "$1" "$2" "$dw/repos/$1" "$4" > kcs.toml
    printf '%s\n' "$3" > "$1.kc"; git add -A && git commit -q -m "v$2" && git tag -f "v$2" >/dev/null ); }
mkrepo base 1.0.0 'fn base_v() -> int { return 1; }'
mkrepo base 1.2.0 'fn base_v() -> int { return 12; }'
mkrepo mid 1.0.0 'import "base.kc"; fn mid_v() -> int { return base_v() + 10; }' "
[dependencies]
base = \"$dw/repos/base@1.0.0\""
mkrepo top 1.0.0 'import "base.kc"; fn top_v() -> int { return base_v() + 100; }' "
[dependencies]
base = \"$dw/repos/top-unused\""
( cd "$dw/repos/top" && printf '[package]\nname = "top"\nversion = "1.0.0"\nlicense = "MIT"\n\n[dependencies]\nbase = "%s@1.2.0"\n' "$dw/repos/base" > kcs.toml && git commit -qam fix && git tag -f v1.0.0 >/dev/null )
mkdir -p "$dw/proj" && ( cd "$dw/proj" && "$kcs" init >/dev/null 2>&1 )
printf 'import "mid.kc";\nimport "top.kc";\nimport "base.kc";\nfn main() -> int { return mid_v() + top_v() + base_v(); }\n' > "$dw/proj/src/main.kc"
printf '\n[dependencies]\nmid = "%s@1.0.0"\ntop = "%s@1.0.0"\nbase = "%s@1.0.0"\n' "$dw/repos/mid" "$dw/repos/top" "$dw/repos/base" >> "$dw/proj/kcs.toml"
cd "$dw/proj"
# a diamond: root and mid want base 1.0.0, top wants 1.2.0: the highest wins for everybody -> (12+10)+(12+100)+12 = 146
"$kcs" run -q >/dev/null 2>&1; [ $? -eq 146 ] && ok "git dependencies: fetched, pinned, diamond resolved to the highest version (146)" || bad "git dependencies / diamond"
[ "$(grep -c '^git' kcs.lock)" = "3" ] && grep -q '^git .*/base 1.2.0 ' kcs.lock && ! grep -q '^git .*/base 1.0.0 ' kcs.lock && ok "kcs.lock pins the chosen versions only (3 packages, base 1.2.0)" || bad "kcs.lock content"
awk '/^git/ { if (length($5) != 40 || $6 !~ /^sha256-[0-9a-f]{64}$/) exit 1 }' kcs.lock && ok "kcs.lock records the 40-digit commit and the sha256 package hash of every package" || bad "kcs.lock fields"
"$kcs" tree 2>&1 | grep -q "base v1.2.0" && "$kcs" verify >/dev/null 2>&1 && ok "kcs tree and kcs verify" || bad "kcs tree / verify"
"$kcs" fetch --locked -q >/dev/null 2>&1 && ok "kcs fetch --locked succeeds when kcs.lock is complete" || bad "kcs fetch --locked"
cp kcs.lock "$tmp/lock.1"
# no network, no cache: vendor/ alone must build
"$kcs" vendor -q >/dev/null 2>&1 && rm -rf "$KCS_HOME/src" && ( KCS_OFFLINE=1 "$kcs" run -q >/dev/null 2>&1; [ $? -eq 146 ] ) && ok "kcs vendor: the build works offline from vendor/ alone" || bad "kcs vendor / offline"
vf="$(ls vendor/*/1.2.0/base.kc)"; echo '// changed' >> "$vf"
"$kcs" run -q 2>&1 | grep -q "differs from the hash in kcs.lock" && ! "$kcs" verify >/dev/null 2>&1 && ok "a hand-edited vendor/ file is refused (build) and reported (kcs verify)" || bad "vendor tamper"
"$kcs" vendor -q >/dev/null 2>&1; rm -rf vendor
# the upstream tag moves: the pinned hash refuses the new content
( cd "$dw/repos/base" && printf 'fn base_v() -> int { return 666; }\n' > base.kc && git commit -qam evil && git tag -f v1.2.0 >/dev/null )
rm -rf "$KCS_HOME/src"; "$kcs" fetch -q 2>&1 | grep -q "differ from the hash pinned in kcs.lock" && ok "a moved upstream tag is refused: the pinned package hash differs" || bad "moved tag"
( cd "$dw/repos/base" && git reset -q --hard HEAD~1 && git tag -f v1.2.0 >/dev/null )
# [patch]: a local directory replaces a dependency for this project
mkdir -p "$dw/devbase" && printf 'fn base_v() -> int { return 1000; }\n' > "$dw/devbase/base.kc"
"$kcs" patch base ../devbase -q && "$kcs" run -q >/dev/null 2>&1; [ $? -eq 38 ] && ok "[patch]: kcs patch replaces a dependency by a local directory everywhere (3110 mod 256 = 38)" || bad "kcs patch"
"$kcs" patch --remove base -q && "$kcs" run -q >/dev/null 2>&1; [ $? -eq 146 ] && ok "kcs patch --remove restores the pinned package" || bad "kcs patch --remove"
# add / remove / update
printf 'import "base.kc";\nfn main() -> int { return base_v(); }\n' > src/main.kc
"$kcs" remove top -q && "$kcs" remove mid -q && "$kcs" remove base -q && [ ! -f kcs.lock ] && ok "kcs remove drops dependencies and the lock file when none are left" || bad "kcs remove"
"$kcs" add "$dw/repos/base@1.0.0" -q && grep -q 'base = ".*@1.0.0"' kcs.toml && "$kcs" run -q >/dev/null 2>&1; [ $? -eq 1 ] && ok "kcs add: the dependency is named after the package and pinned" || bad "kcs add"
"$kcs" update -q && grep -q 'base = ".*@1.2.0"' kcs.toml && "$kcs" run -q >/dev/null 2>&1; [ $? -eq 12 ] && ok "kcs update moves a dependency to the newest tag (1.0.0 -> 1.2.0)" || bad "kcs update"
mkdir -p "$dw/ploc" && printf 'fn ploc() -> int { return 9; }\n' > "$dw/ploc/ploc.kc"; printf 'import "ploc.kc";\nfn main() -> int { return ploc(); }\n' > src/main.kc
"$kcs" add --path ../ploc -q && "$kcs" run -q >/dev/null 2>&1; [ $? -eq 9 ] && ok "kcs add --path: a local dependency, importable by name" || bad "kcs add --path"
printf 'fn main() -> int { return 0; }\n' > src/main.kc

# ---- the registry: publish, search, add, yank, install
rg="$dw/registry"; export KCS_REGISTRY="$rg"
mkdir -p "$dw/repos/i2c" && ( cd "$dw/repos/i2c" && git init -q . 2>/dev/null
  printf '[package]\nname = "i2c"\nversion = "1.0.0"\nlicense = "MIT"\nrepository = "%s"\n' "$dw/repos/i2c" > kcs.toml; printf 'fn i2c_id() -> int { return 40; }\n' > i2c.kc; git add -A; git commit -q -m one )
( cd "$dw/repos/i2c" && echo junk > junk.txt && "$kcs" publish --registry "$rg" 2>&1 | grep -q "uncommitted changes" ) && ok "kcs publish refuses a dirty git working tree" || bad "publish dirty"
rm -f "$dw/repos/i2c/junk.txt"
( cd "$dw/repos/i2c" && "$kcs" publish --registry "$rg" -q >/dev/null 2>&1 && [ "$(awk '{print $1}' "$rg/index/i2c")" = "1.0.0" ] && git tag -l v1.0.0 | grep -q v1.0.0 && grep -q '^i2c$' "$rg/names.txt" ) && ok "kcs publish: tags v<version>, writes the registry index (version, repository, commit, package hash)" || bad "publish"
( cd "$dw/repos/i2c" && "$kcs" publish --registry "$rg" 2>&1 | grep -q "already in the registry\|already exists" ) && ok "kcs publish refuses to publish a version twice (versions are immutable)" || bad "publish twice"
( cd "$dw/repos/i2c" && printf 'fn i2c_id() -> int { return 41; }\n' > i2c.kc && sed -i 's/1.0.0/1.1.0/' kcs.toml && git commit -qam two && "$kcs" publish --registry "$rg" -q >/dev/null 2>&1 && [ "$(wc -l < "$rg/index/i2c")" = "2" ] )
( cd "$dw/repos/i2c" && printf '\n[dependencies]\nx = { path = "../x" }\n' >> kcs.toml && sed -i 's/1.1.0/1.2.0/' kcs.toml && git commit -qam three && "$kcs" publish --registry "$rg" 2>&1 | grep -q "path dependency" ) && ok "kcs publish refuses a package with a path dependency" || bad "publish path dep"
( cd "$dw/repos/i2c" && git reset -q --hard HEAD~1 )
"$kcs" search 2>/dev/null | grep -q "^i2c .*v1.1.0" && "$kcs" search zzz 2>/dev/null | grep -q "No packages match" && ok "kcs search lists registry packages with their newest version" || bad "kcs search"
mkdir -p "$dw/app" && ( cd "$dw/app" && "$kcs" init >/dev/null 2>&1 && printf 'import "i2c.kc";\nfn main() -> int { return i2c_id(); }\n' > src/main.kc && "$kcs" add i2c -q && "$kcs" run -q >/dev/null 2>&1; [ $? -eq 41 ] && grep -q '^reg i2c 1.1.0 ' kcs.lock ) && ok "kcs add <name>: the newest registry version, pinned by commit and hash in kcs.lock" || bad "registry add"
"$kcs" yank i2c@1.1.0 -q && ( cd "$dw/app" && "$kcs" run -q >/dev/null 2>&1; [ $? -eq 41 ] ) && ok "a yanked version keeps working for projects that locked it" || bad "yank (locked)"
mkdir -p "$dw/app2" && ( cd "$dw/app2" && "$kcs" init >/dev/null 2>&1 && printf 'import "i2c.kc";\nfn main() -> int { return i2c_id(); }\n' > src/main.kc && "$kcs" add i2c -q && "$kcs" run -q >/dev/null 2>&1; [ $? -eq 40 ] ) && ok "...but a new project is given the newest version that is not yanked (1.0.0)" || bad "yank (new project)"
( cd "$dw/app2" && "$kcs" add i2c@1.1.0 2>&1 | grep -q "yanked" ) && ok "asking for a yanked version by name is refused" || bad "yank (explicit)"
"$kcs" yank i2c@1.1.0 --undo -q
"$kcs" install i2c -q >/dev/null 2>&1 && "$kcs" list | grep -q "^i2c  *1.1.0\*" && ok "kcs install <registry name> and kcs install <git repository>@<version>" || bad "kcs install from the registry"
"$kcs" install "$dw/repos/base@1.0.0" -q >/dev/null 2>&1 && "$kcs" list | grep -q "^base  *1.0.0\*" || bad "kcs install from git"
# the registry pins the hash: a wrong hash in the index is refused, whatever git has
rm -rf "$KCS_HOME/src"; cp "$rg/index/i2c" "$tmp/i2c.index"; sed -i '2s/ sha256-[0-9a-f]*$/ sha256-0000000000000000000000000000000000000000000000000000000000000000/' "$rg/index/i2c"
( cd "$dw/app2" && rm -f kcs.lock && "$kcs" fetch -q 2>&1 | grep -q "differ from the hash pinned" ) && ok "the registry's package hash is enforced (a wrong index entry is refused)" || bad "registry hash"
cp "$tmp/i2c.index" "$rg/index/i2c"
unset KCS_REGISTRY

# ---- kcs.exe: the same flow in the PE loader, and the same bytes in kcs.lock
if [ -x "$tmp/h_exe16" ] && [ -f "$kcs_exe" ]; then
  wl2="$tmp/wlay2"; mkdir -p "$wl2/bin"; cp "$kcs_exe" "$wl2/bin/kcs.exe"; cp -r "$here/../lib" "$wl2/lib"; hx="$tmp/h_exe16"; ex="$wl2/bin/kcs.exe"
  export KCS_HOME="$dw/winhome"; mkdir -p "$dw/wproj" && ( cd "$dw/wproj" && "$hx" "$ex" init >/dev/null 2>&1
    printf 'import "mid.kc";\nimport "top.kc";\nimport "base.kc";\nfn main() -> int { return mid_v() + top_v() + base_v(); }\n' > src/main.kc
    printf '\n[dependencies]\nmid = { git = "%s", version = "1.0.0" }\ntop = "%s@1.0.0"\nbase = "%s@1.0.0"\n' "$dw/repos/mid" "$dw/repos/top" "$dw/repos/base" >> kcs.toml
    "$hx" "$ex" run -q >/dev/null 2>&1; [ $? -eq 146 ] && cmp -s kcs.lock "$tmp/lock.1" ) && ok "kcs.exe: git dependencies work in the PE loader and kcs.lock is byte-identical to the Linux one" || bad "kcs.exe git dependencies"
  ( cd "$dw/wproj" && "$hx" "$ex" vendor -q >/dev/null 2>&1 && rm -rf "$KCS_HOME/src" && KCS_OFFLINE=1 "$hx" "$ex" run -q >/dev/null 2>&1; [ $? -eq 146 ] ) && ok "kcs.exe: vendor/ builds offline" || bad "kcs.exe vendor"
fi
unset KCS_HOME GIT_CONFIG_GLOBAL GIT_CONFIG_SYSTEM
