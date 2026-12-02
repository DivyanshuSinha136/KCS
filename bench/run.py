#!/usr/bin/env python3
"""KCS vs GCC vs hand-written assembly.  python3 bench/run.py [--kcs path/to/kcs] [--runs 9]

Builds every kernel with every toolchain, checks every checksum against the reference,
times each binary (best-of-N wall clock, process start included) and writes results.json + results.md.
"""
import argparse, json, os, platform, re, statistics, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
KERNELS = ["fib", "collatz", "sieve", "saxpy", "matmul"]
EXPECT = {"fib": "102334155", "collatz": "428343355", "sieve": "3001134",
          "saxpy": "4600500000", "matmul": "665856000"}

def sh(cmd):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode: sys.exit(f"build failed: {cmd}\n{r.stderr}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kcs", default=os.path.join(HERE, "..", "bin", "kcs"))
    ap.add_argument("--runs", type=int, default=9)
    ap.add_argument("--out", default=os.path.join(HERE, "build"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    kcs = a.kcs
    # label -> build command template ({s} source stem, {o} output)
    cfgs = {
        "kcs -O0":              lambda k, o: f"{kcs} -q {HERE}/kc/{k}.kc -O0 -o {o}",
        "kcs -O2":              lambda k, o: f"{kcs} -q {HERE}/kc/{k}.kc -O2 -o {o}",
        "kcs -O1":              lambda k, o: f"{kcs} -q {HERE}/kc/{k}.kc -O1 -o {o}",
        "kcs -O1 -mavx2 -mfma": lambda k, o: f"{kcs} -q {HERE}/kc/{k}.kc -O1 -mavx2 -mfma -o {o}",
        "gcc -O2":              lambda k, o: f"gcc -O2 {HERE}/c/{k}.c -o {o}",
        "gcc -O3":              lambda k, o: f"gcc -O3 {HERE}/c/{k}.c -o {o}",
        "gcc -O3 -march=native":lambda k, o: f"gcc -O3 -march=native {HERE}/c/{k}.c -o {o}",
        "hand-written asm":     lambda k, o: f"nasm -felf64 -I{HERE}/asm/ {HERE}/asm/{k}.asm -o {o}.o && ld -o {o} {o}.o",
    }
    res = {c: {} for c in cfgs}
    for c, mk in cfgs.items():
        for k in KERNELS:
            exe = os.path.join(a.out, re.sub(r"\W+", "_", c) + "_" + k)
            sh(mk(k, exe))
            out = subprocess.run([exe], capture_output=True, text=True).stdout.strip()
            if out != EXPECT[k]:
                sys.exit(f"WRONG RESULT {c}/{k}: {out!r} != {EXPECT[k]!r}")
            res[c][k] = {"exe": exe, "bytes": os.path.getsize(exe)}
    # interleave the runs (round-robin) so drift on a shared machine hits every config equally
    times = {c: {k: [] for k in KERNELS} for c in cfgs}
    for _ in range(a.runs):
        for k in KERNELS:
            for c in cfgs:
                t = time.perf_counter()
                subprocess.run([res[c][k]["exe"]], stdout=subprocess.DEVNULL)
                times[c][k].append(time.perf_counter() - t)
    for c in cfgs:
        for k in KERNELS:
            v = times[c][k]
            res[c][k].update(best_ms=round(min(v) * 1e3, 1), median_ms=round(statistics.median(v) * 1e3, 1))
            del res[c][k]["exe"]
    cpu = next((l.split(":")[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")), platform.processor())
    meta = {"cpu": cpu, "kernel": platform.release(), "gcc": subprocess.getoutput("gcc --version | head -1"),
            "nasm": subprocess.getoutput("nasm -v"), "kcs": subprocess.getoutput(f"{kcs} --version | head -1"),
            "runs": a.runs}
    json.dump({"meta": meta, "results": res}, open(os.path.join(HERE, "results.json"), "w"), indent=1)
    # markdown
    head = "| kernel | " + " | ".join(cfgs) + " |\n|---|" + "---:|" * len(cfgs) + "\n"
    rows = ""
    for k in KERNELS:
        best = min(res[c][k]["best_ms"] for c in cfgs)
        rows += f"| `{k}` | " + " | ".join(
            (f"**{res[c][k]['best_ms']:.0f}**" if res[c][k]["best_ms"] == best else f"{res[c][k]['best_ms']:.0f}") for c in cfgs) + " |\n"
    open(os.path.join(HERE, "results.md"), "w").write(head + rows)
    print(head + rows)

if __name__ == "__main__":
    main()
