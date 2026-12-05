#!/bin/sh
# rebuild-seed.sh -- build bin/kcs from nothing but the KingCobra repository (no prebuilt KCC binary).
#
#   KINGCOBRA_REPO=/path/to/kingcobra sh contrib/stage0/rebuild-seed.sh
#
# The repository must have contrib/stage0-syscall.patch applied to kcc/src (adds the `syscall` intrinsic) and its
# interpreter built (`make`).  The chain:
#   interpreter + kcc/src   compile  contrib/stage0/src (an older KCC the interpreter-hosted compiler can build)  -> snap
#   snap                    compiles src/                                                                        -> g1
#   g1 -> g2 -> g3          compile src/ again; g2 and g3 must be byte-identical (fixed point)                   -> bin/kcs
set -e
here="$(cd "$(dirname "$0")/../.." && pwd)"
repo="${KINGCOBRA_REPO:?set KINGCOBRA_REPO to the KingCobra repository}"
kc="$repo/kingcobra"
[ -x "$kc" ] || { echo "build the interpreter first: make -C $repo"; exit 1; }
out="$here/build"
mkdir -p "$out"
echo "stage 0: interpreter-hosted kcc -> snap"
"$kc" "$repo/kcc/src/main.kc" "$here/contrib/stage0/src/main.kc" -o "$out/snap" >/dev/null
echo "snap -> g1 -> g2 -> g3"
"$out/snap" "$here/src/main.kc" -o "$out/g1"
"$out/g1"   "$here/src/main.kc" -o "$out/g2"
"$out/g2"   "$here/src/main.kc" -o "$out/g3"
cmp -s "$out/g2" "$out/g3" || { echo "FAILED: g2 and g3 differ"; exit 1; }
cp "$out/g3" "$here/bin/kcs"
echo "fixed point reached; installed $here/bin/kcs ($(sha256sum "$here/bin/kcs" | cut -c1-16))"
