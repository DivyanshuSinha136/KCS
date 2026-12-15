# 2. Language tour

A fast, example-driven pass over the whole language. Each topic has a chapter of its own later; the formal rules are in the [grammar](GRAMMAR.md).

## Values, variables, constants

```kc run
const LIMIT = 10;                 // compile-time constant
var total: int = 0;               // mutable global

fn main() -> int {
    let a = 5;                    // let: cannot be reassigned
    var b = 7;                    // var: can
    b += a;
    let ratio: float = 2.5;
    let name = "kobra";
    let ok: bool = b > LIMIT;
    total = b;
    println(a, b, ratio, name, ok, total);
    if total != 12 { return 1; }
    return 0;
}
```

* `int` is a 64-bit signed integer. Other integer types: `i8 i16 i32 i64 u8 u16 u32 u64 isize usize`. Floating point: `float`/`f64`/`double` (IEEE double) and `f32` (a storage type).
* Locals are zero-initialised. Strings are NUL-terminated byte pointers (`*u8`, also spelled `string`).
* `println(a, b, ...)` prints its arguments separated by a space; the *static type* of each argument picks the format. `f"x = {x + 1}"` builds a string.

## Functions

```kc run
fn add(a: int, b: int = 10) -> int { return a + b; }          // default argument
fn sum_all(first: int, ...rest: int) -> int {                  // variable number of arguments
    var s = first;
    for (x in rest) { s += x; }
    return s;
}
fn biggest<T>(a: T, b: T) -> T { if a > b { return a; } return b; }   // generic: one copy per type used

fn main() -> int {
    let twice = fn(x: int) -> int { return x * 2; };           // a lambda; captures by value
    if add(1) != 11 || add(1, 2) != 3 { return 1; }
    if sum_all(1, 2, 3, 4) != 10 { return 2; }
    if biggest(3, 9) != 9 || twice(21) != 42 { return 3; }
    return 0;
}
```

## Control flow

Parentheses around conditions are optional. `for` has four forms; `switch` falls through like C; `loop` is an infinite loop. Labels let `break`/`continue` leave nested loops.

```kc run
fn main() -> int {
    var n = 0;
    for i in 0..5 { n += i; }                       // 0,1,2,3,4
    var arr: int[3] = [10, 20, 30];
    for i, x in arr { n += i * x; }                 // index and value
    for (var i = 0, j = 9; i < j; i++, j--) { n++; }
    while n < 100 { n *= 2; }
    loop { n++; if n % 7 == 0 { break; } }
    outer: for (var a = 0; a < 3; a++) {
        for (var b = 0; b < 3; b++) { if b == 1 { continue outer; } n++; }
    }
    switch n % 3 { case 0: n += 1; break; case 1: n += 2; break; default: n += 3; }
    return n > 0 ? 0 : 1;
}
```

## Structs, enums, methods

```kc run
enum Color { Red, Green = 5, Blue }
struct Point { x: int, y: int }

impl Point {
    fn new(x: int, y: int) -> Point { return Point { x: x, y: y }; }
    fn dist1(self) -> int { return self->x + self->y; }      // self is a pointer
    fn shift(self, d: int) { self->x += d; }
}

fn main() -> int {
    var p = Point.new(1, 2);
    p.shift(10);
    if p.dist1() != 13 { return 1; }
    if Color.Blue != 6 { return 2; }
    return 0;
}
```

A method call needs an addressable receiver (a variable, field or array element), because `self` is a pointer.

## Errors

```kc run
fn parse_digit(c: int) -> Result<int, int> {
    if c < '0' || c > '9' { return Err(c); }
    return Ok(c - '0');
}
fn two_digits(a: int, b: int) -> Result<int, int> {
    let x = parse_digit(a)?;              // returns the Err from this function at once
    let y = parse_digit(b)?;
    return Ok(x * 10 + y);
}
fn main() -> int {
    var r = two_digits('4', '2');
    if !r.is_ok() || r.unwrap() != 42 { return 1; }
    var bad = two_digits('4', 'x');
    if !bad.is_err() { return 2; }
    return 0;
}
```

`defer` runs code when the scope ends, `try`/`catch`/`throw` unwinds, `assert` stops the program. See [chapter 4](04-errors-and-safety.md).

## Pattern matching

```kc run
fn grade(n: int) -> int {
    return match (n) {
        ..0 => -1,                 // below zero
        0 => 0,
        1..=9 => 1,                // 1 through 9
        k if k % 2 == 0 => 2,      // a binding with a guard
        _ => 3,
    };
}
fn main() -> int {
    if grade(-4) != -1 || grade(5) != 1 || grade(12) != 2 || grade(13) != 3 { return 1; }
    return 0;
}
```

More in [chapter 6](06-patterns-and-compile-time.md).

## Tasks and the network

```kc check
async fn echo(c: int) {
    var buf: u8[1024];
    loop {
        let n = await recv c, buf, 1024;
        if n <= 0 { break; }
        await send c, buf, n;
    }
    close c;
}
async fn main() -> int {
    let srv = listen 8080;
    loop { let c = await accept srv; echo(c); }
}
```

`async fn` creates cooperative tasks, `await` suspends one until a result or I/O is ready. See [chapter 7](07-async-and-networking.md).

## Modules

```
import "geometry.kc";                        // names become global
import "geometry.kc" as g;                   // g.Point, g.area(...)
import { area, Point as P } from "geometry.kc";
```

See [chapter 5](05-modules-and-packages.md).

## Compile-time computation

```kc run
const fn fib(n: int) -> int {
    var a = 0; var b = 1;
    for (var i = 0; i < n; i++) { let t = a + b; a = b; b = t; }
    return a;
}
const FIB20 = fib(20);                       // computed while compiling
var table: int[fib(6)];                      // array of 8 elements
static_assert(FIB20 == 6765, "fib");

fn main() -> int { return table[7] == 0 && FIB20 == 6765 ? 0 : 1; }
```

## Where the language differs from C

* `switch` falls through (like C), but conditions need no parentheses and `match` is available.
* Comparisons bind **looser** than `&`, `|`, `^`: `x & 1 == 0` means `(x & 1) == 0`.
* `>>` is an arithmetic shift, `>>>` a logical one.
* Struct methods receive `self` as a pointer.
* Locals start at zero.
* There is no implicit conversion between pointer and integer; write `as`.
