#!/bin/sh
# Compiles every tutorial program and compares its output with expected/NN.txt.
#   sh examples/tutorial/check.sh [path/to/kcs]      (UPDATE=1 rewrites the expected files)
here=$(cd "$(dirname "$0")" && pwd)
kcs=${1:-$here/../../bin/kcs}
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir -p "$here/expected"; pass=0; fail=0
cd "$here"
for f in [0-9][0-9]*.kc; do
  n=${f%.kc}
  if ! "$kcs" "$f" -o "$tmp/$n" 2> "$tmp/$n.err"; then echo "FAIL  $n (does not compile)"; cat "$tmp/$n.err"; fail=$((fail+1)); continue; fi
  "$tmp/$n" 2>&1 | grep -v "heap:" > "$tmp/$n.out"      # allocator totals vary with the program text; everything else is stable
  [ -n "$UPDATE" ] && cp "$tmp/$n.out" "expected/$n.txt"
  if cmp -s "$tmp/$n.out" "expected/$n.txt"; then echo "ok    $n"; pass=$((pass+1)); else echo "FAIL  $n (output differs)"; diff "expected/$n.txt" "$tmp/$n.out" | head -5; fail=$((fail+1)); fi
done
echo "$pass passed, $fail failed"
python3 "$here/check_docs.py" || fail=$((fail+1))
[ $fail -eq 0 ]
