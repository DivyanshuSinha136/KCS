#!/bin/sh
# Builds and runs every example with kcs.   usage: sh run_all.sh        (KCS=/path/to/kcs to pick the compiler)
here="$(cd "$(dirname "$0")" && pwd)"
kcs="${KCS:-kcs}"
tmp="$(mktemp -d)"; fail=0
for f in "$here"/[01]*.kc; do
  n="$(basename "$f")"
  case "$n" in
    17_*) flags="-ffreestanding" ;;
    18_*) flags="-c" ;;
    19_*) flags="--target=flat --base 0x10000 --stack 0x90000 --entry kmain" ;;
    20_*) flags="--target=windows" ;;
    *)    flags="" ;;
  esac
  out="$tmp/${n%.kc}"
  if "$kcs" "$f" $flags -o "$out" 2>"$tmp/err"; then
    case "$n" in
      18_*|19_*|20_*) echo "  built  $n" ;;                         # not runnable directly
      *) echo "--- $n"; "$out"; st=$?; [ $st -ne 0 ] && echo "(exit status $st)" ;;
    esac
  else echo "  FAIL   $n"; cat "$tmp/err"; fail=1; fi
done
rm -rf "$tmp"; exit $fail
