#!/usr/bin/env python3
"""Verifies that every code block marked `<!-- sync: path -->` in the top-level documents is identical to that file."""
import glob, os, re, sys
root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
bad = total = 0
for doc_path in sorted(glob.glob(os.path.join(root, "*.md"))):
    doc = open(doc_path, encoding="utf-8").read()
    n = 0
    for m in re.finditer(r"<!-- sync: (\S+) -->\n```\w*\n(.*?)\n```", doc, re.S):
        n += 1
        want = open(os.path.join(root, m.group(1)), encoding="utf-8").read().rstrip("\n")
        if m.group(2) != want:
            print("OUT OF SYNC:", os.path.basename(doc_path), m.group(1)); bad += 1
    if n:
        print(f"{os.path.basename(doc_path)}: {n} code blocks checked")
    total += n
print(f"{total} code blocks checked, {bad} out of sync")
sys.exit(1 if bad else 0)
