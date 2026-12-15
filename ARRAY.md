<p align="center">
  <img src="docs/assets/array/hero.svg" alt="KingCobra arrays" width="900">
</p>

<p align="center">
  <a href="README.md">README</a> ·
  <a href="POINTER.md">Pointers</a> ·
  <a href="STRUCT.md">Structures</a> ·
  <a href="#declare">Declare</a> ·
  <a href="#memory">Memory</a> ·
  <a href="#index">Index</a> ·
  <a href="#functions">Functions</a> ·
  <a href="#grids">Grids</a> ·
  <a href="#heap">Heap</a> ·
  <a href="#helpers">Helpers</a> ·
  <a href="#traps">Traps</a> ·
  <a href="#cheat-sheet">Cheat sheet</a>
</p>

<p align="center">
  <img src="docs/assets/array/icon-array.svg" width="64" alt=""> <img src="docs/assets/array/icon-grid.svg" width="64" alt=""> <img src="docs/assets/array/icon-ruler.svg" width="64" alt=""> <img src="docs/assets/array/icon-copy.svg" width="64" alt=""> <img src="docs/assets/array/icon-slice.svg" width="64" alt=""> <img src="docs/assets/array/icon-sort.svg" width="64" alt="">
</p>

# Arrays in KingCobra

An **array** is a fixed number of values of one type, stored one after another in a single block of memory. Its length is part of its type: `int[5]` is five `int`s, always.

```kc
fn main() -> int {
    var a: int[5] = [10, 20, 30, 40, 50];
    a[2] = 99;
    println(a, len(a));          // [10, 20, 99, 40, 50] 5
    return 0;
}
```

Everything on this page was compiled and run with `kcs` 2.6.0 on Linux; the runnable programs are in [`examples/arrays/`](examples/arrays/) and give the same output with `-O0` and `-O1`. Arrays build on **[pointers](POINTER.md)** and are often combined with **[structures](STRUCT.md)**.

| | |
|--|--|
| **Size is fixed** | decided when you write the type, known at compile time |
| **Indexing starts at 0** | `a[0]` is the first cell, `a[len(a) - 1]` the last |
| **Contiguous** | cell `i` is `i × sizeof(element)` bytes after cell 0 |
| **Not bounds-checked** | indexing outside the array is *your* responsibility ([traps](#traps)) |
| **Becomes a pointer when passed** | the function gets the address, not the length |

---

## <a id="declare"></a>1. Declaring and filling an array

The type is `T[N]`, where `N` is a **constant expression** (a number, a `const`, or arithmetic on them).

```kc
const N = 4;
var a: int[5];            // five ints, all 0
var b: int[N * 2];        // a constant expression: eight ints
var c: float[3] = [1.5, 2.5, 3.5];
var d: u8[4] = [1, 2, 3, 4];
```

<p align="center"><img src="docs/assets/array/init.svg" alt="Five ways to fill an array" width="900"></p>

```kc
var a: int[5] = [10, 20, 30, 40, 50];   // every cell given
var p: int[3] = [7, 8];                 // short: the rest is 0  → [7, 8, 0]
var z: int[4] = [0; 4];                 // [value; count] repeats one value
var b: int[5];                          // no initializer: zero-filled
var s: u8[8] = "hi";                    // text, then zeros
```

Rules, each one checked against the compiler:

| Rule | What happens otherwise |
|------|------------------------|
| the length must be a constant | `var a: int[n];` → `error: array length must be a constant expression` |
| the length cannot be negative | `int[-1]` → `error: negative array length` |
| a literal needs a declared type | `let a = [1, 2, 3];` → `error: an array declaration needs an explicit type` |
| not more initializers than cells | `var b: int[2] = [1, 2, 3];` → `error: too many initializer elements [KC0901]` |
| every element must fit the type | `[1, 2, "x"]` for `int[3]` → `cannot convert *u8 to int [KC0302]` |
| a string must fit | `var a: u8[3] = "hello";` → `error: string literal does not fit the array` |
| an array cannot be assigned | `a = b;` → `error: cannot assign to an array` (copy it, [below](#copy)) |
| an array literal is an initializer only | `var names: *u8[3] = ["ann", "bob", "cy"];` → `array literals are only allowed as initializers` (`*u8[3]` is a pointer to an array; write `string[3]`) |

Elements of a literal may be any expressions, not just constants, for a local array: `var c: int[3] = [n, n * 2, 0];`. **Global** arrays need constants (numbers, strings, `&global`, nested array literals), because a global is laid into the program image at compile time:

```kc
var table: int[4] = [1, 2, 3, 4];
var grid: int[2][2] = [[1, 2], [3, 4]];
var fill: int[100] = [7; 100];
```

A length of `0` is accepted (`len` is `0`). A local array lives on the stack, which is about 8 MB on Linux: `int[1000000]` (8 MB) worked in the test, `int[2000000]` (16 MB) crashed with a segmentation fault. Use a global or the [heap](#heap) for big arrays.

### Element types

An array can hold any type with a size: integers, `bool`, `float`, pointers and structs.

<p align="center"><img src="docs/assets/array/sizes.svg" alt="Bytes per element for each type" width="900"></p>

```kc
var b: bool[3] = [true, false, true];
var h: u16[3]  = [1, 2, 65535];
var i: i32[2]  = [-1, 2000000000];
var f: float[2] = [1, 2.5];           // an int literal is converted
println(b, h, i, f);   // [true, false, true] [1, 2, 65535] [-1, 2000000000] [1, 2.5]
```

Narrow cells wrap like the type does: `h[2] += 1` on a `u16` cell holding `65535` gives `0`.

---

## <a id="memory"></a>2. What an array is in memory

<p align="center"><img src="docs/assets/array/memory.svg" alt="int[5] as five consecutive 8-byte cells" width="900"></p>

```kc
var a: int[4] = [1, 2, 3, 4];
println(&a[0], &a[1], &a[3]);          // 0x7ffd…2f0 0x7ffd…2f8 0x7ffd…308
println((&a[1] as int) - (&a[0] as int));   // 8
```

The address of `a[i]` is the address of `a[0]` plus `i × sizeof(element)`. That is the whole definition of indexing. Nothing is stored in front of the cells — there is no hidden length, no header. `len(a)` is a number the compiler already knows from the type.

```kc
println(len(a), sizeof(int[5]));       // 5 40
```

`sizeof` takes a **type**, not a variable: `sizeof(a)` is rejected with a confusing `use of an incomplete struct type [KC0306]` (it looks `a` up as a type name). `len` takes the variable.

An array name used as a value is **the address of its first cell** (`a as int == &a[0] as int` is `true`). That is why `var p: *int = a;` works, and why passing an array to a function passes a pointer. See [POINTER.md](POINTER.md).

---

## <a id="index"></a>3. Reading, writing and looping

```kc
var a: int[5] = [10, 20, 30, 40, 50];
a[2] = 99;                 // write
a[0] += 5;                 // compound assignment
a[4]++;                    // increment
println(a[1], a[len(a) - 1]);       // 20 51
```

The index must be an **integer** (`a[1.5]` is `error: array index must be an integer`). Any integer expression is fine: `a[i + 1]`, `a[n % len(a)]`.

### Looping

```kc
for (x in a) { println(x); }              // each value
for (i, x in a) { println(i, x); }        // index and value
for (i in 0..len(a)) { a[i] = a[i] / 10; }   // by index, to change cells
```

`for (x in a)` gives you a **copy** of each element (assigning to `x` leaves the array unchanged); write through the index (`a[i] = …`) to change the array. It works when the elements are integers, booleans, floats or pointers; for an array of structs or of arrays, loop over the index:

```kc
for (i in 0..len(ps)) { println(ps[i].x); }       // arrays of structs
```
```text
error: for (x in array): the elements must be integers, booleans, doubles or pointers
```

`for (x in a)` and `len` need an **array** (or a string), not a pointer — a pointer does not know its length; loop a pointer with a range, `for (i in 0..n)`.

### Printing

`println(a)` prints `[10, 20, 30]`, nested for grids. A `u8` array is printed as **text** (`println(s)` with `s: u8[8] = "hi"` prints `hi`), so print the numbers of a byte array with a loop:

```kc
var s: u8[8] = "hi";
println(s, len(s), s[0], s[2]);     // hi 8 104 0     ← s[0] is the byte 'h' = 104
```

Note that `len(s)` is the **array length (8)**, not the text length (2). Use `strlen(s)` for the text. `f"{a}"` and `str(a)` format an array the same way `println` does.

---

## <a id="functions"></a>4. Arrays and functions

<p align="center"><img src="docs/assets/array/decay.svg" alt="An array turns into a pointer when passed" width="900"></p>

An array passed to a function becomes a pointer to its first cell — the callee works on the **same memory**, and does **not** know the length. Pass the length yourself:

```kc
fn total(p: *int, n: int) -> int {
    var t = 0;
    for (i in 0..n) { t += p[i]; }
    return t;
}

fn bump(p: *int, n: int) { for (i in 0..n) { p[i]++; } }

fn main() -> int {
    var a: int[4] = [1, -2, 3, 4];
    println(total(a, len(a)));          // 6
    bump(a, len(a));
    println(a);                         // [2, -1, 4, 5]
    return 0;
}
```

| Wish | Do this |
|------|---------|
| read an array | `fn f(p: *int, n: int)` and call `f(a, len(a))` (`f(&a[0], len(a))` is the same) |
| change the caller's array | write through `p[i]` — the callee sees the caller's cells |
| "return" an array | functions **cannot return arrays** (`error: functions cannot return arrays (return a pointer)`); take an output pointer, or return a heap pointer |
| know the length inside | there is no way; pass it as a second parameter |

```kc
fn fill_squares(out: *int, n: int) {
    for (i in 0..n) { out[i] = i * i; }
}
var sq: int[5];
fill_squares(sq, len(sq));              // [0, 1, 4, 9, 16]
```

**Do not write a parameter as `int[3]`**; an array does not convert to it (`cannot convert *int to int[3] [KC0302]`). Use `*int`.

A struct that **contains** an array is different: the array is part of the struct's value, so passing or assigning the struct copies the array too ([STRUCT.md](STRUCT.md)):

```kc
struct Buf { n: int, data: int[3] }
var a: Buf; a.data[0] = 5;
var b = a;  b.data[0] = 50;
println(a.data, b.data);               // [5, 0, 0] [50, 0, 0]
```

### <a id="copy"></a>Copying and comparing

An array cannot be assigned (`a = b` is rejected), and `a == b` compares **addresses**, so two arrays with the same contents are *not* equal (`false` in the test). Copy and compare with the memory built-ins:

```kc
var copy: int[5];
memcpy(&copy[0], &src[0], sizeof(int[5]));   // copy 40 bytes
memset(&copy[0], 0, sizeof(int[5]));         // zero them
var same = memcmp(&a[0], &b[0], sizeof(int[3])) == 0;
```

or a loop. `memcpy(dst, src, bytes)` takes a size in **bytes**: `sizeof(int[5])`, or `n * sizeof(int)`.

---

## <a id="grids"></a>5. Arrays of arrays: grids

```kc
var m: int[3][4];                 // 3 rows of 4
for (i in 0..3) { for (j in 0..4) { m[i][j] = i * 10 + j; } }
println(m);        // [[0, 1, 2, 3], [10, 11, 12, 13], [20, 21, 22, 23]]
println(len(m), len(m[0]), sizeof(int[3][4]));    // 3 4 96
```

<p align="center"><img src="docs/assets/array/grid.svg" alt="A 3 by 4 table stored row after row" width="900"></p>

`int[3][4]` is three rows, each an `int[4]`, laid **row after row** ("row-major"). The cell `m[r][c]` is at flat position `r × 4 + c`:

```kc
var flat: *int = &m[0][0];
println(flat[5], m[1][1]);                    // 11 11
println((&m[1][0] as int) - (&m[0][0] as int));   // 32 bytes = one row of 4 × 8
```

So walk a grid row by row (the inner loop over the *last* index) for the best memory order. More dimensions work the same way, and nested literals initialize them:

```kc
var cube: int[2][2][2] = [[[1, 2], [3, 4]], [[5, 6], [7, 8]]];
println(cube[1][0][1]);                       // 6
var id: int[3][3];
for (i in 0..3) { for (j in 0..3) { id[i][j] = i == j ? 1 : 0; } }
```

Pass a grid to a function as a pointer to its first cell plus the dimensions: `fn trace(p: *int, rows: int, cols: int)` reads `p[r * cols + c]`.

`for (r in grid)` is **not** allowed (a row is an array, not a number); loop over indices.

### Arrays of structs

```kc
struct P { x: int, y: int }
var ps: P[3];
ps[0].x = 1; ps[0].y = 2;
ps[2] = P { x: 7, y: 8 };
println(ps);                    // [P { x: 1, y: 2 }, P { x: 0, y: 0 }, P { x: 7, y: 8 }]
println(sizeof(P[3]), len(ps)); // 48 3
var pp: *P = &ps[0];
println(pp[2].y, (pp + 1)->x);  // 8 0
var lits: P[2] = [P { x: 1, y: 2 }, P { x: 3, y: 4 }];
```

The stride is `sizeof(P)`, so `pp + 1` moves by one whole struct. Remember that structs must be declared **before** they are used by value.

### Arrays of strings and of functions

`string[N]` is an array of strings (each cell is an 8-byte pointer) and takes an ordinary literal; `qsort`, `bsearch` and `for (x in names)` work on it. See [STRING.md](STRING.md#toolkit):

```kc
var names: string[3] = ["ann", "bob", "cy"];
println(names[1], len(names), sizeof(string[3]));     // bob 3 24
```

Do not write `*u8[3]` for this: it means *a pointer to an array of three bytes*, and the literal is rejected with `array literals are only allowed as initializers`. There is no array-of-functions type with a literal; keep the addresses in an `int[N]` and cast on the way out:

```kc
fn a() -> int { return 1; }
fn b() -> int { return 2; }
var fs: int[2];
fs[0] = a as int; fs[1] = b as int;
var f = fs[1] as fn() -> int;
println(f());                                                  // 2
```

---

## <a id="heap"></a>6. Arrays whose size you decide at run time

An array length must be a constant. When the size is only known at run time, allocate memory yourself and use it through a pointer — the pointer indexes just like an array:

```kc
fn make(n: int) -> *int {
    var p = alloc(n * sizeof(int)) as *int;   // alloc gives zeroed memory
    for (i in 0..n) { p[i] = i + 1; }
    return p;
}

var p = make(5);
println(p[0], p[4]);                          // 1 5
p = realloc(p, 10 * sizeof(int)) as *int;     // grow; old cells are kept
p[9] = 90;
println(p[4], p[9], p[7]);                    // 5 90 0   (new cells are zero)
free(p);
```

A pointer has no length, so keep `n` next to it — usually in a struct:

```kc
struct Vec { data: *int, len: int, cap: int }
```

Free what you allocate, once. Freeing twice stops the program (`double free`, exit 70); see [ERROR.md](ERROR.md).

### Slices

`a[lo..hi]` (end excluded), `a[..hi]` and `a[lo..]` work on arrays, strings and pointers.

<p align="center"><img src="docs/assets/array/slices.svg" alt="A slice is a heap copy" width="900"></p>

```kc
var a: int[6] = [10, 20, 30, 40, 50, 60];
var s = a[1..4];                  // 20, 30, 40  — a NEW heap block
s[0] = 999;
println(a[1], s[0], s[1], s[2]);  // 20 999 30 40     a is unchanged
free(s);
```

A slice is a **copy**, typed `*int`: writing to it never changes the original, `len(s)` is an error (a pointer does not know its length — remember the length yourself: `hi - lo`), and `free(s)` returns the memory. On a string, `txt[0..5]` gives `hello` from `"hello world"`.

### Destructuring

```kc
let [x, y, ...rest] = a;
println(x, y, len(rest), rest);    // 10 20 4 [30, 40, 50, 60]
```

`...rest` collects the remaining cells and, unlike a slice, remembers how many there are, so `len(rest)` works.

---

## <a id="helpers"></a>7. Built-in array helpers

These take an array and a function. The function arguments are plain functions, as in [`examples/arrays/algorithms.kc`](examples/arrays/algorithms.kc):

```kc
fn cmp(a: int, b: int) -> int { return a - b; }
fn pos(x: int) -> bool { return x > 0; }
fn add(a: int, b: int) -> int { return a + b; }
fn show(x: int) { println(x); }

var a: int[6] = [5, 2, 9, 1, 7, 3];
qsort(a, cmp);                                  // [1, 2, 3, 5, 7, 9]
println(bsearch(a, 7, cmp), bsearch(a, 4, cmp)); // 4 -1      index, or -1
println(sum(a), any(a, pos), all(a, pos));       // 27 true true
println(find(a, pos), find_index(a, pos));       // 1 0       first match, its index
println(reduce(a, add), reduce(a, add, 100));    // 27 127    with an optional start value
each(a, show);                                   // prints 1 2 3 5 7 9
```

| Helper | Does | Function it takes |
|--------|------|-------------------|
| `qsort(a, cmp)` | sort in place | `cmp(a, b) -> int`: negative, zero or positive |
| `bsearch(a, key, cmp)` | binary search in a **sorted** array; index or `-1` | same `cmp` |
| `sum(a)` | add all elements | — |
| `any(a, f)` · `all(a, f)` | does one / do all elements satisfy `f`? | `f(x) -> bool` |
| `find(a, f)` · `find_index(a, f)` | first match, or its index | `f(x) -> bool` |
| `reduce(a, f[, start])` | fold with `f` | `f(acc, x) -> int` |
| `each(a, f)` | call `f` on every element | `f(x)` that returns **nothing** (a function returning `int` is rejected: `cannot convert fn(int) -> int to fn(int) -> void`) |

Counting and lookup tables are plain arrays indexed by a value:

```kc
var cnt: int[10];
var xs: int[5] = [3, 1, 4, 1, 5];
for (x in xs) { cnt[x]++; }
println(cnt);                     // [0, 2, 0, 1, 1, 1, 0, 0, 0, 0]
```

---

## <a id="traps"></a>8. Traps and errors

<p align="center"><img src="docs/assets/array/bounds.svg" alt="Out-of-bounds access" width="900"></p>

<img src="docs/assets/array/icon-warn.svg" width="48" align="left" alt="">

**There is no bounds check.** Indexing outside `0 .. len-1` reads or writes whatever is next to the array:

```kc
var a: int[3] = [1, 2, 3];
println(a[3]);          // no error: reads the cell after the array (0 in the test)
a[3] = 99;              // no error: writes into whatever lives there
println(a[-1]);         // no error: read a neighbouring variable (777 in the test)
println(a[100000000]);  // Segmentation fault, exit 139
```

What an out-of-range access hits depends on the stack layout, so it can be harmless today and corrupt a variable after an unrelated edit. Guard indexes that come from outside:

```kc
if (i >= 0 && i < len(a)) { println(a[i]); }
```

For a crash, build with `-g` and run under `gdb` ([ERROR.md](ERROR.md#runtime)).

| Mistake | What you get |
|---------|--------------|
| `var a: int[n];` with a variable `n` | compile error: `array length must be a constant expression` |
| `let a = [1, 2, 3];` | compile error: `an array declaration needs an explicit type` |
| `a = b;` | compile error: `cannot assign to an array` |
| `len(p)` on a pointer | compile error: `len needs a string or an array (a pointer does not know its length)` |
| `for (x in p)` on a pointer | compile error: `for (x in ...) needs an array or a string (use a range, 0..n, for pointers)` |
| returning an array | compile error: `functions cannot return arrays (return a pointer)` |
| a parameter `int[3]` | `cannot convert *int to int[3] [KC0302]` |
| `a == b` on arrays | compiles; compares addresses, so it is `false` for two separate arrays |
| `sizeof(a)` on a variable | compile error `use of an incomplete struct type [KC0306]` (misleading): write `sizeof(int[5])` |
| `a[i]` past the end | **no error**: wrong data or `Segmentation fault` |
| `len` of a `u8` text array | the array length, not the text length: use `strlen` |
| `p[1..3]` then `len(s)` | compile error: a slice is a pointer |

### Bare metal

On `--target=flat` (and with `-ffreestanding`) the built-in `len` needs the runtime and is refused:

```text
error: the built-in 'len' needs the runtime (builtins.kc): drop -ffreestanding / -nostdlib, or add import "builtins.kc";
```

Use a constant instead — `const N = 4; var tbl: int[N] = …; for (var i = 0; i < N; i++) …`. Global arrays with constant initializers are placed in the image; a zero-initialized array of a few kilobytes does not need an allocator. See [RISCV.md](RISCV.md) for memory-mapped tables on RISC-V.

---

## <a id="cheat-sheet"></a>Cheat sheet

<p align="center"><img src="docs/assets/array/icon-chip.svg" width="56" alt=""></p>

```kc
var a: int[5];                      // zeroed
var b: int[3] = [1, 2, 3];          // literal
var c: int[4] = [0; 4];             // repeat
var g: int[3][4];                   // 3 rows of 4, row-major

a[i]  a[i] = v  a[i] += v  a[i]++   // 0-based, no bounds check
len(a)   sizeof(int[5])             // 5  and  40 (a type, not a variable)
for (x in a)   for (i, x in a)   for (i in 0..len(a))

f(a, len(a))        // fn f(p: *int, n: int)  — same memory, pass the length
&a[0]   a as *int   // pointer to the first cell
memcpy(&dst[0], &src[0], sizeof(int[5]))     // copy (a = b is an error)

a[lo..hi]           // heap copy (*int) — free() it
let [x, y, ...rest] = a;                    // destructure
alloc(n * sizeof(int)) as *int              // runtime-sized
qsort  bsearch  sum  any  all  find  find_index  reduce  each
```

| Type | Bytes per cell |
|------|----------------|
| `u8` `bool` | 1 |
| `u16` | 2 |
| `i32` | 4 |
| `int` `float` pointer | 8 |
| struct | `sizeof(Struct)` |

See also: **[POINTER.md](POINTER.md)** · **[STRUCT.md](STRUCT.md)** · **[FUNCTION.md](FUNCTION.md)** · **[ERROR.md](ERROR.md)** · **[GRAMMAR.md](GRAMMAR.md)**
