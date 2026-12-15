# 3. Types and memory

## Numbers

| Type | Size | Notes |
|---|---|---|
| `int`, `i64`, `isize` | 8 bytes (4 on `riscv32`) | signed |
| `i8 i16 i32` | 1, 2, 4 | signed |
| `u8 u16 u32 u64 usize` | 1, 2, 4, 8, word | unsigned |
| `bool` | 1 | `true` / `false` |
| `float`, `f64`, `double` | 8 | IEEE 754 double in registers |
| `f32` | 4 | storage and ABI type; arithmetic is done in double |

Integer literals: `42`, `0xFF`, `0b1010`, `1_000_000`, `'A'`. Float literals are converted exactly (round-to-nearest-even).

**Conversions are explicit.** A narrowing conversion (`as`, or assigning a wide value to a narrow variable) **truncates silently** unless you build with `--check`:

```kc run
fn main() -> int {
    let big = 300;
    let small = big as u8;               // 300 mod 256 = 44
    let neg = -1;
    let wide = neg as u32;               // 4294967295
    let f = 7 as float / 2 as float;     // 3.5
    if small != 44 || wide != 4294967295 || f != 3.5 { return 1; }
    if (-16 >> 2) != -4 || (-1 >>> 63) != 1 { return 2; }     // arithmetic vs logical shift
    return 0;
}
```

Integer overflow wraps around in ordinary builds. Use [`--check`](04-errors-and-safety.md) or the `checked_*` functions when overflow is a bug.

## Pointers

`*T` is a pointer to `T`; `&x` takes an address, `*p` reads through it, `p[i]` indexes, and `->` reaches a field through a pointer. Pointer arithmetic is in units of the element size. `null` (or `NULL`) is the null pointer.

```kc run
struct Node { value: int, next: *Node }

fn main() -> int {
    var a = Node { value: 1, next: null };
    var b = Node { value: 2, next: &a };
    var p: *Node = &b;
    var sum = 0;
    while p != null { sum += p->value; p = p->next; }
    if sum != 3 { return 1; }

    var nums: int[4] = [10, 20, 30, 40];
    var q: *int = &nums[1];
    if q[0] != 20 || *(q + 2) != 40 { return 2; }
    return 0;
}
```

Pointers and integers never convert implicitly; `address as *T` and `pointer as int` are the casts for MMIO and for tables of addresses.

## Arrays and slices

`T[N]` is a fixed-size array with a compile-time size. `len(a)` gives its length. `[1, 2, 3]` and `[0; 64]` are array literals. Arrays are values: assignment copies.

Slicing `s[lo..hi]` (also `s[..hi]`, `s[lo..]`) on a string, array or pointer returns a **copy** allocated on the heap. A pointer slice needs `hi`.

```kc run
fn main() -> int {
    var zeros: int[8] = [0; 8];
    var a: int[3] = [5, 6, 7];
    if len(a) != 3 || zeros[7] != 0 { return 1; }
    let [x, y, z] = a;                        // destructuring
    if x + y + z != 18 { return 2; }
    let word = "kingcobra";
    let head = word[0..4];
    if strcmp(head, "king") != 0 { return 3; }
    return 0;
}
```

## Structs, unions, enums, aliases

```kc run
struct Header { tag: u8, len: u32 }
packed struct Wire { tag: u8, len: u32 }        // no padding; also written @packed struct
@align(64) struct Line { data: int }            // size rounded up to 64
union Bits { i: u32, b: u8 }
enum Mode { Idle, Run = 5, Stop }               // Mode.Run == 5, Mode.Stop == 6
typedef u32 Word;
type Index = int;

static_assert(sizeof(Wire) == 5, "packed");
static_assert(sizeof(Line) == 64, "aligned");
static_assert(offsetof(Header, len) == 4, "padding");

fn main() -> int {
    var b: Bits;
    b.i = 0x01020304;
    var w: Word = 7;
    let k: Index = Mode.Stop;
    return (b.b == 4 && w == 7 && k == 6) ? 0 : 1;      // little endian
}
```

* Structs are copied on assignment, passed by value and returned by value (internally through hidden pointers; pass pointers to C functions).
* `sizeof(T)`, `alignof(T)` and `offsetof(T, field)` are compile-time constants.
* `container_of(ptr, Type, field)` yields the `*Type` that contains the member `ptr` points to.

## Generics

Functions and structs take type parameters. Each distinct instance is compiled separately; type arguments of functions are inferred.

```kc run
struct Pair<T> { a: T, b: T }
impl Pair<T> {
    fn sum(self) -> T { return self->a + self->b; }
}
fn first<T>(p: *Pair<T>) -> T { return p->a; }

fn main() -> int {
    var p = Pair<int> { a: 20, b: 22 };
    var f = Pair<float> { a: 1.5, b: 2.0 };
    if p.sum() != 42 || f.sum() != 3.5 || first(&p) != 20 { return 1; }
    return 0;
}
```

## Interfaces

An interface lists methods; `impl Iface for Type` is checked (every method must exist). `dyn Iface` is a fat pointer (data pointer plus method table) for dynamic dispatch; a generic bound `<T: Iface>` gives static dispatch.

```kc run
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

fn total(s: dyn Shape) -> int { return s.area(); }                  // dynamic dispatch
fn doubled<T: Shape>(x: *T) -> int { return x->area() * 2; }       // static dispatch

fn main() -> int {
    var sq = Square { side: 3 };
    var re = Rect { w: 2, h: 5 };
    let shapes: dyn Shape[2] = [dyn Shape(&sq), &re as dyn Shape];
    var t = 0;
    for i in 0..2 { shapes[i].grow(1); t += total(shapes[i]); }
    return (t == 16 + 18 && doubled(&sq) == 32) ? 0 : 1;
}
```

## Function pointers and closures

`fn(int, int) -> int` is the type of a function pointer. A lambda `fn(x: int) -> int { ... }` that mentions variables of the enclosing function **captures them by value** (copied when the lambda is created; changes made inside stay inside). Only integers, bools, floats, pointers and functions can be captured. A closure is an ordinary function pointer, so it fits any parameter of that type. `fnaddr(f)` and `callp(addr, args...)` call through raw addresses.

## Memory

There is no garbage collector and no hidden allocation (except the heap copies made by slices, `str`, `f"..."` and `strdup`).

| Function | Meaning |
|---|---|
| `alloc(n)` | `n` zeroed bytes from a size-class heap; write `alloc(n * sizeof(T)) as *T` |
| `free(p)` | releases; a double free stops the program with exit status 70 |
| `realloc(p, n)` | resize |
| `memcpy memmove memset memcmp` | the usual |
| `align_up align_down is_aligned` | alignment helpers |
| `is_freed(p)` | true for a freed block (freed blocks wait in a 4096-block quarantine) |
| `mem_stats()`, `mem_report()` | counters, and a list of leaked blocks |

```kc run
fn main() -> int {
    let n = 100;
    var p = alloc(n * sizeof(int)) as *int;
    for i in 0..n { p[i] = i * i; }
    let ok = p[9] == 81;
    free(p);
    return (ok && is_freed(p as *u8)) ? 0 : 1;
}
```

Locals live on the stack and are zeroed; globals are zeroed unless initialised with a constant. Use `static n = 0;` for a function-local variable that keeps its value between calls.

## Strings

A string is a pointer to NUL-terminated bytes. Literals are read-only. `str(x)` formats any value, `f"..."` interpolates, and `strlen strcmp strncmp strcasecmp strchr strrchr strstr strcat strdup` work on `*u8` (compare results are -1/0/1, searches return an **index** or -1). Source files and identifiers may use any Unicode letters; `"\u{1F40D}"` escapes produce UTF-8.
