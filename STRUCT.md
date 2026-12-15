<p align="center">
  <img src="docs/assets/struct/hero.svg" alt="KingCobra structures: fields, layout, copies, methods, unions" width="900">
</p>

<p align="center">
  <a href="README.md">README</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="GRAMMAR.md">Grammar</a> ·
  <a href="POINTER.md">Pointers</a> ·
  <a href="FUNCTION.md">Functions</a> ·
  <a href="#declare">Declare</a> ·
  <a href="#create">Create</a> ·
  <a href="#copy">Copy</a> ·
  <a href="#methods">Methods</a> ·
  <a href="#interfaces">Interfaces</a> ·
  <a href="#layout">Layout</a> ·
  <a href="#union">Unions</a> ·
  <a href="#pitfalls">Pitfalls</a>
</p>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

A **struct** groups several named values — its **fields** — into one value of your own type. It is how you model a point, a user, a packet header, a node of a list, or a hardware register block. KingCobra structs are plain data laid out the way C lays them out, so they are fast, predictable and easy to overlay on bytes; they also have **methods**, **generics** and **unions**.

Everything here was compiled and run with `kcs` 2.6.0 on x86-64 Linux; the programs in `examples/` were re-run with 2.10.2 with the same results, and the interfaces section was written and run with 2.10.2. The full programs are in [`examples/structs/`](examples/structs/): `basics.kc`, `layout.kc`, `methods.kc`, `linked.kc`. Sizes are given for 64-bit targets (`int` is 8 bytes); on `riscv32` `int` and pointers are 4, so use `sizeof` rather than hard-coding numbers.

## Contents

1. [Declare a struct](#declare)
2. [Create values and use fields](#create)
3. [Copying: value or pointer](#copy)
4. [Nested structs and arrays](#nested)
5. [Methods with `impl`](#methods)
6. [Generic structs](#generic)
7. [Memory layout: `sizeof`, padding, `packed`](#layout)
8. [Unions](#union)
9. [Structs with pointers: lists, trees, callbacks](#links)
10. [Destructuring and printing](#print)
11. [Pitfalls and error codes](#pitfalls)
12. [Cheat sheet](#cheat)

<a id="declare"></a>
## <img src="docs/assets/struct/icon-struct.svg" width="34" align="top" alt=""> Declare a struct

```kc
struct Point { x: int, y: int }

struct User {
    name:  string,
    age:   int,
    tags:  int[3],        // an array field
    score: float,
    ok:    bool,
}
```

* A field is `name: type`. Separate fields with `,` or `;`; a trailing separator is fine.
* Any type may be a field: numbers, `bool`, `string`, pointers, arrays, **other structs**, enums, unions and function pointers.
* **A struct must be declared before another struct contains it by value**; a *pointer* to a struct that appears later in the file is fine (`owner: *Owner`). `struct A { b: B }` with `B` declared after `A` is `KC0306` (*"define the struct before use, or use a pointer to it"*).
* **A struct cannot contain itself by value** — it would be infinitely large. Use a pointer: `struct Node { value: int, next: *Node }`. Containing itself by value is `KC0306`: *"field has an incomplete struct type; use a pointer"*.
* Field names must be unique (`KC0205`: *duplicate field*), and so must struct names (`struct defined twice`).
* Type names are capitalised by convention; fields and variables are `lower_case`.

<p align="center"><img src="docs/assets/struct/layout.svg" alt="A struct is its fields laid side by side: Point is two 8-byte ints, User has padding after the bool" width="900"></p>

<a id="create"></a>
## <img src="docs/assets/struct/icon-layout.svg" width="34" align="top" alt=""> Create values and use fields

A **struct literal** is the type name followed by `{ field: value, … }`:

```kc
// examples/structs/basics.kc
let a = Point { x: 1 };            // fields you leave out are zero:  Point { x: 1, y: 0 }
let z = Point {};                  // everything zero
fn mk() -> Point { return Point { y: 2, x: 1 }; }     // any order
```

| You write | Meaning |
|---|---|
| `Point { x: 1, y: 2 }` | all fields given, in any order |
| `Point { x: 1 }` | the rest are **zero** (`0`, `0.0`, `false`, `null`, empty arrays) |
| `var p: Point;` | a variable with no initializer is all zero |
| `var origin: Point;` (global) | globals start zeroed too; a **global cannot have a struct initializer** (`KC0901`) — set its fields in `main`, or use a function |
| `p.x`, `p.x = 5`, `p.x += 1` | read, write and update a field |
| `p.tags[1]` | a field that is an array, indexed |
| `p.pos.x` | a field of a nested struct |

```kc
var p = Point { x: 3, y: 4 };
p.x += 10;
println(p.x, p.y);                 // 13 4
```

Unknown or mistyped fields are compile errors:

```text
error: no such field 'z' [KC0203]
error: cannot convert *u8 to int [KC0302]        // Point { x: "a" }
```

Fields **can be changed even on a `let`** variable: `let` and `var` mean the same to the compiler (see the [tutorial](LANGUAGE.md)); `let` is a promise to the reader, not a lock.

<a id="copy"></a>
## <img src="docs/assets/struct/icon-copy.svg" width="34" align="top" alt=""> Copying: value or pointer

<p align="center"><img src="docs/assets/struct/copyptr.svg" alt="Assigning a struct copies it; taking its address shares it" width="900"></p>

**A struct is a value.** Assigning it, passing it to a function and returning it all **copy the whole thing** — including nested structs and array fields:

```kc
let a = Point { x: 1 };
var c = a; c.x = 9;                       // c is its own copy
println(a.x, c.x);                        // 1 9

fn grow(p: Point) -> Point { var q = p; q.x += 1; return q; }   // p is a copy; the caller's struct is untouched
```

To **share** instead of copy, use a pointer (see [POINTER.md](POINTER.md)):

```kc
fn reset(p: *Point) { p.x = 0; p.y = 0; }      // changes the caller's struct
var q = Point { x: 5, y: 6 };
reset(&q);                                      // q is now Point { x: 0, y: 0 }
let pq = &q; pq.x = 7;                          // p.x and p->x are the same
```

| Operation | Copies? |
|---|---|
| `var b = a;`, `b = a;` | yes |
| `f(a)`, `return a` | yes |
| `arr[i] = a;`, `var x = arr[i];` | yes |
| `f(&a)`, `let p = &a;`, `self` in a method | **no** — shared |

Structs are copied byte by byte, so passing big structs by value is slower than passing a pointer; use a pointer for anything large that you only read.

<a id="nested"></a>
## <img src="docs/assets/struct/icon-nest.svg" width="34" align="top" alt=""> Nested structs and arrays

```kc
struct Rect { min: Point, max: Point }
let r = Rect { min: Point { x: 1, y: 1 }, max: Point { x: 4, y: 5 } };
var r2 = r; r2.max.x = 100;                // a full copy, nested struct included
println(r.max.x, r2.max.x);                // 4 100

let pa = &r2.max;                          // a pointer to a nested struct
pa.y = 7;                                  // changes r2.max.y

struct Poly { pts: Point[3], n: int }
var poly = Poly { pts: [Point { x: 0, y: 0 }, Point { x: 4, y: 0 }, Point { x: 4, y: 3 }], n: 3 };
println(poly.pts[2].y);                    // 3
var copy = poly; copy.pts[0].x = 9;        // the array field is copied with the struct
println(poly.pts[0].x);                    // 0
```

**Arrays of structs** are declared with an explicit type and live in one block of memory:

```kc
var pts: Point[3];                          // zeroed
for (i in 0..3) { pts[i] = Point { x: i, y: i * i }; }
println(pts[2].y);                          // 4
let t = &pts[1]; t.x = 100;                 // pointer to one element
var a: Point[2] = [Point { x: 1, y: 2 }, Point { x: 5, y: 6 }];   // initialised
```

* `for (p in pts)` does **not** work on arrays of structs (*"the elements must be integers, booleans, doubles or pointers"*): loop over the index, `for (i in 0..len(pts))`.
* `var a = [Point { … }, …]` needs the explicit type: `var a: Point[2] = […]`.
* On the heap: `let ps = alloc(3 * sizeof(Point)) as *Point;` then `ps[1].y = 4;` or `(ps + 1)->y`.

<a id="methods"></a>
## <img src="docs/assets/struct/icon-method.svg" width="34" align="top" alt=""> Methods with `impl`

<p align="center"><img src="docs/assets/struct/methods.svg" alt="p.shift(10,10) passes the address of p as self, so the method changes p" width="900"></p>

`impl Type { … }` attaches functions to a struct.

```kc
// examples/structs/methods.kc
impl Point {
    fn len2(self) -> int { return self.x * self.x + self.y * self.y; }
    fn shift(self, dx: int, dy: int) { self.x += dx; self.y += dy; }   // changes the caller's struct
    fn origin() -> Point { return Point { x: 0, y: 0 }; }              // no self: a "static" function
}

var p = Point { x: 3, y: 4 };
println(p.len2());                   // 25
p.shift(10, 10);  println(p);        // Point { x: 13, y: 14 }
let o = Point.origin();              // called on the type
```

* **`self` is a pointer** to the receiver, not a copy — so a method that assigns to `self.x` changes the variable it was called on. There is no by-value `self`.
* A function **without `self`** is called on the type: `Point.origin()`.
* The receiver must be something that has an address — a variable, a field, an array element or a dereferenced pointer. `P.mk(2).len2()` is rejected (*"expression is not an lvalue"* `KC0304`): store the value in a variable first.
* Through a pointer the same call works: `let pp = &p; pp.len2();`.
* A method can call other methods with `self.other()` (`fn twice(self) -> int { return self.len2() * 2; }`) and take and return structs like any function.
* **All methods are public**; there is no private/protected. Name internals with a leading underscore if you want a convention.
* Methods are plain functions with a hidden first argument, so they cost nothing extra.

A bigger example — a fixed-size stack:

```kc
struct Stack { data: int[8], n: int }
impl Stack {
    fn push(self, v: int) -> bool { if (self.n >= 8) { return false; } self.data[self.n] = v; self.n++; return true; }
    fn pop(self) -> int { self.n--; return self.data[self.n]; }
}
var s: Stack; s.push(5); s.push(6);
println(s.pop(), s.n);               // 6 1
```

<a id="generic"></a>
## <img src="docs/assets/struct/icon-generic.svg" width="34" align="top" alt=""> Generic structs

Put type parameters in angle brackets. Each use with a different type makes its own copy of the struct and its methods.

```kc
struct Pair<T> { a: T, b: T }
impl Pair<T> {
    fn sum(self) -> T { return self.a + self.b; }
    fn swap(self) { let t = self.a; self.a = self.b; self.b = t; }
}

var pr = Pair<int> { a: 1, b: 2 };
println(pr.sum());                   // 3
pr.swap(); println(pr.a, pr.b);      // 2 1
var fp = Pair<float> { a: 1.5, b: 2.0 };
println(fp.sum());                   // 3.5
```

Generic structs are copied by value like any other, so a function that takes `Pair<int>` changes only its own copy:

```kc
fn by_value(p: Pair<int>)    { p.a = 99; }
fn by_pointer(p: *Pair<int>) { p.a = 99; }
by_value(pr);    println(pr.a);      // 2    (unchanged)
by_pointer(&pr); println(pr.a);      // 99
```

<a id="layout"></a>
## <img src="docs/assets/struct/icon-layout.svg" width="34" align="top" alt=""> Memory layout: `sizeof`, padding, `packed`

<p align="center"><img src="docs/assets/struct/padding.svg" alt="A mixed struct takes 24 bytes, the same fields sorted by size take 16, and packed takes 7" width="900"></p>

Fields sit in memory **in the order you declare them**. Each field starts at an address that is a **multiple of its own size** (its *alignment*), so the compiler leaves empty **padding** bytes where needed, and rounds the total up to the alignment of the largest field.

```kc
// examples/structs/layout.kc
struct Mixed  { a: u8, b: int, c: u8, d: u16, e: u8 }
struct Sorted { b: int, d: u16, a: u8, c: u8, e: u8 }
packed struct Hdr { a: u8, b: u32, c: u16 }

println(sizeof(Mixed), offsetof(Mixed, b), offsetof(Mixed, d));      // 24 8 18
println(sizeof(Sorted));                                             // 16  — same fields, largest first
println(sizeof(Hdr), offsetof(Hdr, b), offsetof(Hdr, c), alignof(Hdr));   // 7 1 5 1
```

| Tool | Gives |
|---|---|
| `sizeof(T)` | size in bytes (including padding) |
| `alignof(T)` | the alignment |
| `offsetof(T, field)` | byte offset of a field from the start |

* **To save memory, declare big fields first**: `Sorted` (16 bytes) holds the same data as `Mixed` (24).
* **`packed struct`** removes all padding (alignment 1). Use it for **file formats, network headers and hardware registers** where the layout is fixed by someone else. Reading a misaligned field is fine on x86-64; some CPUs (many RISC-V cores) fault, so on those read packed fields byte-wise or copy the struct out first.
* A struct that holds a pointer rounds up to the pointer size: `{ a: u8, p: *int, b: u16 }` is 24 bytes.
* **Overlaying a struct on raw bytes** is a pointer cast; check `sizeof` first:

```kc
let raw = alloc(sizeof(Hdr));
let h = raw as *Hdr;                 // memory is now viewed as a header
h->a = 7; h->b = 123456; h->c = 300;
```

<a id="union"></a>
## <img src="docs/assets/struct/icon-union.svg" width="34" align="top" alt=""> Unions

<p align="center"><img src="docs/assets/struct/union.svg" alt="A u32, two u16 and four u8 share the same four bytes of a union" width="900"></p>

A **union** looks like a struct, but all its fields **share the same bytes**; its size is that of its largest field. Write one field and read another to **reinterpret** the data:

```kc
union Word { whole: u32, half: u16[2], bytes: u8[4] }

var w: Word;
w.whole = 0x11223344;
println(w.half[0], w.bytes[3], sizeof(Word));        // 13124 17 4
```

The CPU is little-endian, so the low byte `0x44` is `bytes[0]` and `half[0]` is `0x3344` (= 13124). A union does not remember which field was written last — keep a **tag** beside it:

```kc
enum Kind { Int, Float }
union Num { i: int, f: float }                  // declared first: Value contains it by value
struct Value { kind: Kind, data: Num }          // a tagged union

var v = Value { kind: Kind.Float, data: Num { f: 2.5 } };
println(v.data.f);                              // 2.5
```

A union can be a **field of a struct** (`struct HasU { u: Word, k: u8 }` — 8 bytes here, with `x.u.b = 5` visible as `x.u.a`). 

> **Do not use `packed union` (checked again in 2.10.2).** It is laid out like a `packed struct` — `packed union PU { a: u8, b: u32 }` reports `sizeof` 5 and puts `b` at offset 1 instead of overlaying it — so writing `b` does not change `a`. A plain `union` behaves correctly; for a byte-exact overlay, use a plain `union` of byte arrays, or a `packed struct` plus pointer casts.

<a id="links"></a>
## <img src="docs/assets/struct/icon-list.svg" width="34" align="top" alt=""> Structs with pointers: lists, trees, callbacks

A struct may hold a **pointer to its own type**, which is how lists and trees are made, and **function pointers**, which is how you build tables of behaviour:

```kc
// examples/structs/linked.kc
struct Node { value: int, next: *Node }

fn push(head: **Node, v: int) {
    let n = alloc(sizeof(Node)) as *Node;        // zeroed: n->next is already null
    n->value = v; n->next = *head; *head = n;
}
fn total(head: *Node) -> int { var s = 0; var n = head; while (n != null) { s += n->value; n = n->next; } return s; }
fn release(head: *Node) { var n = head; while (n != null) { let nx = n->next; free(n); n = nx; } }

var head: *Node = null;
for (i in 1..5) { push(&head, i); }              // 4 -> 3 -> 2 -> 1
println(head->value, total(head));               // 4 10
release(head);
```

```kc
struct Ops { name: string, f: fn(int, int) -> int }
impl Ops { fn call(self, a: int, b: int) -> int { return self.f(a, b); } }

var tbl: Ops[2] = [Ops { name: "add", f: add }, Ops { name: "mul", f: mul }];
for (i in 0..2) { println(tbl[i].name, tbl[i].call(6, 7)); }     // add 13 / mul 42
```

`Pet { name: "rex", kind: Kind.Dog, owner: &ann }` shows a struct pointing at another (`rex.owner->name`). When a struct **owns** heap memory (`data: *u8`), write a small `free`-style function for it and call it with `defer`.

<a id="print"></a>
## <img src="docs/assets/struct/icon-enum.svg" width="34" align="top" alt=""> Destructuring and printing

```kc
let {x, y: height} = p;                    // pull fields into variables (y renamed to height)
println(x, height);                        // 3 4

println(p);                                // Point { x: 3, y: 4 }
println(u);                                // User { name: ann, age: 30, tags: [1, 2, 3], score: 1.5, ok: true }
println(f"{p.x}-{p.y}");                   // 3-4
printf("%d/%d\n", p.x, p.y);               // 3/4
let text = str(p);                         // "Point { x: 3, y: 4 }" as a string
```

* `print`/`println` show structs with their field names, nested structs and arrays included. Enum fields print as numbers; pointer fields print as addresses.
* The **argument must be a variable**: `println(Point { x: 1 })` or `println(mk())` is `KC0702` — assign to a variable first.

<a id="interfaces"></a>
## <img src="docs/assets/struct/icon-method.svg" width="34" align="top" alt=""> Interfaces, `dyn`, `@align` and `@packed` (kcs 2.10)

An `interface` lists method signatures; `impl Iface for Type` provides them and the compiler checks that every method exists. A function can take `dyn Iface` (an object made of a data pointer and a method table, dispatched at run time) or a generic `<T: Iface>` (one copy per type, dispatched at compile time).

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

* `dyn Shape(&sq)` and `&re as dyn Shape` build the object; calls on it dispatch dynamically and change the original struct (`self` is a pointer).
* `@align(N)` before a `struct`, `union` or global sets its alignment (a power of two up to 4096): `@align(64) struct A { x: int }` has `sizeof` 64 and `alignof` 64. `@packed` before a struct is the same as `packed struct`.
* `packed union` is **still** laid out like a packed struct in 2.10.2 (checked: `sizeof` 5 for `{ a: u8, b: u32 }`).

<a id="pitfalls"></a>
## <img src="docs/assets/struct/icon-warn.svg" width="34" align="top" alt=""> Pitfalls and error codes

| Mistake | What you see | Fix |
|---|---|---|
| `a == b` on two structs | *"struct values are not supported here; use a pointer or access a field"* | compare field by field: `a.x == b.x && a.y == b.y` (or write an `equals` method) |
| `cond ? a : b` with structs | the same message | use pointers: `cond ? &a : &b`, or `if`/`else` |
| `println(mk())` or `println(Point{…})` | `KC0702` | store in a variable first |
| `P.mk(2).len2()` | `expression is not an lvalue` `KC0304` | `var t = P.mk(2); t.len2();` |
| struct containing itself | `KC0306` | use a pointer field |
| `for (p in structArray)` | *"the elements must be integers, booleans, doubles or pointers"* | `for (i in 0..n) { … arr[i] … }` |
| `var t: Point = global` initializer for a **global** | `KC0901` | assign the fields at start-up |
| `p.z` / `Point { z: 1 }` | `no such field 'z'` `KC0203` | check the struct definition |
| expecting `let` to freeze a struct | fields still change | `let` is documentation only |
| `sizeof(Mixed)` bigger than the sum of the fields | padding | order fields large → small, or use `packed` |
| copying a struct that holds a **pointer** | both copies point at the same data | a struct copy is shallow |
| modifying a struct passed by value | the caller does not see it | pass `*Struct` |
| reading a `packed` field on a strict-alignment CPU | trap / wrong data | read byte-wise (see [RISC-V](RISCV.md)) |
| `packed union` | not overlaid (laid out like a packed struct) | use a plain `union` |
| a struct used by value before its declaration | `KC0306` | declare it first, or use a pointer |

`kcs explain KC0203` (or any code) prints a longer explanation.

<a id="cheat"></a>
## Cheat sheet

```kc
struct P { x: int, y: int }                    // declare
packed struct H { a: u8, b: u32 }              // no padding
union U { i: int, f: float }                   // shared bytes
struct Pair<T> { a: T, b: T }                  // generic
impl P { fn len2(self) -> int { … }            // method: self is a pointer
         fn origin() -> P { … } }              // P.origin()

var p = P { x: 1, y: 2 };    let q = P { x: 1 };    var z: P;      // create (rest zero)
p.x = 5;  p.x += 1;  let {x, y: h} = p;                            // use
var c = p;  f(p);  return p;                   // copy
let r = &p;  f(&p);  r.x = 9;  r->x = 9;       // share
var a: P[3];  a[1].y = 4;  let e = &a[1];      // arrays
sizeof(P)  alignof(P)  offsetof(P, y)          // layout
let n = alloc(sizeof(P)) as *P;  free(n);      // heap
```

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<p align="center"><sub>← <a href="README.md">README</a> · <a href="LANGUAGE.md">Tutorial</a> · <a href="GRAMMAR.md">Grammar</a> · <a href="POINTER.md">Pointers</a> · <a href="FUNCTION.md">Functions</a> · <a href="RISCV.md">RISC-V</a></sub></p>
