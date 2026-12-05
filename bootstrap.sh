#!/bin/sh
# bootstrap.sh -- rebuild KCC with itself and prove it reproduces itself.
#   seed  bin/kcs compiles src/      -> build/kcc2
#   gen2  build/kcc2 compiles src/   -> build/kcc3
# kcc2 and kcc3 must be byte-identical (a fixed point); the result is installed as bin/kcs.
# No trust in the shipped binary?  `sh contrib/stage0/rebuild-seed.sh` rebuilds it from the KingCobra repository's
# interpreter-hosted compiler and checks the result is byte-identical.
set -e
here="$(cd "$(dirname "$0")" && pwd)"
out="$here/build"
mkdir -p "$out"
seed="${KCS_SEED:-$here/bin/kcs}"
[ -x "$seed" ] || { echo "bootstrap: no seed compiler at $seed (see the header of this script)"; exit 1; }
echo "gen 1: $(basename "$seed") -> kcc2"
"$seed" "$here/src/main.kc" -o "$out/kcc2"
echo "gen 2: kcc2 -> kcc3"
"$out/kcc2" "$here/src/main.kc" -o "$out/kcc3"
if cmp -s "$out/kcc2" "$out/kcc3"; then
    echo "fixed point reached: kcc2 == kcc3 ($(wc -c < "$out/kcc3") bytes, sha256 $(sha256sum "$out/kcc3" | cut -c1-16))"
else
    echo "bootstrap FAILED: kcc2 and kcc3 differ"; exit 1
fi
mkdir -p "$here/bin"
cp "$out/kcc3" "$here/bin/kcs"
echo "installed $here/bin/kcs"
