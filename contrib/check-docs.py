#!/usr/bin/env python3
"""Compile (and run) the code samples in docs/*.md.

  ```kc run     a full program: compiled with kcs and run, must exit 0
  ```kc check   a full program: compiled only (never ends, needs the network, ...)
  ```kc         a fragment: not checked
Usage: python3 contrib/check-docs.py [kcs] [docs-dir]
"""
import os, re, subprocess, sys, tempfile
kcs = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "bin", "kcs")
docs = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), "..", "docs")
kcs = os.path.abspath(kcs)
bad = n = 0
tmp = tempfile.mkdtemp()
for f in sorted(os.listdir(docs)):
    if not f.endswith(".md"): continue
    text = open(os.path.join(docs, f), encoding="utf-8").read()
    for m in re.finditer(r"^```kc (run|check)[^\n]*\n(.*?)^```", text, re.S | re.M):
        mode, code = m.group(1), m.group(2)
        line = text[:m.start()].count("\n") + 2
        src = os.path.join(tmp, "s.kc"); exe = os.path.join(tmp, "s")
        open(src, "w", encoding="utf-8").write(code)
        n += 1
        r = subprocess.run([kcs, src, "-o", exe], capture_output=True, text=True)
        if r.returncode != 0:
            bad += 1; print(f"FAIL {f}:{line}: does not compile\n{r.stderr[:600]}"); continue
        if mode == "run":
            try: r = subprocess.run([exe], capture_output=True, text=True, timeout=30, cwd=tmp)
            except subprocess.TimeoutExpired: bad += 1; print(f"FAIL {f}:{line}: timed out"); continue
            if r.returncode != 0:
                bad += 1; print(f"FAIL {f}:{line}: exit {r.returncode}\n{r.stdout[-300:]}")
print(f"docs: {n - bad}/{n} samples ok")
sys.exit(1 if bad else 0)
