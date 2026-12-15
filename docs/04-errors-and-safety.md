# 4. Errors and safety

KingCobra has four mechanisms for things that go wrong, from "expected and recoverable" to "a bug":

| Mechanism | Use it for |
|---|---|
| `Result<T, E>` and `?` | failures a caller should handle (bad input, missing file, refused connection) |
| `try` / `catch` / `throw` | unwinding across many frames; error codes carried as an `int` or pointer |
| `assert`, `--check` traps | bugs: broken invariants, overflow, out-of-range index, division by zero |
| `defer` | releasing resources on every path out of a scope |

## Result and `?`

`Result<T, E>` holds either a value or an error. It is an ordinary struct (`ok`, `value`, `error`) defined in `lib/result.kc`, loaded automatically when a program mentions `Result`.

```kc run
fn half(x: int) -> Result<int, int> {
    if x % 2 != 0 { return Err(x); }            // the odd number is the error
    return Ok(x / 2);
}
fn quarter(x: int) -> Result<int, int> {
    let h = half(x)?;                            // on Err: return it from quarter at once
    return half(h);
}

fn main() -> int {
    var a = quarter(8);
    if !a.is_ok() || a.unwrap() != 2 { return 1; }
    var b = quarter(6);                          // 6 -> 3 -> odd
    if !b.is_err() || b.error != 3 { return 2; }
    if b.unwrap_or(-1) != -1 { return 3; }
    return 0;
}
```

| Member | Meaning |
|---|---|
| `Ok(v)`, `Err(e)` | construct (only in a `return` or an initialiser of a declared `Result` type) |
| `r.is_ok()`, `r.is_err()` | test |
| `r.unwrap()` | the value, or stop with an assertion failure if it is an `Err` |
| `r.expect("msg")` | like `unwrap` with your message |
| `r.unwrap_or(d)` | the value or a default |
| `r.value`, `r.error` | the fields |
| `expr?` | the value of an `Ok`; on `Err` the enclosing function returns that error. The function's own return type must be a `Result` with the same error type. Deferred code still runs |

Also `Result<T, E>.of(v)` and `.fail(e)` as explicit constructors. A `Result` can be inspected with [`match`](06-patterns-and-compile-time.md): `Ok(p)` and `Err(p)` patterns must both be covered.

## try, catch, throw

```kc run
fn parse(n: int) -> int {
    if n < 0 { throw n; }              // carries an int or a pointer
    return n * 2;
}
fn middle(n: int) -> int { return parse(n) + 1; }      // does not need to know

fn main() -> int {
    var got = 0;
    try { got = middle(5); } catch (e) { got = -1; }
    if got != 11 { return 1; }
    try { got = middle(-3); } catch (e) { got = e; }   // e is the thrown value
    if got != -3 { return 2; }
    return 0;
}
```

* `throw` unwinds to the nearest enclosing `catch`; there is no "finally" (use `defer`).
* `throw` does **not** run pending `defer`s of the frames it unwinds.
* `error("message")` builds a string error value: `throw error("bad");`.
* Inside tasks the handler chain is **per task** (2.10.1): `await` inside a `try` block is fine and two tasks can throw independently.
* An uncaught `throw` ends the program.

## defer

`defer stmt;` or `defer { ... }` runs when the enclosing block is left by falling off the end, `return`, `break` or `continue`, in last-in first-out order.

```kc run
var trace: int;
fn note(v: int) { trace = trace * 10 + v; }

fn work() {
    defer note(1);
    defer { note(2); }
    note(3);
}
fn main() -> int {
    work();
    return trace == 321 ? 0 : 1;      // 3 first, then the defers in reverse order
}
```

## assert

`assert(cond[, msg])` and `assert_eq(a, b[, msg])` print `file:line: assertion failed: msg` to standard error and end the program with exit status **65**.

## Checked arithmetic

Ordinary arithmetic wraps. When overflow must be detected, use explicit functions:

| Function | Result |
|---|---|
| `checked_add(a, b, &out)`, `checked_sub`, `checked_mul` | `true` and `*out = result`, or `false` if it overflowed (`*out` holds the wrapped value) |
| `wrapping_add(a, b)`, `wrapping_sub`, `wrapping_mul` | the wrapped result, stated explicitly |

```kc run
fn main() -> int {
    var r = 0;
    let max = 9223372036854775807;
    if !checked_add(1, 2, &r) || r != 3 { return 1; }
    if checked_add(max, 1, &r) { return 2; }            // overflow detected
    if wrapping_add(max, 1) != -max - 1 { return 3; }
    return 0;
}
```

## --check builds

`kcs --check prog.kc` makes the compiler insert run-time checks. A violated check prints the location and ends the program with exit status **101**.

| Option | Checks |
|---|---|
| `--check-overflow` | `+ - *` and negation on signed integers (not `u64`) |
| `--check-bounds` | indexing a fixed-size array; a constant out-of-range index is a compile error |
| `--check-div` | division and remainder by zero |
| `--check` | all three |

```
$ kcs --check app.kc -o app && ./app
app.kc:10: array index out of bounds (length 4) (program built with --check)
$ echo $?
101
```

Checks cost speed and size, so they are meant for debug and test builds (`flags = ["--check"]` in a `[profile.debug]` of `kcs.toml`). With `--check`, constant folding of arithmetic is switched off so that every operation is really checked. Pointer indexing is not bounds-checked (there is no length to check against). `--check` works on the x86-64 targets (Linux, Windows, macOS, flat); on RISC-V and AArch64 it is refused with an error. There, integer division by zero does not trap in ordinary builds.

## Compile-time errors

Every compiler error has a stable code, a caret, a one-line fix hint and a "did you mean" for misspelled names:

```
$ kcs prog.kc
prog.kc:3:12: error: cannot convert int to *int [KC0302]
   3 |     var p: *int = 5;
     |                   ^
     = help: use `as` between integers, floats and pointers (kcs explain KC0302)
```

`kcs explain KC0302` prints the meaning, an example and the fix; `kcs explain` lists every code. `-fdiagnostics-format=json` produces one JSON object per diagnostic for tools. `-Wall -Wextra -Wshadow` enable warnings and `-Werror` turns them into errors.
