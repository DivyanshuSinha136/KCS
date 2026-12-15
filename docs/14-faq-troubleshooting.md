# 14. FAQ and troubleshooting

## Compiler errors

**`error: cannot convert int to *int [KC0302]`.** Pointers and integers never convert implicitly. Write `5 as *int` or `p as int`.

**`error: expression is not an lvalue [KC0304]` on `Point.new(1, 2).norm()`.** A method's `self` is a pointer, so the receiver must be addressable. Store the value first: `var p = Point.new(1, 2); p.norm();`.

**`` `?` needs the enclosing function to return a Result<T, E> ``.** `expr?` returns the error from the *current* function, so that function must itself return a `Result` with the same error type.

**`const initializer must be a constant expression [KC0901]`.** `const` and global initializers take constants only: numbers, characters, earlier constants, `sizeof`, `const fn` calls. A string `const` is not available; use a `let`/`var` global with a string initializer.

**`error: ... does not cover Err(..)` or `-Wmatch` warnings.** A `match` on a `Result` must handle both cases (or have `_`); a `match` on an enum must name every member. See [chapter 6](06-patterns-and-compile-time.md).

**`async/await ... need an x86-64 executable`.** async works for x86-64 Linux, Windows and macOS executables. It is not available for RISC-V, AArch64, flat images, shared libraries or object files.

**`async.kc ... was not found in the standard library`.** Older versions (before 2.9.1) read `lib/async.kc` from disk. Since 2.9.1 it is embedded in the compiler; update to the current `kcs`.

**`--check ... supported on x86-64 targets only`.** The run-time check build is not available for RISC-V and AArch64.

**`error: internal: ... [KC9901]`.** A compiler bug. Please keep the smallest program that triggers it.

**`kcs explain CODE`** gives the meaning, an example and the fix of any error code.

## Surprises

**My `switch` runs two cases.** `switch` falls through like C. End each case with `break;`, or use `match`.

**`x & 1 == 0` does not do what C does.** Here comparisons bind looser than `& | ^`, so it is `(x & 1) == 0` (the useful reading).

**A number changed after assigning it to a small type.** Narrowing silently truncates: `var a: u8 = 300;` stores 44. Use `checked_*` or `--check` for arithmetic; compare before converting.

**Overflow wraps around.** Build with `--check` while testing.

**`s1 == s2` on strings is false though the text is equal.** `==` compares the pointers. Use `strcmp(a, b) == 0`.

**An `async fn` rejects a struct parameter.** Pass a pointer to the struct (this is also how `Chan<T>` is passed: `*Chan<int>`).

**Tasks never run in parallel.** They are cooperative on one thread: a task that never awaits blocks all the others. Add `await yield;` in long loops, or move CPU work to `pool_run`.

**A timed-out `await ... timeout` task is still running.** The timeout only stops *waiting*; the task continues.

**`println` of a float prints `2.5` but `printf("%f")` prints `2.500000`.** `print` uses `%g` with six digits, like the interpreter; `printf` follows its format string.

## Run-time exit codes

| Status | Meaning |
|---|---|
| 65 | `assert` / `assert_eq` failed |
| 70 | double `free` |
| 101 | a `--check` trap (overflow, bounds, division by zero) |
| other | the value returned by `main` |

Windows shows these as `%ERRORLEVEL%`; a program that "prints nothing" (such as a test) returned its result there: `prog.exe` then `echo %ERRORLEVEL%` (PowerShell: `$LASTEXITCODE`).

## Platform notes

**Windows: `kcs` is not recognised.** Put the folder with `kcs.exe` on `PATH`, or call it by its path. In PowerShell, run `.\kcs.exe`.

**Windows: `cat`, `xxd` and other Unix tools are missing.** They are not needed to build or run anything; use `type` instead of `cat`.

**Windows: DNS names block the program for a moment.** Names go through `gethostbyname`, which is synchronous. IP addresses never block.

**Windows: UDP, IPv6, threads and async files return -38.** These parts of the toolkit are Linux and macOS only.

**macOS: "cannot be opened because the developer cannot be verified".** `xattr -d com.apple.quarantine kcs.macos` and, if needed, `codesign -s - kcs.macos`. `sh tests/macos_smoke.sh` runs a check on a real Mac; please report failures, because macOS was only tested on an emulated host.

**Linux: tests report `FAIL flat binary`.** That one check needs `xxd`; install it, or ignore it.

**The sandbox or container has no IPv6.** `udp6_open` returns `-97` (address family not supported). Use IPv4, or run where IPv6 is enabled.

## Performance

* Use `kcs build --release` or `-O1` for speed. `-O1` is the register-allocating optimizer; check `-fo1-report` to see whether your hot function was optimized or fell back to the stock generator (struct values, `defer`, generics, closures keep the stock code).
* `-mavx2`/`-march=native` for vector loops on AVX2 hardware.
* `-fgc-report` shows what was removed as unreachable.
* A debug (`-O0 -g`) or `--check` build is meant for development, not benchmarks.

## Getting help

* `kcs help <topic>`, `kcs explain <code>`, `kcs doctor`.
* The man page: `man kcs` after `make install`.
* Reproduce a problem with the smallest program, and include `kcs version`.
