<p align="center">
  <img src="docs/assets/tutorial/roadmap.svg" alt="Learning path: fourteen chapters from Hello to a tiny VM" width="900">
</p>

# The KingCobra Language — a hands-on tutorial

KingCobra is the language **KCS** compiles — and the language KCS itself is written in. It looks like a small, tidy C with a few modern conveniences
(`fn`, `match`, `impl`, generics, f-strings, `defer`), and it compiles straight to machine code with no runtime underneath.

This tutorial takes you from `println("Hello")` to a working bytecode VM in fourteen short chapters. If you have written C, Go, Rust or Java you
will feel at home within a page; if this is your first language, the diagrams are there for you.

> **Every program in this tutorial is a real file** in [`examples/tutorial/`](examples/tutorial/), and every output block was produced by running it.
> `sh examples/tutorial/check.sh` recompiles all of them and compares the output, so nothing here can quietly go stale.
> Every fact in the diagrams (sizes, offsets, operator order, the VM trace) was measured against `kcs 2.6.0`; chapter 15 and every program were re-run with 2.10.2.

**What you need:** the `kcs` binary (`bin/kcs` in this repository; see the [README](README.md#quick-start)) on Linux x86-64. Chapter 12 uses Linux system calls;
everything else also works for the other [targets](README.md#targets). To run any example:

```sh
kcs examples/tutorial/01_hello.kc -o hello && ./hello
```

**Contents**

| [1 · Hello](#1--hello) | [2 · Values](#2--values-and-types) | [3 · Operators](#3--operators) | [4 · Control flow](#4--control-flow) |
|---|---|---|---|
| [5 · Functions](#5--functions) | [6 · Memory](#6--arrays-pointers-and-strings) | [7 · Structs](#7--structs-enums-and-unions) | [8 · Generics](#8--generics) |
| [9 · Errors](#9--cleanup-and-errors) | [10 · The heap](#10--the-heap) | [11 · Macros](#11--the-preprocessor) | [12 · Systems](#12--talking-to-the-machine) |
| [13 · Modules](#13--modules) | [14 · A tiny VM](#14--putting-it-together-a-tiny-vm) | [Pitfalls](#pitfalls-for-people-coming-from-other-languages) | [Next steps](#where-to-go-next) |

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

## 1 · Hello

<p align="center"><img src="docs/assets/tutorial/anatomy.svg" alt="The hello-world program with each token highlighted and explained in turn" width="900"></p>

<!-- sync: examples/tutorial/01_hello.kc -->
```rust
// Every program starts at main(). Its return value becomes the process exit status.
fn main() -> int {
    println("Hello, KingCobra!");
    return 0;
}
```

Output:

```text
Hello, KingCobra!
```

* A program is a set of **functions**. Execution starts at `main`.
* `fn name(parameters) -> type { … }` declares a function. `main` returns an `int`, which becomes the **exit status** of the process: `0` means success.
  (Try `return 3;`, then `./hello; echo $?`.)
* Statements end with `;`. Comments are `// to end of line` or `/* a block */`.
* `println` is a **built-in**: it prints its arguments separated by spaces, then a newline. It is not a library call — the compiler knows it, and only
  emits the code a program really uses. That is why this program is a complete 4 KB executable.

For anything bigger than one file, `kcs new myapp` creates a project (`kcs.toml`, `src/main.kc`, a test) and `kcs run` builds and runs it.

## 2 · Values and types

<p align="center"><img src="docs/assets/tutorial/types.svg" alt="Byte sizes of the integer types and a u8 counter wrapping from 255 to 0" width="900"></p>

<!-- sync: examples/tutorial/02_values.kc -->
```rust
const LIMIT = 100;                       // compile-time constant

fn main() -> int {
    let name = "cobra";                  // let and var are the same to kcs; let says "I will not reassign this"
    var count = 0;                       // var: can change
    var small: u8 = 250;                 // an explicit type
    var zero: int;                       // locals always start at zero

    count += 5;
    small += 10;                         // 8-bit arithmetic wraps: 260 -> 4
    let ratio = 7.0 / 2.0;
    let ok = count < LIMIT && small < 10;

    println(name, count, small, ratio, ok, zero);
    println(sizeof(int), sizeof(u8), sizeof(i32), sizeof(float));
    println(typeof(count), typeof(ratio), typeof(name), typeof(ok));
    return 0;
}
```

Output:

```text
cobra 5 4 3.5 true 0
8 1 4 8
int float string bool
```

* **`var`** declares a variable and **`let`** declares one you do not intend to change. *The compiler treats the two identically* — `let x = 1; x = 2;` compiles — so
  `let` is a promise you make to the reader, not one `kcs` checks for you.
* Locals are **zero-initialised**: `var zero: int;` is `0`, a pointer is `null`, a `bool` is `false`.
* Types are what the diagram shows: `int` is 64-bit signed, `u8`/`i8`/`u16`/`i16`/`i32`/`u32`/`u64` are what they say, `float` is a 64-bit IEEE double (`f32` is a
  32-bit storage type), `bool` is one byte, and every pointer — including `string`, which is a pointer to NUL-terminated bytes (`*u8`) — is 8 bytes.
* Arithmetic is done **at the variable's width and wraps**, exactly like C: `250 + 10` in a `u8` is `4`.
* `const NAME = expr;` is a compile-time **integer** constant. (A `const` float is rejected with `KC0901`; use a global `var` or a `#define`.)
* `typeof(x)` and `sizeof(T)` tell you what you have.

Number and string literals have a few more forms:

<!-- sync: examples/tutorial/02b_literals.kc -->
```rust
const A = 40 + 2;                        // const: an integer constant expression, evaluated at compile time
const B = A * 2;

fn main() -> int {
    // number and character literals
    println(0xFF, 0b1010, 1_000_000, 'A', 1e3, 2.5e-1);
    println(A, B, true, false);

    // strings: escapes, conversions, formatting. There is no `+` for strings.
    let t = "tab\there, \"quoted\", back\\slash";
    println(t);
    println(int("42") + 1, float("2.5") * 2, strcat(str(7), "!"));
    println(f"{1 + 2} and {A} and {B * 2}");
    printf("%5d|%-5d|%05.1f|%x\n", 42, 42, 3.14159, 255);
    return 0;
}
```

Output:

```text
255 10 1000000 65 1000 0.25
42 84 true false
tab	here, "quoted", back\slash
43 5 7!
3 and 42 and 168
   42|42   |003.1|ff
```

* Integer literals: decimal, `0xFF`, `0b1010`, with `_` separators. There is **no octal literal** — `017` is seventeen.
* `'A'` is the integer `65`. `true` and `false` are `bool`.
* Strings are `*u8` pointers to bytes, **not** objects: there is no `+` for strings (it is a type error). Build text with `strcat`, an f-string, or `printf`.
* `f"…{expression}…"` formats any expression with the same rules as `print`. `int("42")`, `float("2.5")`, `str(7)` convert in either direction.

## 3 · Operators

<p align="center"><img src="docs/assets/tutorial/precedence.svg" alt="Operator precedence ladder, tightest first, highlighting that & ^ | bind tighter than == and <" width="900"></p>

<!-- sync: examples/tutorial/03_operators.kc -->
```rust
fn main() -> int {
    let n = 12;

    // Comparisons bind LOOSER than & | ^ (unlike C), so no parentheses are needed:
    println(n & 1 == 0);                 // (n & 1) == 0  ->  true

    // Arithmetic and shifts
    println(7 / 2, 7 % 2, -7 / 2, 7.0 / 2.0);
    println(-8 >> 1, -8 >>> 60);         // >> keeps the sign, >>> shifts in zeros

    // Conversions are explicit
    println(3.9 as int, 300 as u8, 65 as u8);

    // Conditional, and "value or default"
    println(n > 10 ? "big" : "small");
    var missing = 0;
    println(missing ?? 42, n ?? 42);     // a ?? b is b when a is zero/null

    // Compound assignment, ++ and --
    var i = 5;
    i *= 3; i++; i -= 1;
    println(i);
    return 0;
}
```

Output:

```text
true
3 1 -3 3.5
-4 15
3 44 65
big
42 12
15
```

* Arithmetic: `+ - * / %`. Integer `/` truncates toward zero (`-7 / 2` is `-3`); use `7.0 / 2.0` — or `idiv` for floor division — when you mean otherwise.
* Shifts: `<<`, `>>` (keeps the sign) and `>>>` (always shifts in zeros).
* **The one that differs from C:** `& ^ |` bind *tighter* than comparisons. So `n & 1 == 0` means `(n & 1) == 0`. No more parenthesis soup for flag tests.
* `as` converts explicitly: `3.9 as int` is `3`, `300 as u8` is `44`. When the compiler cannot convert on its own it says so (`KC0302`) and suggests `as`.
* `c ? a : b` is the conditional; `a ?? b` gives `b` when `a` is zero or null. Mixing `??` with `&&`/`||` is easy to misread — add parentheses.
* Compound assignments (`+= -= *= …`) and `++`/`--` work as in C.

## 4 · Control flow

<p align="center"><img src="docs/assets/tutorial/flow.svg" alt="A token travels through a for loop: test, body, increment, test, until the test fails" width="900"></p>

<!-- sync: examples/tutorial/04_control.kc -->
```rust
enum Level { Low, Mid, High }

fn describe(l: Level) -> string {
    return match (l) {
        Level.Low => "low",
        Level.Mid | Level.High => "not low",
        _ => "?",                // a match used as a value must be exhaustive
    };
}

fn main() -> int {
    // if / else if / else
    let t = 23;
    if (t < 10) { println("cold"); } else if (t < 25) { println("mild"); } else { println("hot"); }

    // while and do-while
    var n = 1;
    while (n < 100) { n *= 3; }
    println("first power of 3 over 100:", n);
    do { n -= 50; } while (n > 0);
    println("after do-while:", n);

    // for over a range (end is exclusive), an array, and a string
    var sum = 0;
    for (i in 0..5) { sum += i; }
    println("sum 0..5 =", sum);

    var fib: int[6] = [1, 1, 2, 3, 5, 8];
    for (i, x in fib) { if (i % 2 == 0) { printf("%d ", x); } }      // every other element
    println();
    for (ch in "kcs") { putchar(ch); putchar('.'); }                 // a char is its byte value
    println();

    // labeled loops
    outer: for (a in 1..10) {
        for (b in 1..10) {
            if (a * b == 42) { println("found", a, "*", b); break outer; }
        }
    }

    // switch falls through like C unless you break; match is an expression with no fall-through
    switch (t % 3) {
        case 2: println("remainder 2");
        case 1: println("...fell through into case 1"); break;
        default: println("remainder 0");
    }
    println(describe(Level.Mid), describe(Level.Low));
    let word = match (t % 4) { 0 => "zero", 1 | 2 => "one-or-two", _ => "three" };
    println(word);
    return 0;
}
```

Output:

```text
mild
first power of 3 over 100: 243
after do-while: -7
sum 0..5 = 10
1 2 5 
k.c.s.
found 6 * 7
remainder 2
...fell through into case 1
not low low
three
```

* `if … else if … else`, `while`, and `do … while` are as in C; the parentheses around conditions are required, the braces too.
* **`for (i in a..b)`** counts from `a` up to **`b - 1`** — the end is exclusive. `for (x in array)`, `for (i, x in array)` and `for (ch in "text")` iterate collections
  (a `ch` is the byte's integer value, so `putchar(ch)` prints it).
* **Labels** name a loop so `break outer;` / `continue outer;` can leave several levels at once.
* **`switch`** compares integers and **falls through** from one `case` to the next unless you `break` — as in C. The output above shows it: `remainder 2` runs straight on into case 1.
* **`match`** is the safe version: no fall-through, `a | b` combines patterns, and `_` is the catch-all. Used as a *value* (`return match … ;`) it must be **exhaustive**, and the
  compiler insists on the `_` arm (`KC0503`). It works on integers, characters and enums.

## 5 · Functions

<p align="center"><img src="docs/assets/tutorial/callstack.svg" alt="Four stack frames for fact(4) pushed and then returning 1, 2, 6 and 24" width="900"></p>

<!-- sync: examples/tutorial/05_functions.kc -->
```rust
fn square(x: int) -> int { return x * x; }

// default arguments: the caller supplies the value
fn greet(name: string, punct: string = "!") { println(f"hello, {name}{punct}"); }

// ...rest parameters: rest is a pointer that knows its length
fn total(first: int, ...rest: int) -> int {
    var s = first;
    for (x in rest) { s += x; }
    return s;
}

fn fact(n: int) -> int { return n <= 1 ? 1 : n * fact(n - 1); }

// functions are values
fn apply_twice(f: fn(int) -> int, x: int) -> int { return f(f(x)); }

fn main() -> int {
    println(square(12), fact(10));
    greet("world");
    greet("world", "?");
    println(total(1), total(1, 2, 3, 4));

    println(apply_twice(square, 3));                       // a named function
    println(apply_twice(fn(x: int) -> int { return x + 7; }, 1));   // a lambda

    let bonus = 100;                                       // closures capture by value
    let add_bonus = fn(x: int) -> int { return x + bonus; };
    println(add_bonus(5));

    var base = 1;
    let snapshot = fn(x: int) -> int { return x + base; };
    base = 50;                                             // too late: the closure already copied base = 1
    println(snapshot(0), base);
    var n = 10;
    let counter = fn() -> int { n = n + 1; return n; };    // it counts on its own copy of n
    println(counter(), counter(), n);
    return 0;
}
```

Output:

```text
144 3628800
hello, world!
hello, world?
1 10
81
15
105
1 50
11 12 10
```

* **Default arguments** (`punct: string = "!"`) are filled in by the caller, so adding one to an existing function never breaks callers.
* **`...rest`** collects extra arguments: `rest` knows its own length, so `for (x in rest)` just works. `total(1)` and `total(1, 2, 3, 4)` are both fine.
* **Recursion** is ordinary: every call gets its own frame (see the diagram), so each `n` is its own variable.
* **Functions are values.** A parameter of type `fn(int) -> int` accepts a named function or a **lambda** `fn(x: int) -> int { … }`.
* **Closures capture by value.** A lambda copies the variables it uses *when it is created*: `snapshot` still sees `base = 1` after `base` becomes `50`, and `counter` increments
  its *own* copy of `n`, leaving the original at `10`. Only integers, bools, floats, pointers and functions can be captured.

## 6 · Arrays, pointers and strings

<p align="center"><img src="docs/assets/tutorial/memory.svg" alt="A pointer steps along an array of five ints, reads two cells, writes the fourth and reads the last" width="900"></p>

<!-- sync: examples/tutorial/06_memory.kc -->
```rust
fn main() -> int {
    // Fixed arrays live on the stack. Literals infer their size.
    var a: int[5] = [10, 20, 30, 40, 50];
    a[2] = 99;
    println(a, len(a));

    // A pointer is an address; arithmetic scales by the element size.
    let p = &a[0];
    println(*p, *(p + 1), p[4]);
    *(p + 3) = 7;
    println(a);

    // Strings are NUL-terminated bytes (*u8). Slicing copies.
    let s = "kingcobra";
    println(len(s), s[0..4], s[4..], toupper(s));
    println(strstr(s, "cobra"), strchr(s, 'o'));

    // The heap: alloc returns zeroed memory, you free it.
    let h = alloc(4 * sizeof(int)) as *int;
    for (i in 0..4) { h[i] = i * i; }
    println(h[0], h[1], h[2], h[3]);
    free(h);

    // Destructuring
    let [x, y, ...rest] = a;
    println(x, y, rest);
    return 0;
}
```

Output:

```text
[10, 20, 99, 40, 50] 5
10 20 50
[10, 20, 99, 7, 50]
9 king cobra KINGCOBRA
4 5
0 1 4 9
10 20 [99, 7, 50]
```

* **Arrays have a fixed size** that is part of their type: `var a: int[5] = [10, 20, 30, 40, 50];`. Declare them with the type — `let a = [1, 2, 3];` is rejected
  ("an array declaration needs an explicit type"). `len(a)` is known at compile time and `print` shows `[10, 20, 99, 40, 50]`.
* **A pointer** holds an address. `&a[0]` takes one, `*p` follows it, and `p + 1` moves by **one element**, not one byte — `p[i]` is shorthand for `*(p + i)`.
* **Strings** are NUL-terminated bytes. `len(s)`, `toupper(s)`, `strstr(s, "cobra")` (an *index*, or `-1`) and the rest of the C-style library are built in. **Slices** such as `s[0..4]` and `s[4..]` return a *copy*.
* **`alloc(n)`** returns `n` bytes of zeroed heap memory; cast it to the pointer type you want and `free` it when you are done (next chapters).
* **Destructuring**: `let [x, y, ...rest] = a;` pulls elements out of an array in one statement.

## 7 · Structs, enums and unions

<p align="center"><img src="docs/assets/tutorial/structs.svg" alt="Byte layouts of struct Point (16 bytes), packed struct Header (4 bytes) and union Bits (4 bytes with two views)" width="900"></p>

<!-- sync: examples/tutorial/07_structs.kc -->
```rust
struct Point { x: int, y: int }

impl Point {
    fn manhattan(self) -> int { return abs(self.x) + abs(self.y); }
    fn shift(self, dx: int, dy: int) { self.x += dx; self.y += dy; }   // self is a pointer: this mutates
    fn origin() -> Point { return Point { x: 0, y: 0 }; }              // no self: Point.origin()
}

struct Rect { min: Point, max: Point }

fn area(r: Rect) -> int { return (r.max.x - r.min.x) * (r.max.y - r.min.y); }   // structs pass by value

enum Color { Red, Green = 5, Blue }

union Bits { whole: u32, bytes: u8[4] }

packed struct Header { kind: u8, len: u16, flags: u8 }

fn main() -> int {
    var p = Point { x: 3, y: -4 };
    println(p, p.manhattan());
    p.shift(10, 10);
    let o = Point.origin();
    println(p, o);

    let r = Rect { min: Point { x: 1, y: 1 }, max: Point { x: 5, y: 4 } };
    println(area(r), r);

    println(Color.Red as int, Color.Green as int, Color.Blue as int);

    var b: Bits;
    b.whole = 0x01020304;
    println(b.bytes[0], b.bytes[3]);                   // little endian: the same four bytes, two views

    println(sizeof(Point), sizeof(Header), offsetof(Header, len));
    let {x, y: height} = p;                            // destructure a struct
    println(x, height);
    return 0;
}
```

Output:

```text
Point { x: 3, y: -4 } 7
Point { x: 13, y: 6 } Point { x: 0, y: 0 }
12 Rect { min: Point { x: 1, y: 1 }, max: Point { x: 5, y: 4 } }
0 5 6
4 1
16 4 1
13 6
```

* **`struct`** groups fields. Struct values are copied on assignment and passed or returned **by value**; `println(p)` prints them in full.
* **`impl Type { fn … }`** adds methods. Inside, **`self` is a pointer**, so `self.x += dx` changes the caller's struct. A function without `self` is called as `Point.origin()`.
* **`enum`** gives names to integers (`Red, Green = 5, Blue` → `0, 5, 6`) and plugs straight into `match`.
* **`union`** overlays fields on the same bytes — here a `u32` and four `u8`s, which also shows that the target is little-endian.
* **`packed struct`** has no padding between fields. `sizeof` and `offsetof` tell you the truth (the diagram's numbers come from exactly those calls), which is what you want for
  file formats, network headers and hardware registers.

## 8 · Generics

<!-- sync: examples/tutorial/08_generics.kc -->
```rust
fn largest<T>(a: T, b: T) -> T { return a > b ? a : b; }

struct Pair<T> { a: T, b: T }

impl Pair<T> {
    fn sum(self) -> T { return self.a + self.b; }
    fn swap(self) { let t = self.a; self.a = self.b; self.b = t; }
}

fn first<T>(p: *Pair<T>) -> T { return p.a; }

fn main() -> int {
    println(largest(3, 9), largest(2.5, 1.5));          // T is inferred: two instances are compiled

    var pi = Pair<int> { a: 20, b: 22 };
    var pf = Pair<float> { a: 1.5, b: 2.0 };
    println(pi.sum(), pf.sum());
    pi.swap();
    println(pi, first(&pi));
    return 0;
}
```

Output:

```text
9 2.5
42 3.5
Pair<int> { a: 22, b: 20 } 22
```

* `fn largest<T>(a: T, b: T) -> T` is written once; the compiler **infers `T`** at each call and compiles a separate, fully specialised copy per type — no boxing, no runtime cost.
* Structs can be generic too: `Pair<int>` and `Pair<float>` are two distinct types (that is why `print` shows `Pair<int> { … }`), and methods are compiled only when you call them.
* `first(&pi)` shows a generic function taking a pointer to a generic struct.

## 9 · Cleanup and errors

<p align="center"><img src="docs/assets/tutorial/errors.svg" alt="Two deferred statements run in reverse order at scope exit, and a throw jumps over code to its catch" width="900"></p>

<!-- sync: examples/tutorial/09_errors.kc -->
```rust
fn parse_digit(c: int) -> int {
    if (c < '0' || c > '9') { throw 1000 + c; }          // throw carries an int
    return c - '0';
}

fn sum_digits(s: string) -> int {
    var total = 0;
    for (ch in s) { total += parse_digit(ch); }
    return total;
}

fn main() -> int {
    // defer runs when the scope exits, last-in first-out
    {
        defer println("closed the file");
        defer println("flushed the buffer");
        println("working...");
    }

    try {
        println(sum_digits("2024"));
        println(sum_digits("20x4"));
        println("not reached");
    } catch (e) {
        println("caught error code", e);
    }

    assert(1 + 1 == 2, "arithmetic still works");
    assert_eq(sum_digits("99"), 18);
    return 0;
}
```

Output:

```text
working...
flushed the buffer
closed the file
8
caught error code 1120
```

* **`defer stmt;`** schedules `stmt` to run when the enclosing scope ends, **last in, first out** — the natural way to pair "open" with "close" without nesting.
* **`try { … } catch (e) { … }`** with **`throw value;`**: a throw jumps out of any number of calls to the nearest `catch`, skipping the code in between. The thrown value is an `int` or a pointer
  (`throw 1000 + c` becomes `e == 1120` for `'x'`).
* In `kcs`, a `throw` **does not run pending `defer`s** while it unwinds, so release resources before you throw (or catch close to the failure).
* **`assert(cond, msg)`** and **`assert_eq(a, b)`** end the program with exit status `65` and a `file:line` message when they fail. They are cheap — leave them in.

## 10 · The heap

<p align="center"><img src="docs/assets/tutorial/heap.svg" alt="Five linked-list nodes are allocated, traversed and freed; an extra 64-byte block is reported as a leak" width="900"></p>

<!-- sync: examples/tutorial/10_heap.kc -->
```rust
struct Node { value: int, next: *Node }

fn push(head: *Node, v: int) -> *Node {
    let n = alloc(sizeof(Node)) as *Node;      // zeroed memory
    n.value = v;
    n.next = head;
    return n;
}

fn main() -> int {
    var list: *Node = null;
    for (i in 1..6) { list = push(list, i * i); }

    var cur = list;
    while (cur != null) { printf("%d ", cur.value); cur = cur.next; }
    println();

    // free every node...
    while (list != null) { let nxt = list.next; free(list); list = nxt; }

    // ...and the allocator tells you if you forgot something
    let leak = alloc(64);
    let st = mem_stats();
    println("bytes still in use:", st.heap_bytes_in_use);
    mem_report();
    return 0;
}
```

Output:

```text
25 16 9 4 1 
bytes still in use: 64
kingcobra: memory report
  leaked blocks (allocated, never freed): 1 block(s), 64 byte(s)
```

* `alloc(sizeof(Node)) as *Node` gives a zeroed node; `n.value` and `n.next` work through the pointer (`->` is accepted too). `null` is the empty pointer.
* Every node must be `free`d exactly once. **The allocator checks you**: a double `free` is detected (exit status `70`), freed blocks wait in a **quarantine** so `is_freed(p)` still answers
  "is this dangling?", and `mem_report()` lists **leaked blocks** — here the 64-byte `alloc` we deliberately forgot.
* `mem_stats()` returns a struct of allocator counters; the example prints one stable field of it.

## 11 · The preprocessor

<p align="center"><img src="docs/assets/tutorial/macros.svg" alt="SQUARE(3 + 4) expands to ((3 + 4) * (3 + 4)) which prints 49; an #if keeps one branch" width="900"></p>

<!-- sync: examples/tutorial/11_macros.kc -->
```rust
#define SQUARE(x) ((x) * (x))
#define NAME "kcs"
#define DEBUG 1
#define LOG(fmt, ...) printf("[" NAME "] " fmt "\n", __VA_ARGS__)

fn main() -> int {
    println(SQUARE(3 + 4));                       // ((3 + 4) * (3 + 4))
    LOG("value=%d line=%d", SQUARE(5), __LINE__);
#if DEBUG
    println("debug build");
#else
    println("release build");
#endif
    return 0;
}
```

Output:

```text
49
[kcs] value=25 line=8
debug build
```

* `#define NAME text` replaces tokens before parsing; function-like macros take arguments. **Parenthesise every parameter and the whole body** — `SQUARE(3 + 4)` is `49` only because of the
  extra parentheses.
* `#if` / `#ifdef` / `#else` / `#endif` keep exactly one branch, with `defined()`, `!`, `&&`, `||` and numbers allowed in conditions.
* `__LINE__` and `__FILE__` are predefined; variadic macros use `...` and `__VA_ARGS__`; `#x` stringifies and `a ## b` pastes; `#include "f.kc"` pulls in a file; `#error` stops the build.
* Prefer real functions and `const` where you can. Reach for macros for conditional compilation and logging.

## 12 · Talking to the machine

<p align="center"><img src="docs/assets/tutorial/syscall.svg" alt="A raw system call: registers loaded, kernel performs the write, no libc in between" width="900"></p>

<!-- sync: examples/tutorial/12_systems.kc -->
```rust
// No libc, no runtime: ask the kernel directly. (Linux x86-64: write = 1, getpid = 39)
fn main() -> int {
    let msg = "written by a raw system call\n";
    syscall(1, 1, msg as int, strlen(msg));
    println("pid is positive:", syscall(39) > 0);

    var counter = 0;
    atomic_add(&counter, 5);
    let old = atomic_xchg(&counter, 100);
    println(old, counter);

    // function addresses are numbers; callp calls one
    let f = fnaddr(main);
    println(f != 0);
    return 0;
}
```

Output:

```text
written by a raw system call
pid is positive: true
5 100
true
```

* `syscall(number, a1, …, a6)` is the CPU's system-call instruction. On Linux x86-64, number `1` is `write(fd, buffer, length)` and `39` is `getpid()`. There is no libc, no loader, no runtime in between —
  which is how KCS can emit a whole working executable of a few kilobytes.
* **Atomics** (`atomic_add`, `atomic_xchg`, `atomic_cas`) update memory indivisibly; `atomic_xchg` returns the old value.
* `fnaddr(f)` turns a function into a number and `callp(addr, args…)` calls it back. Port I/O (`inb`/`outb`), `rdtsc`, `cli`/`sti` and raw pointers to memory-mapped registers are there too, and
  `--target=riscv32` / `aarch64-elf` / `flat` produce bare-metal images — see the [README](README.md#targets).

## 13 · Modules

<!-- sync: examples/tutorial/13_modules.kc -->
```rust
import "modules/geometry.kc" as geo;        // everything is reached through the namespace

struct Shape { name: string }               // no clash: this Shape is not geo.Shape

fn main() -> int {
    var c: geo.Shape;
    var s: geo.Shape;
    geo.make(&c, geo.Kind.Circle, 2.0);
    geo.make(&s, geo.Kind.Square, 3.0);

    let label = Shape { name: "two shapes" };
    println(label.name, "-", geo.area(&c), geo.area(&s));
    println("made", geo.made, "shapes; a square has", geo.SIDES, "sides");
    return 0;
}
```

`modules/geometry.kc`:

<!-- sync: examples/tutorial/modules/geometry.kc -->
```rust
const SIDES = 4;                        // constants, enums, structs, globals and functions are all exported
enum Kind { Circle, Square }
struct Shape { kind: int, size: float }
var made: int;                          // module state

fn make(s: *Shape, kind: int, size: float) { s->kind = kind; s->size = size; made++; }
fn area(s: *Shape) -> float {
    if (s->kind == Kind.Circle) { return 3.14159 * s->size * s->size; }
    return s->size * s->size;
}
```

Output:

```text
two shapes - 12.5664 9
made 2 shapes; a square has 4 sides
```

* `import "file.kc" as geo;` brings a file in **under a namespace**: `geo.area`, `geo.Kind.Circle`, `geo.SIDES`, `geo.made` (a module's globals are shared state). A plain `import "file.kc";` merges the names into yours.
* Names never clash across namespaces — the program's own `Shape` and `geo.Shape` coexist.
* Declare namespaced struct values with `var c: geo.Shape;` and pass them by pointer, as above. (`geo.Shape { … }` as a literal does not parse yet.)

## 14 · Putting it together: a tiny VM

<p align="center"><img src="docs/assets/tutorial/vm.svg" alt="The bytecode of 14_vm.kc runs one instruction at a time while the stack changes and 3, 2, 1 are printed" width="900"></p>

Enums, a struct with methods, `match`, pointers and a loop — a complete stack machine in about thirty lines:

<!-- sync: examples/tutorial/14_vm.kc -->
```rust
// A tiny stack machine: opcodes are an enum, the machine is a struct, the program is an int array.
enum Op { Push, Dup, Add, Print, Jnz, Halt }

struct VM { stack: int[16], sp: int, pc: int }

impl VM {
    fn push(self, v: int) { self.stack[self.sp] = v; self.sp++; }
    fn pop(self) -> int   { self.sp--; return self.stack[self.sp]; }
}

fn run(code: *int) {
    var vm: VM;
    while (true) {
        let op = code[vm.pc];
        vm.pc++;
        match (op) {
            Op.Push  => { vm.push(code[vm.pc]); vm.pc++; },
            Op.Dup   => { let v = vm.pop(); vm.push(v); vm.push(v); },
            Op.Add   => { let b = vm.pop(); let a = vm.pop(); vm.push(a + b); },
            Op.Print => { println(vm.pop()); },
            Op.Jnz   => { let target = code[vm.pc]; vm.pc++; if (vm.pop() != 0) { vm.pc = target; } },
            Op.Halt  => { return; },
            _        => { println("bad opcode", op); return; },
        }
    }
}

fn main() -> int {
    // count down from 3:   top: DUP PRINT  PUSH -1 ADD  DUP JNZ top  HALT
    var prog: int[13] = [
        Op.Push, 3,
        Op.Dup, Op.Print,          // 2: top
        Op.Push, -1, Op.Add,
        Op.Dup, Op.Jnz, 2,
        Op.Halt, 0, 0
    ];
    run(&prog[0]);
    println("done");
    return 0;
}
```

Output:

```text
3
2
1
done
```

The program is an `int` array; `pc` is an index into it; the stack lives in the struct. `Jnz` pops the top of the stack and jumps back while it is not zero — that single instruction is the whole loop.
**Exercises:** add `Sub` and `Mul` opcodes; add `Jmp`; write a program that prints the first ten squares; make `run` return the final top of stack instead of printing it.

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

## 15 · Newer features (kcs 2.8 – 2.10)

Five short programs cover what was added after the first fourteen chapters. Each is a tutorial program that `check.sh` compiles and runs, and each is explained on its own page.

### Results and `?` — [ERROR.md](ERROR.md#result)

<!-- sync: examples/tutorial/15_results.kc -->
```rust
// Result<T, E>, the ? operator, and checked arithmetic
fn parse_digit(c: int) -> Result<int, int> {
    if (c < '0' || c > '9') { return Err(c); }          // the bad character is the error
    return Ok(c - '0');
}

fn two_digits(a: int, b: int) -> Result<int, int> {
    let x = parse_digit(a)?;                            // on Err: return it from two_digits at once
    let y = parse_digit(b)?;
    return Ok(x * 10 + y);
}

fn main() -> int {
    var good = two_digits('4', '2');
    println("ok?", good.is_ok(), "value", good.unwrap());

    var bad = two_digits('4', 'x');
    println("err?", bad.is_err(), "error", bad.error, "fallback", bad.unwrap_or(-1));

    var sum = 0;
    let max = 9223372036854775807;
    println("1 + 2 fits:", checked_add(1, 2, &sum), sum);
    println("max + 1 fits:", checked_add(max, 1, &sum));
    println("wrapping max + 1 =", wrapping_add(max, 1));
    return 0;
}
```

### Patterns and `const fn` — [PATTERNS.md](PATTERNS.md)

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

### Tasks, channels and locks — [ASYNC.md](ASYNC.md)

<!-- sync: examples/tutorial/17_async.kc -->
```rust
// tasks, await, select with timeout, try/catch inside a task, channels, a mutex and a wait group
var shared: int;

async fn slow(ms: int, v: int) -> int { await sleep ms * 1ms; return v; }

async fn guarded(id: int) -> int {
    try {
        await sleep 5ms;                             // await inside try: the handler chain is per task
        if (id == 1) { throw 11; }
        return 0;
    } catch (e) {
        await yield;
        return e + id;
    }
}

async fn producer(ch: *Chan<int>, n: int) {
    for (i in 0..n) { ch->send(i * 10); }
    ch->close();
}

async fn consumer(ch: *Chan<int>) -> int {
    var sum = 0;
    var v = 0;
    while (ch->recv(&v)) { sum += v; }               // false once closed and drained
    return sum;
}

async fn bump(m: *Mutex, wg: *WaitGroup, n: int) {
    for (i in 0..n) {
        m->lock();
        let old = shared;
        await yield;                                 // another task runs while the lock is held
        shared = old + 1;
        m->unlock();
    }
    wg->done();
}

async fn main() -> int {
    let late = await slow(80, 1) timeout 5ms else -1;       // the task keeps running, we stop waiting
    let ok = await slow(1, 2) timeout 2s else -1;
    println("timeout:", late, "in time:", ok);

    let x = slow(60, 100);
    let y = slow(5, 200);
    var winner = 0;
    select {
        case x { winner = await x; }
        case y { winner = await y; }
        timeout 5s { winner = -1; }
    }
    println("select winner:", winner);

    let a = guarded(1);
    let b = guarded(2);
    println("try in tasks:", await a, await b);

    var ch = Chan<int>.new(2);
    producer(&ch, 20);
    let c = consumer(&ch);
    println("channel sum:", await c);

    var m = Mutex.new();
    var wg = WaitGroup.new();
    wg.add(3);
    for (i in 0..3) { bump(&m, &wg, 40); }
    wg.wait();
    println("mutex counter:", shared);
    return 0;
}
```

### Interfaces — [STRUCT.md](STRUCT.md#interfaces)

<!-- sync: examples/tutorial/18_interfaces.kc -->
```rust
// interfaces, dyn dispatch and generic bounds
interface Shape {
    fn area(self) -> int;
    fn grow(self, by: int);
}
struct Square { side: int }
struct Rect { w: int, h: int }

impl Shape for Square {
    fn area(self) -> int { return self->side * self->side; }
    fn grow(self, by: int) { self->side += by; }
}
impl Shape for Rect {
    fn area(self) -> int { return self->w * self->h; }
    fn grow(self, by: int) { self->w += by; self->h += by; }
}

fn total(s: dyn Shape) -> int { return s.area(); }                 // dynamic dispatch: data pointer + method table
fn doubled<T: Shape>(x: *T) -> int { return x->area() * 2; }      // static dispatch: one copy per type

fn main() -> int {
    var sq = Square { side: 3 };
    var re = Rect { w: 2, h: 5 };
    let shapes: dyn Shape[2] = [dyn Shape(&sq), &re as dyn Shape];
    var sum = 0;
    for (i in 0..2) {
        println("before:", total(shapes[i]));
        shapes[i].grow(1);
        sum += total(shapes[i]);
    }
    println("after growing:", sum, "doubled square:", doubled(&sq));
    return 0;
}
```

### Hardware intrinsics — [HARDWARE.md](HARDWARE.md)

<!-- sync: examples/tutorial/19_hardware.kc -->
```rust
// x86-64 hardware intrinsics that run in user mode (privileged ones such as lgdt or wrmsr need ring 0)
fn main() -> int {
    var regs: u32[4];
    let top = cpuid(0, 0, &regs[0]);                  // highest basic leaf; eax, ebx, ecx, edx go to regs
    println("cpuid works:", top > 0, "vendor id is 12 bytes:", regs[1] != 0);

    let t1 = rdtsc();
    let t2 = rdtsc();
    println("time stamp counter advances:", t2 >= t1);

    println("popcnt(0xF0F0):", popcnt(0xF0F0), " ctz(8):", ctz(8), " clz(1):", clz(1), " ctz(0):", ctz(0));
    println("rotl:", rotl(1, 63) < 0, " bswap(0x0102):", bswap(0x0102) >> 48);

    var a: u8[16];
    var b: u8[16];
    for (i in 0..16) { a[i] = i * 3; }
    rep_movsb(&b[0], &a[0], 16);
    rep_stosb(&a[0], 7, 8);
    println("rep movsb copy:", b[5], " rep stosb fill:", a[0], a[7], a[8]);

    var n = 5;
    let old = atomic_or(&n, 8);
    println("atomic_or old/new:", old, n);
    return 0;
}
```

## Pitfalls for people coming from other languages

Each row below is something that was verified against the compiler while writing this tutorial.

| You might expect… | In KingCobra |
|---|---|
| `let` makes a constant | `let` and `var` are the same to the compiler; `let x = 1; x = 2;` compiles. Treat it as documentation. |
| `"a" + "b"` concatenates | Type error `KC0301`. Use `strcat(a, b)` or `f"{a}{b}"`. |
| `print` keeps the cursor on the line | `print` and `println` both end with a newline. Use `printf` / `putchar` to stay on a line. |
| `n & 1 == 0` needs parentheses (C) | It does not: `& ^ |` bind tighter than comparisons. The reverse mistake — porting `(a == b) & c` — needs care. |
| `0..=9` inclusive ranges | Ranges are **exclusive**: `0..10`. `..=` is a syntax error. |
| `let a = [1, 2, 3];` | Arrays need a type: `var a: int[3] = [1, 2, 3];` |
| `println(make_point())` | Put a struct value in a variable first (`KC0702`). |
| `const PI = 3.14;` | `const` takes integer constant expressions (`KC0901`). Use `var PI: float = 3.14;` at global scope. |
| `0o17` / `017` is octal | No octal literals; `017` is 17. |
| A `match` result without a default | A `match` used as a value must end with `_ => …` (`KC0503`). |
| `switch` cases stop on their own | They fall through, as in C. Add `break`. |
| `for (ch in "text")` gives strings | `ch` is the byte value (an `int`). |
| Closures share variables with their creator | They copy them when created (by value). |
| `self` is a copy | `self` is a **pointer**: methods mutate the caller's struct. |
| Namespaced struct literals `geo.Shape { … }` | Declare `var c: geo.Shape;` and fill the fields. |
| `-O2` optimizes | `-O0`/`-O2`/`-O3` all use the simple one-pass generator. **`-O1`** is the optimizer ([benchmarks](README.md#benchmarks)). |

### Reading compiler errors

KCS prints GCC-style diagnostics with a caret, a stable code and a one-line fix hint:

```text
b.kc:3:12: error: wrong number of arguments [KC0401]
   3 |     return add(1);
     |            ^
     = help: compare the call with the declaration; parameters with a default value may be left out (kcs explain KC0401)

c.kc:2:21: error: cannot convert int to *u8 [KC0302]
   2 |     var s: string = 5;
     |                     ^
     = help: use `as` between integers, floats and pointers (kcs explain KC0302)

d.kc:3:5: error: undefined function 'prinln' [KC0202]
   3 |     prinln("hi");
     |     ^
     = help: declare the function, import its file, or fix the spelling (methods are written value.method()) (kcs explain KC0202)
```

`kcs explain KC0401` prints a longer description with an example that triggers the error and how to fix it. Add `-Wall` for warnings such as unused variables,
and `-fdiagnostics-format=json` for editor integration.

## Where to go next

* **Make it fast.** Build with `-O1` (or `kcs build --release`) and put hot loops in their own functions: [benchmarks and the optimizer](README.md#the--o1-optimizer).
* **Build a project.** `kcs new`, `kcs.toml`, dependencies, `kcs test`, `kcs watch run`: [README → Quick start](README.md#quick-start).
* **Target a chip.** `--target=riscv32`, `aarch64-elf`, `flat`: [targets](README.md#targets) and the microcontroller libraries in `lib/` (GPIO, I²C, SPI, UART, CAN, USB).
* **Go concurrent.** Tasks, `await`, `select`, TCP/UDP, TLS: [ASYNC.md](ASYNC.md). Tools (`-g`, `--check`, `fmt`, `lint`, `lsp`, `doc`): [TOOLS.md](TOOLS.md). Hardware: [HARDWARE.md](HARDWARE.md). TLS library: [KTLS.md](KTLS.md).
* **Look things up.** The complete language, built-in, CLI and target reference is [docs/REFERENCE.md](docs/REFERENCE.md).
* **Read a real compiler.** `src/` (with `src/tls/`) is about 33,000 lines of KingCobra — the lexer (`lex.kc`) and parser (`parse.kc`) are good first reads, and you now know every feature they use.

<p align="center"><sub>All 20 programs in this tutorial: <code>sh examples/tutorial/check.sh</code></sub></p>
