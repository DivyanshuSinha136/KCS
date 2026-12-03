#!/usr/bin/env python3
"""Verifies that every code block in LANGUAGE.md marked `<!-- sync: path -->` is identical to that file."""
import os, re, sys
root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
doc = open(os.path.join(root, "LANGUAGE.md"), encoding="utf-8").read()
bad = n = 0
for m in re.finditer(r"<!-- sync: (\S+) -->\n```\w*\n(.*?)\n```", doc, re.S):
    n += 1
    want = open(os.path.join(root, m.group(1)), encoding="utf-8").read().rstrip("\n")
    if m.group(2) != want:
        print("OUT OF SYNC:", m.group(1)); bad += 1
print(f"LANGUAGE.md: {n} code blocks checked, {bad} out of sync")
sys.exit(1 if bad else 0)
