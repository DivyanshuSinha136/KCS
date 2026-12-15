# 6. Patterns and compile time

## match

`match (value) { pattern => result, ... }` is both a statement and an expression. Arms are tried **top to bottom**; the first pattern that matches (and whose guard is true) wins.

```kc run
enum Color { Red, Green, Blue }

fn grade(n: int) -> int {
    return match (n) {
        ..0 => -1,                  // everything below 0
        0 => 0,
        1..=9 => 1,                 // 1 through 9
        10..100 => 2,               // 10 through 99
        100 | 200 => 3,             // alternatives
        k if k % 2 == 0 => 4,       // binds the value to k; the guard must hold
        _ => 5,                     // anything else
    };
}
fn kind(c: int) -> int {
    return match (c) { 'a'..='z' => 1, 'A'..='Z' => 2, '0'..='9' => 3, _ => 0 };
}
fn warm(c: Color) -> int {
    match (c) {                     // as a statement, arms may be blocks
        Color.Red => { return 1; }
        Color.Green | Color.Blue => { return 0; }
    }
    return -1;
}
fn main() -> int {
    if grade(-5) != -1 || grade(7) != 1 || grade(50) != 2 || grade(200) != 3 { return 1; }
    if grade(300) != 4 || grade(301) != 5 { return 2; }
    if kind('q') != 1 || kind('Q') != 2 || kind('7') != 3 || kind('!') != 0 { return 3; }
    if warm(Color.Red) != 1 || warm(Color.Blue) != 0 { return 4; }
    return 0;
}
```

### Pattern forms

| Pattern | Matches |
|---|---|
| `_` | anything |
| `42`, `'a'`, `NAME`, `Color.Red` | a constant (literals, `const`s, enum members) |
| `a..b`, `a..=b`, `..b`, `..=b`, `a..` | an integer range: `..` excludes the end, `..=` includes it; a missing bound is open |
| `p1 \| p2` | either pattern |
| `name` | anything; binds the value to `name` for the arm (and its guard) |
| `Ok(p)`, `Err(p)` | the two cases of a `Result`, with a sub-pattern |
| `Type { f: p, g }` | a struct: field `f` must match `p`; a bare `g` binds field `g` |
| `pattern if cond` | the pattern, and `cond` (a guard, evaluated with the bindings in scope) |

Patterns work on integers, characters, enums, `Result` and structs. Matching strings is not supported (compare with `strcmp`).

### Destructuring Results and structs

```kc run
struct Pt { x: int, y: int }

fn halve(x: int) -> Result<int, int> {
    if x % 2 != 0 { return Err(x); }
    return Ok(x / 2);
}
fn describe(r: Result<int, int>) -> int {
    match (r) {
        Ok(v) if v > 10 => { return 100 + v; }
        Ok(0) => { return 50; }
        Ok(v) => { return v; }
        Err(e) => { return -e; }
    }
    return 0;
}
fn where_is(p: Pt) -> int {
    return match (p) {
        Pt { x: 0, y: 0 } => 1,              // origin
        Pt { x: 0, y } => 10 + y,            // on the y axis; binds y
        Pt { x, y: 0 } => 20 + x,
        Pt { x, y } if x == y => 30,         // diagonal
        _ => 99,
    };
}
fn main() -> int {
    if describe(halve(40)) != 120 || describe(halve(0)) != 50 || describe(halve(8)) != 4 || describe(halve(7)) != -7 { return 1; }
    if where_is(Pt { x: 0, y: 0 }) != 1 || where_is(Pt { x: 0, y: 5 }) != 15 || where_is(Pt { x: 4, y: 0 }) != 24 { return 2; }
    if where_is(Pt { x: 3, y: 3 }) != 30 || where_is(Pt { x: 1, y: 2 }) != 99 { return 3; }
    return 0;
}
```

### Exhaustiveness

The compiler checks that a match cannot fall through unhandled:

| Matching on | Rule |
|---|---|
| an `enum` used as a **value** | every member must be named, or the match must end with `_` — otherwise an error |
| an `enum` used as a **statement** | a missing member is a warning (`-Wmatch`, on by default) |
| a `Result` | both `Ok` and `Err` must be covered, or `_`: `error: ... does not cover Err(..)` |
| a struct | needs an arm that always matches |
| integers | a value match needs a final `_` or binding arm |

A complete enum match needs no default arm. Adding a member to an enum therefore points you at every match that has to handle it.

There is also the older `switch` statement (`switch x { case 1: ... default: ... }`); it falls through between cases like C, so end a case with `break;`.

## Constants and compile-time evaluation

```kc run
const KB = 1024;
const SIZE = 4 * KB;
const MASK = (1 << 4) - 1;
var buffer: u8[SIZE];

static_assert(SIZE == 4096, "page size");
static_assert(sizeof(int) == 8 && MASK == 15, "word size");

fn main() -> int {
    buffer[SIZE - 1] = 7;
    return buffer[4095] == 7 ? 0 : 1;
}
```

A constant expression may use integer, character and boolean literals, earlier constants, `Enum.Member`, `sizeof`, `alignof`, `offsetof`, casts to integer types, every operator, `?:`, `&&`, `||`, and calls to `const fn`. Division by zero is a compile error.

`static_assert(cond[, "message"]);` works at top level and inside functions; a failed assertion stops the build with the message.

### const fn

`const fn` declares an ordinary function that the compiler can **also run while compiling**. Its result can then initialise a `const`, size an array, appear in `static_assert`, or be named in a pattern through a `const` (`const T = two();` then `T => ...`).

```kc run
const fn square(x: int) -> int { return x * x; }
const fn fact(n: int) -> int { if n <= 1 { return 1; } return n * fact(n - 1); }
const fn gcd(a: int, b: int) -> int {
    while b != 0 { let t = a % b; a = b; b = t; }
    return a;
}
const fn popcount(x: int) -> int {
    var c = 0;
    while x != 0 { c += x & 1; x >>= 1; }
    return c;
}

const N = square(5) + 1;                 // 26
const FACT10 = fact(10);                 // 3628800
var table: int[square(4)];               // 16 elements
static_assert(gcd(48, 18) == 6, "gcd");
static_assert(popcount(255) == 8, "popcount");

fn main() -> int {
    match (square(7)) { 49 => { } _ => { return 1; } }      // still an ordinary function at run time
    table[15] = 1;
    return N == 26 && FACT10 == 3628800 ? 0 : 2;
}
```

What a const fn may contain: integer parameters and locals (`let`/`var`), assignment and compound assignment, `++`/`--`, `if`/`else`, `while`, `do`, `for`, `break`/`continue`, `return`, and calls to other const fns (including itself). Limits: it must be defined **before** its first compile-time use; no pointers, strings, structs, arrays or I/O inside; recursion depth 200; 20 million evaluation steps (an infinite loop is reported as an error, not a hang). If a call cannot be evaluated at compile time, the compile fails with the reason when a constant is required, and the call simply happens at run time otherwise.

## The preprocessor

A line-based preprocessor runs before parsing.

| Directive | Meaning |
|---|---|
| `#define NAME text` | object-like macro |
| `#define SQ(x) ((x) * (x))` | function-like macro; `#x` stringifies, `a ## b` pastes, `(f, ...)` with `__VA_ARGS__` is variadic, a trailing `\` continues the line |
| `#undef NAME` | remove |
| `#ifdef`, `#ifndef`, `#if`, `#else`, `#endif` | conditional compilation; `#if` understands `defined()`, `!`, `&&`, `\|\|`, numbers and macros |
| `#include "file"` | textual include |
| `#error text` | stop with a message |
| `__LINE__`, `__FILE__` | position |

```kc run
#define SQ(x) ((x) * (x))
#define CAT(a, b) a##b
#define STR(x) #x

fn main() -> int {
    var CAT(ab, cd) = SQ(1 + 2);
    #ifdef __WINDOWS__
    let host = 1;
    #else
    let host = 0;
    #endif
    return (abcd == 9 && strcmp(STR(hi), "hi") == 0 && host >= 0) ? 0 : 1;
}
```

Predefined macros: `__WINDOWS__`, `__MACOS__`, `__LINUX__`, `__RISCV__`, `__RISCV_XLEN__`, `__AARCH64__`, `__BAREMETAL__`. Macros are textual; prefer `const`, `const fn` and generics when you can, since they are type-checked. Define from the command line with `-DNAME=1` and `-UNAME`.
