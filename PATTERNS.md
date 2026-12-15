<p align="center">
  <a href="README.md">README</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="GRAMMAR.md">Grammar</a> ·
  <a href="#match">match</a> ·
  <a href="#exhaustive">Exhaustiveness</a> ·
  <a href="#const">const and const fn</a> ·
  <a href="#preprocessor">Preprocessor</a>
</p>

# Patterns and compile time

> Compiled and run with `kcs` 2.10.2.

## <a id="match"></a>match

`match (value) { pattern => result, ... }` is both a statement and an expression. Arms are tried **top to bottom**; the first pattern that matches (and whose guard holds) wins.

<!-- sync: examples/tutorial/16_patterns.kc -->
```rust
// match patterns, exhaustiveness, const fn and static_assert
enum Color { Red, Green, Blue }
struct Pt { x: int, y: int }

const fn square(x: int) -> int { return x * x; }
const fn fact(n: int) -> int { if (n <= 1) { return 1; } return n * fact(n - 1); }
const SIDE = square(4);                  // computed while compiling
const F10 = fact(10);
var cells: int[SIDE];                    // an array of 16 elements
static_assert(F10 == 3628800, "fact");

fn grade(n: int) -> int {
    return match (n) {
        ..0 => -1,                       // below zero
        0 => 0,
        1..=9 => 1,                      // 1 through 9
        10..100 => 2,                    // 10 through 99
        100 | 200 => 3,                  // alternatives
        k if k % 2 == 0 => 4,            // binding + guard
        _ => 5,
    };
}

fn where_is(p: Pt) -> int {
    return match (p) {
        Pt { x: 0, y: 0 } => 1,
        Pt { x: 0, y } => 10 + y,        // binds y
        Pt { x, y } if x == y => 30,
        _ => 99,
    };
}

fn warm(c: Color) -> int {
    return match (c) {                   // every member is named: no default arm needed
        Color.Red => 1,
        Color.Green | Color.Blue => 0,
    };
}

fn describe(r: Result<int, int>) -> int {
    match (r) {
        Ok(v) if v > 10 => { return 100 + v; }
        Ok(v) => { return v; }
        Err(e) => { return -e; }
    }
    return 0;
}

fn half(x: int) -> Result<int, int> {
    if (x % 2 != 0) { return Err(x); }
    return Ok(x / 2);
}

fn main() -> int {
    println("grades:", grade(-5), grade(0), grade(7), grade(50), grade(200), grade(300), grade(301));
    println("points:", where_is(Pt { x: 0, y: 0 }), where_is(Pt { x: 0, y: 5 }), where_is(Pt { x: 3, y: 3 }), where_is(Pt { x: 1, y: 2 }));
    println("colors:", warm(Color.Red), warm(Color.Blue));
    println("results:", describe(half(40)), describe(half(8)), describe(half(7)));
    cells[SIDE - 1] = F10 % 1000;
    println("const fn:", SIDE, F10, len(cells), cells[15]);
    return 0;
}
```

### Pattern forms

| Pattern | Matches |
|---|---|
| `_` | anything |
| `42`, `'a'`, `NAME`, `Color.Red` | a constant (literal, `const`, enum member; a `const fn` result works through a `const`) |
| `a..b` · `a..=b` · `..b` · `..=b` · `a..` | an integer range: `..` excludes the end, `..=` includes it, a missing bound is open |
| `p1 \| p2` | either pattern |
| `name` | anything; binds the value to `name` for that arm |
| `Ok(p)` · `Err(p)` | the two cases of a `Result`, with a sub-pattern |
| `Type { f: p, g }` | a struct: field `f` must match `p`; a bare `g` binds field `g` |
| `pattern if cond` | a guard, evaluated with the bindings in scope |

Patterns work on integers, characters, enums, `Result` and structs. Matching strings is not supported (use `strcmp`). The older `switch` statement still exists and **falls through** between cases like C; end a case with `break;`.

## <a id="exhaustive"></a>Exhaustiveness

| Matching on | Rule |
|---|---|
| an `enum`, used as a **value** | every member named, or end with `_` — otherwise a compile error |
| an `enum`, used as a **statement** | a missing member is a warning (`-Wmatch`, on by default) |
| a `Result` | both `Ok` and `Err`, or `_`: `error: ... does not cover Err(..)` |
| a struct | needs an arm that always matches |

A complete enum match needs no default arm, so adding a member to the enum points at every match that must handle it.

## <a id="const"></a>const, const fn, static_assert

A constant expression may use literals, earlier constants, `Enum.Member`, `sizeof` / `alignof` / `offsetof`, casts to integer types, every operator, `?:`, `&&`, `||` and calls to a **`const fn`**. Division by zero is a compile error. `static_assert(cond, "message");` works at top level and inside functions.

`const fn` declares an ordinary function that the compiler can **also run while compiling**: its result can initialise a `const`, size an array (`SIDE`, `cells` above) or appear in `static_assert`. It is still callable at run time.

What it may contain: integer parameters and locals, assignments and compound assignments, `++`/`--`, `if`/`else`, `while`, `do`, `for`, `break`/`continue`, `return`, and calls to const fns (itself included). Limits: defined **before** its first compile-time use; no pointers, strings, structs, arrays or I/O; recursion depth 200; 20 million steps (an infinite loop is a compile error, not a hang).

## <a id="preprocessor"></a>The preprocessor

A line-based preprocessor runs before parsing: `#define NAME text`, `#define F(a, b) ...` (with `#x` stringify, `a ## b` paste, `...`/`__VA_ARGS__`), `#undef`, `#ifdef`, `#ifndef`, `#if`, `#else`, `#endif`, `#include "file"`, `#error`, `__LINE__`, `__FILE__`. Predefined: `__WINDOWS__`, `__MACOS__`, `__LINUX__`, `__RISCV__`, `__AARCH64__`, `__BAREMETAL__`. `-DNAME=1` and `-UNAME` work from the command line. Macros are textual and unhygienic; prefer `const`, `const fn` and generics, which are type-checked. (A macro system beyond this is not implemented.)
