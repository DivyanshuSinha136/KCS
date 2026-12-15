#!/usr/bin/env python3
"""KCS vs GCC vs hand-written assembly.

    python bench/run.py [--kcs path/to/kcs] [--runs 9]          (Linux, Windows; macOS without the asm column)

Builds every kernel with every toolchain that is installed, checks every checksum against the reference,
times each binary (best-of-N wall clock, process start included) and writes results-<os>.json + results-<os>.md
(results.json / results.md on Linux, which is what docs/assets/generate.py draws the chart from).

Requirements
  always : a kcs binary (bin/kcs, or bin\\kcs.exe on Windows)
  optional: gcc (MinGW-w64 / MSYS2 / WinLibs on Windows)       -> the gcc columns
  optional: nasm + ld on x86-64 Linux                          -> the hand-written assembly column
            (the assembly makes Linux system calls, so it cannot run on Windows)
Columns whose tool is missing are skipped with a note instead of aborting the run.
"""
import argparse, json, os, platform, re, shutil, statistics, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
KERNELS = ["fib", "collatz", "sieve", "saxpy", "matmul"]
EXPECT = {"fib": "102334155", "collatz": "428343355", "sieve": "3001134",
          "saxpy": "4600500000", "matmul": "665856000"}
IS_WIN = os.name == "nt"
IS_LINUX = sys.platform.startswith("linux")
EXE = ".exe" if IS_WIN else ""


def run(cmd, what):
    """Run an argv list; stop with a readable message if it fails."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
    except OSError as e:
        sys.exit(f"cannot run {cmd[0]!r} ({what}): {e}")
    if r.returncode:
        sys.exit(f"build failed ({what}):\n  {' '.join(cmd)}\n{r.stdout}{r.stderr}")


def first_line(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
        return ((r.stdout or r.stderr).strip().splitlines() or ["?"])[0]
    except OSError:
        return "n/a"


def cpu_name():
    try:
        for l in open("/proc/cpuinfo"):
            if l.startswith("model name"):
                return l.split(":", 1)[1].strip()
    except OSError:
        pass
    if IS_WIN:
        name = os.environ.get("PROCESSOR_IDENTIFIER")
        try:  # friendlier name when wmic is available (it is on most Windows installs)
            out = subprocess.run(["wmic", "cpu", "get", "name"], capture_output=True, text=True).stdout.split("\n")
            name = next((x.strip() for x in out[1:] if x.strip()), name)
        except OSError:
            pass
        if name:
            return name
    return platform.processor() or platform.machine()


def find_kcs(arg):
    cands = [arg] if arg else [os.path.join(HERE, "..", "bin", "kcs" + EXE), os.path.join(HERE, "..", "bin", "kcs")]
    for c in cands:
        if c and os.path.isfile(c):
            return os.path.abspath(c)
    return shutil.which("kcs") or sys.exit("kcs not found. Pass --kcs path\\to\\kcs" + (".exe" if IS_WIN else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kcs", default=None, help="path to the kcs compiler (default: ../bin/kcs[.exe])")
    ap.add_argument("--runs", type=int, default=9)
    ap.add_argument("--out", default=os.path.join(HERE, "build"), help="directory for the built binaries")
    ap.add_argument("--gcc", default="gcc", help="C compiler to use for the gcc columns")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    kcs = find_kcs(a.kcs)
    have_gcc = shutil.which(a.gcc) is not None
    have_asm = IS_LINUX and platform.machine() in ("x86_64", "AMD64") and shutil.which("nasm") and shutil.which("ld")
    tgt = ["--target=windows"] if IS_WIN else []          # a Windows host builds Windows executables

    kc = lambda *flags: (lambda k, o: [[kcs, "-q", os.path.join(HERE, "kc", k + ".kc"), *flags, *tgt, "-o", o]])
    gc = lambda *flags: (lambda k, o: [[a.gcc, *flags, os.path.join(HERE, "c", k + ".c"), "-o", o]])

    def asm(k, o):
        return [["nasm", "-felf64", "-I" + os.path.join(HERE, "asm") + os.sep, os.path.join(HERE, "asm", k + ".asm"), "-o", o + ".o"],
                ["ld", "-o", o, o + ".o"]]

    cfgs = {  # label -> function(kernel, output path) -> list of argv lists
        "kcs -O0": kc("-O0"),
        "kcs -O2": kc("-O2"),
        "kcs -O1": kc("-O1"),
        "kcs -O1 -mavx2 -mfma": kc("-O1", "-mavx2", "-mfma"),
    }
    skipped = []
    if have_gcc:
        cfgs.update({"gcc -O2": gc("-O2"), "gcc -O3": gc("-O3"), "gcc -O3 -march=native": gc("-O3", "-march=native")})
    else:
        skipped.append(f"gcc columns ('{a.gcc}' not found on PATH; on Windows install MinGW-w64/WinLibs/MSYS2 or pass --gcc)")
    if have_asm:
        cfgs["hand-written asm"] = asm
    else:
        skipped.append("hand-written asm column (needs x86-64 Linux with nasm and ld: the assembly uses Linux system calls)")
    for s in skipped:
        print("skipping", s)

    res = {c: {} for c in cfgs}
    for c, mk in cfgs.items():
        for k in KERNELS:
            exe = os.path.join(a.out, re.sub(r"\W+", "_", c).strip("_") + "_" + k + EXE)
            for cmd in mk(k, exe):
                run(cmd, f"{c} / {k}")
            if not os.path.isfile(exe):
                sys.exit(f"{c} / {k}: the compiler reported success but {exe} was not created")
            out = subprocess.run([exe], capture_output=True, text=True).stdout.strip()
            if out != EXPECT[k]:
                sys.exit(f"WRONG RESULT {c}/{k}: {out!r} != {EXPECT[k]!r}")
            res[c][k] = {"exe": exe, "bytes": os.path.getsize(exe)}
        print("built + verified:", c, flush=True)

    # interleave the runs (round-robin) so drift on a shared machine hits every config equally
    times = {c: {k: [] for k in KERNELS} for c in cfgs}
    for r in range(a.runs):
        for k in KERNELS:
            for c in cfgs:
                t = time.perf_counter()
                subprocess.run([res[c][k]["exe"]], stdout=subprocess.DEVNULL)
                times[c][k].append(time.perf_counter() - t)
        print(f"timing round {r + 1}/{a.runs}", end="\r", flush=True)
    print()
    for c in cfgs:
        for k in KERNELS:
            v = times[c][k]
            res[c][k].update(best_ms=round(min(v) * 1e3, 1), median_ms=round(statistics.median(v) * 1e3, 1))
            del res[c][k]["exe"]

    meta = {"cpu": cpu_name(), "os": platform.platform(), "kernel": platform.release(),
            "gcc": first_line([a.gcc, "--version"]) if have_gcc else "n/a",
            "nasm": first_line(["nasm", "-v"]) if have_asm else "n/a",
            "kcs": first_line([kcs, "--version"]), "runs": a.runs, "skipped": skipped}
    tag = "" if IS_LINUX else "-" + ("windows" if IS_WIN else sys.platform)
    jpath = os.path.join(HERE, f"results{tag}.json")
    json.dump({"meta": meta, "results": res}, open(jpath, "w", encoding="utf-8"), indent=1)

    head = "| kernel | " + " | ".join(cfgs) + " |\n|---|" + "---:|" * len(cfgs) + "\n"
    rows = ""
    for k in KERNELS:
        best = min(res[c][k]["best_ms"] for c in cfgs)
        rows += f"| `{k}` | " + " | ".join(
            (f"**{res[c][k]['best_ms']:.0f}**" if res[c][k]["best_ms"] == best else f"{res[c][k]['best_ms']:.0f}") for c in cfgs) + " |\n"
    open(os.path.join(HERE, f"results{tag}.md"), "w", encoding="utf-8").write(head + rows)
    print(head + rows)
    print(f"wrote {jpath}")


if __name__ == "__main__":
    main()
