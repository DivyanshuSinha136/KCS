<p align="center">
  <img src="docs/assets/pointer/hero.svg" alt="KingCobra pointers: define, follow, move, cast, free" width="900">
</p>

<p align="center">
  <a href="README.md">README</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="GRAMMAR.md">Grammar</a> ·
  <a href="FUNCTION.md">Functions</a> ·
  <a href="kcs.toml.md">kcs.toml</a> ·
  <a href="RISCV.md">RISC-V</a> ·
  <a href="#define">Define</a> ·
  <a href="#work">How they work</a> ·
  <a href="#arithmetic">Arithmetic</a> ·
  <a href="#cast">Casting</a> ·
  <a href="#heap">Heap</a> ·
  <a href="#pitfalls">Pitfalls</a>
</p>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

A **pointer** is a variable that holds an **address** — the place in memory where some other value lives. Pointers let a function change its caller's data, build linked structures, talk to hardware registers, and reinterpret bytes as something else. KingCobra's pointers are the plain machine kind: fast and direct, with **no bounds checks and no ownership rules**. This page explains how to **define** them, how they **work**, and how to **cast** them.

All programs here were compiled and run with `kcs` 2.6.0 on x86-64 Linux; the full versions are in [`examples/pointers/`](examples/pointers/). The pointer model is the same on every target (the only difference is the size, 8 bytes on 64-bit targets and 4 on `riscv32`).

## Contents

1. [Define: types and declarations](#define)
2. [How they work: `&`, `*`, `->`, `[]`](#work)
3. [Pointers and functions](#functions)
4. [Arithmetic and comparison](#arithmetic)
5. [Casting](#cast)
6. [The heap: `alloc`, `free`, `realloc`](#heap)
7. [Arrays, strings and pointers](#arrays)
8. [Pointers to structs: lists and trees](#structs)
9. [Function pointers](#fnptr)
10. [Raw memory and hardware](#raw)
11. [Pitfalls and how the compiler helps](#pitfalls)
12. [Cheat sheet](#cheat)

<a id="define"></a>
## <img src="docs/assets/pointer/icon-arrow.svg" width="34" align="top" alt=""> Define: types and declarations

<p align="center"><img src="docs/assets/pointer/anatomy.svg" alt="var p: *int = &x; with name, pointer, element type and address-of marked, plus a list of pointer types" width="900"></p>

`*T` is "pointer to `T`". **Stars come first and array sizes come last**, so `*int` is a pointer to `int`, `int[4]` is an array of four ints, and `*int[4]` is a *pointer to* an array of four.

| Type | Meaning |
|---|---|
| `*int`, `*u8`, `*float`, `*bool`, `*u32`, … | pointer to that type |
| `**int` | pointer to a pointer to `int` |
| `*Node` | pointer to a struct (also a generic `*T`) |
| `*void` | any address; it cannot be dereferenced until you cast it |
| `*u8` and `string` | the same thing: a pointer to NUL-terminated bytes |
| `fn(int) -> int` | a [function pointer](#fnptr) |

```kc
var x = 10;
let p = &x;                 // p: *int, the type is inferred
var q: *int;                // declared, not set: a local pointer starts as null
var gp: *int = &g;          // a global pointer may be initialised with &global
```

* **Pointers are one word**: `sizeof(*int)` is 8 on `x86-64`, `riscv64`, `aarch64` and 4 on `riscv32`. `sizeof(int)` is 8 on the 64-bit targets too, so a pointer fits in an `int` (convert with `as`).
* **Zero-initialised**: a local or global pointer without an initializer is **`null`**. `null` is the empty pointer; it converts to any pointer type.
* **Type aliases** make complicated pointer types readable: `type IntPtr = *int;` or `typedef *int IntPtr;`.
* **An array of pointers** is written with an alias, because `*int[3]` means "pointer to an array":

```kc
type IntPtr = *int;
var ptrs: IntPtr[3];                 // three pointers
ptrs[0] = &x; ptrs[1] = &y; ptrs[2] = &z;
for (i in 0..3) { *ptrs[i] += 10; }  // changes x, y and z
```

* `typeof(p)` is `"pointer"` (and `"string"` for a `*u8`); `p` prints as an address (`println(p)` → `0x7ffe…`, `printf("%p", p)` too). Addresses change from run to run.

<a id="work"></a>
## <img src="docs/assets/pointer/icon-target.svg" width="34" align="top" alt=""> How they work

`&` makes a pointer (the **address of**); `*` follows one (the **value at**). They undo each other: `*&x` is `x`.

```kc
// examples/pointers/basics.kc
var x = 10;
let p = &x;
*p = 20;                  // writes through the pointer
println(x);               // 20: x itself changed
```

<p align="center"><img src="docs/assets/pointer/indirection.svg" alt="pp points to p, p points to x; *pp is p and **pp is x" width="900"></p>

### What you can take the address of

| Expression | Result |
|---|---|
| `&x` | pointer to a local or global variable |
| `&a[i]` | pointer to one array element (`&a[0]` is the array's start) |
| `&s.field` | pointer to one field of a struct |
| `&g` | pointer to a global (global initialisers may use it) |
| `&p` | pointer to a pointer variable → `**T` |
| `fnaddr(f)` | the address of a function, as an integer (see [function pointers](#fnptr)) |

### Reading and writing through a pointer

| Written | Meaning |
|---|---|
| `*p` | the value `p` points to (read) |
| `*p = v`, `*p += 1` | write / update it |
| `p[i]` | element `i`; exactly `*(p + i)` |
| `p->f` or `p.f` | field `f` of the struct `p` points to (the dot also works on pointers) |
| `(*p).f` | the same, spelled out |
| `**pp` | follow two arrows |

```kc
var s = P { x: 1, y: 2 };
let ps = &s;
ps->x = 7; ps.y = 8; (*ps).x += 1;       // three ways to reach a field
println(s.x, s.y);                        // 8 8
let py = &s.y; *py = 99;                  // a pointer to just one field
```

Running the whole of `basics.kc` prints `20 true 3 4 3 true 3 2 30 8 8 99 6`, one value per line, matching the comments in the file.

### Truth and null

A pointer is **true** when it is not null, so `if (p)` and `if (!p)` work, as does `p == null` / `p != null`.

```kc
var np: *int = null;
if (np) { println("yes"); } else { println("no"); }    // no
```

<a id="functions"></a>
## <img src="docs/assets/pointer/icon-swap.svg" width="34" align="top" alt=""> Pointers and functions

KingCobra passes arguments **by value**: a function gets a *copy*. Pass a pointer when it should change the original, or when copying a big value is wasteful.

```kc
fn swap(a: *int, b: *int) { let t = *a; *a = *b; *b = t; }
fn divmod(a: int, b: int, q: *int, r: *int) { *q = a / b; *r = a % b; }   // "out" parameters

var a = 1; var b = 2; swap(&a, &b);                       // a = 2, b = 1
var q: int; var r: int; divmod(17, 5, &q, &r);            // q = 3, r = 2
```

* **Arrays are passed as pointers** to their first element, so the function sees (and can change) the caller's array. It does not know the length, so pass it too:

```kc
fn sum(p: *int, n: int) -> int { var s = 0; for (i in 0..n) { s += p[i]; } return s; }

var arr: int[5] = [1, 2, 3, 4, 5];
sum(&arr[0], 5);          // 15
sum(arr, 5);              // 15: an array turns into *int where a pointer is expected
sum(&arr[2], 3);          // 12: any starting point works, so this sums 3, 4, 5
```

* **Structs are passed and returned by value** (copied). Pass `*Struct` to modify the caller's copy; inside a method, `self` is already a pointer.
* **A pointer to a pointer** lets a function change *which* object a caller points to:

```kc
fn push(head: **Node, v: int) {
    let n = alloc(sizeof(Node)) as *Node;
    n->value = v; n->next = *head; *head = n;      // *head is the caller's pointer
}
var head: *Node = null;
push(&head, 1); push(&head, 2); push(&head, 3);    // the list is 3 -> 2 -> 1
```

* **Never return the address of a local.** The variable dies when the function returns and its stack slot is reused:

```kc
fn dangling() -> *int { var local = 42; return &local; }
let d = dangling(); let junk = dangling();
println(*d);              // prints garbage (it printed 140061506303568): the slot was reused
```

The full set (including `swap`, `divmod`, `fill(&ps[0], 3)` for struct arrays and `**Node`) is in `examples/pointers/functions.kc`.

<a id="arithmetic"></a>
## <img src="docs/assets/pointer/icon-ruler.svg" width="34" align="top" alt=""> Arithmetic and comparison

<p align="center"><img src="docs/assets/pointer/arith.svg" alt="p + 1 moves one element: 8 bytes for *int, 1 byte for *u8" width="900"></p>

Adding to a pointer moves it by **elements**, not bytes: `p + 1` is `sizeof(T)` bytes further on. That is why `p[i]` and `*(p + i)` agree for every element type.

| Operation | Result |
|---|---|
| `p + n`, `p - n` | a pointer `n` elements away (`p[-1]` also works) |
| `p++`, `p--`, `p += n`, `p -= n` | move `p` itself |
| `p - q` | the number of **elements** between two pointers of the same type (a signed integer) |
| `p == q`, `p != q`, `p < q`, `p >= q`, … | compare addresses |
| `p == null`, `p != null`, `if (p)`, `!p` | null tests |

```kc
var a: int[4] = [1, 2, 3, 4];
let pa = &a[0];
println(*(pa + 2), pa[3]);        // 3 4
let pb = pa + 3;
println(pb - pa, pb > pa);        // 3 true      (elements, not bytes)
var r = pa; r++; r += 1;          // r moves by 2 elements
println(*r);                      // 3
```

**To count bytes, use a byte pointer** (`*u8`), or compare the addresses as integers:

```kc
let up = &a[3] as usize; let dn = &a[0] as usize;
println((up - dn) / 8);           // 3: byte distance / sizeof(int)
```

**Not allowed** (compile error `KC0301`, "invalid operands to a binary operator"): `p * 2`, `p + q`, `-p`.

> **There is no bounds check.** `p[100]` reads whatever is 800 bytes after `p`, and `a[5]` on an `int[3]` writes past the array without complaint. A pointer does not know how long its array is (`len(p)` is a compile error: *"a pointer does not know its length"*). Carry the length yourself.

<a id="cast"></a>
## <img src="docs/assets/pointer/icon-cast.svg" width="34" align="top" alt=""> Casting

<p align="center"><img src="docs/assets/pointer/casts.svg" alt="The same eight bytes read through *u8, *u16 and *u32 views show different values" width="900"></p>

### The rule

Pointers of **different types do not convert implicitly**. Everything that changes the type goes through **`as`**, and the compiler tells you where:

```text
error: cannot convert *float to *int [KC0302]
   let p: *int = &y;
   = help: use `as` between integers, floats and pointers (kcs explain KC0302)
```

| From → to | Needs `as`? | Notes |
|---|---|---|
| `*T` → `*U` (different types) | **yes** | reinterprets the memory; nothing is converted |
| any `*T` → `*void` | no | `let v: *void = p;` |
| `*void` → any `*T` | no (when assigned or passed) | `let ip: *int = v;` — you may also write `as *int` |
| `alloc(n)` → `*T` | no | it returns an untyped pointer; `let m: *int = alloc(8);` works |
| `string` ↔ `*u8` | no | they are the same type |
| `null` → any pointer | no | and `0` is accepted where a pointer is expected |
| pointer → `int` / `usize` | **yes** | `p as int`, `p as usize` |
| integer → pointer | **yes** | `addr as *int` |
| `float` ↔ `int` | **yes** | a **value** conversion (see below) |

Between pointers and integers, `as` keeps the bits: `(p as int) as *int` is `p` again.

### Reinterpreting memory

A pointer cast does not move or convert bytes; it changes how they are **read and written**. The machine is little-endian, so the low byte comes first:

```kc
// examples/pointers/casts.kc
var x = 0x0102030405060708;
let p = &x;
let b = p as *u8;                  println(b[0], b[1], b[7]);       // 8 7 1
let h = p as *u16;                 println(h[0]);                   // 1800   (0x0708)
let w = p as *u32;                 println(w[0], w[1]);             // 84281096 16909060
```

* **The pointer's type decides the width of every load and store.** Through a `*u32`, `*p = 0x1FFFFFFFF` writes four bytes and keeps the low 32 bits.
* **The pointer's type decides the sign.** A byte `200` is `200` through `*u8` and `-56` through `*i8`:

```kc
var v: u8 = 200;
println(*(&v), *(&v as *i8));      // 200 -56
```

### Pointer casts versus value casts

`as` between **numbers** converts the *value*; `as` between **pointers** reinterprets the *memory*. To see the bits of a float, cast its address:

```kc
var f: float = 1.0;
println(f as int);                          // 1                  the value
println((&f as *u64)[0] == 0x3FF0000000000000);   // true         the IEEE-754 bits
```

### Overlaying a struct on raw bytes

```kc
struct Hdr { tag: u8, len: u16, id: u32 }
let raw = alloc(sizeof(Hdr));        // untyped memory
let hh = raw as *Hdr;                // now it is a header
hh->tag = 7; hh->len = 300; hh->id = 123456;
println(hh->tag, hh->len, hh->id, sizeof(Hdr));     // 7 300 123456 8
```

`sizeof(Hdr)` is **8**, not 7: fields are aligned (`len` sits at offset 2, `id` at offset 4). When you overlay a struct on a protocol or a hardware layout, check `sizeof` and the field order. A struct with a pointer, `{ a: u8, p: *int, b: u16 }`, takes 24 bytes (`p` is aligned to 8).

### Pointers as numbers

```kc
let addr = p as int;                 // pointer -> integer
let back = addr as *int;             // integer -> pointer
println(*back == x);                 // true
println(is_aligned(addr, 8));        // true: ints are 8-byte aligned
let up = align_up(13, 8);            // 16
```

Casting an arbitrary integer and dereferencing it (`*(0x1000 as *int)`) reads that address — a segmentation fault on a normal OS, a register on a microcontroller (see [raw memory](#raw)).

<a id="heap"></a>
## <img src="docs/assets/pointer/icon-heap.svg" width="34" align="top" alt=""> The heap: `alloc`, `free`, `realloc`

<p align="center"><img src="docs/assets/pointer/heap.svg" alt="alloc returns zeroed memory, you use it, free returns it to a quarantine; double free and freeing a stack address are caught" width="900"></p>

Local variables live on the stack and vanish when the function returns. Memory that must **outlive** a call comes from the heap:

| Function | Meaning |
|---|---|
| `alloc(n)` | `n` bytes of **zeroed** memory (an untyped pointer) |
| `free(p)` | give it back; `free(null)` is allowed |
| `realloc(p, n)` | resize, keeping the contents |
| `memcpy(dst, src, n)`, `memmove`, `memset(p, v, n)`, `memcmp(a, b, n)` | byte operations (sizes in **bytes**) |
| `sizeof(T)` | the size of a **type**, for `alloc(n * sizeof(T))` |
| `is_freed(p)` | `true` if `p` is a heap block that was already freed |
| `align_up(v, a)`, `is_aligned(v, a)` | alignment helpers |

```kc
let m = alloc(32) as *int;          // room for 4 ints (the cast is optional)
m[0] = 11; m[3] = 44;
println(m[0] + m[3]);               // 55
free(m);
```

Rules of thumb: **every `alloc` has exactly one `free`**; free in the function that owns the object; set a freed pointer to `null` if it stays in scope; and use **`defer`** so every exit path frees:

```kc
fn mk(n: int) -> Buf { return Buf { data: alloc(n) as *u8, len: n }; }
let b = mk(4);
defer free(b.data);                 // runs when the block ends, even after an early return
```

### What the runtime catches

| Mistake | What happens |
|---|---|
| `free(p)` twice | prints `double free` and stops with **exit status 70** |
| `free(&local)` or any pointer `alloc` did not return | prints `free of a pointer that alloc did not return` and stops (exit 70) |
| `free(null)` | fine, does nothing |
| reading a freed block | **not** caught: freed blocks wait in a quarantine (4,096 blocks; 64 on bare metal), so you read the old data instead of crashing. It is still a bug |
| writing past a block | **not** caught |

### Two-dimensional data

```kc
let rows = alloc(3 * sizeof(*int)) as **int;
for (i in 0..3) {
    rows[i] = alloc(3 * sizeof(int)) as *int;
    for (j in 0..3) { rows[i][j] = i * 3 + j; }
}
println(rows[2][1]);                // 7
for (i in 0..3) { free(rows[i]); }  // free the inner blocks first, then the outer
free(rows);
```

<a id="arrays"></a>
## <img src="docs/assets/pointer/icon-chain.svg" width="34" align="top" alt=""> Arrays, strings and pointers

* **An array turns into a pointer** to its first element wherever a pointer is expected (`sum(arr, 5)`).
* **`var c = a;` does not copy an array** — `c` becomes a `*int` to the *same* storage:

```kc
var a: int[3] = [1, 2, 3];
var c = a;                  // typeof(c) is "pointer"
c[0] = 9;
println(a[0]);              // 9: they share the memory
```

  An array declaration needs a literal (`var d: int[3] = a;` is the error *"an array needs an array literal initializer"*). To copy, use `memcpy(&dst[0], &a[0], 3 * sizeof(int))`. **Structs, in contrast, are copied** by assignment.
* **Slices are copies**: `a[1..3]` makes a new heap array; changing it does not change `a`.
* **Strings are `*u8`** — pointers to bytes that end with a NUL. `s[i]` is a byte, `s + 1` is the string without its first character, and `s as *u8` costs nothing:

```kc
let s = "hello";
let t = s + 1;              // "ello": pointer arithmetic on a string
println(t, (s as *u8)[1]);  // ello 101
```

  **String literals are read-only.** `var s = "abc"; s[0] = 65;` crashes (segmentation fault). To change text, copy it first: `strdup(s)` or `buffer_from(s)`.
* `sizeof(T)` takes a **type** (`sizeof(int[3])` is 24); you cannot write `sizeof(a)`.

<a id="structs"></a>
## <img src="docs/assets/pointer/icon-chain.svg" width="34" align="top" alt=""> Pointers to structs: lists and trees

A struct cannot contain itself, but it can contain a **pointer** to its own type — that is how lists and trees are built:

```kc
// examples/pointers/tree.kc
struct Node { value: int, left: *Node, right: *Node }

fn insert(root: *Node, v: int) -> *Node {
    if (root == null) { let n = alloc(sizeof(Node)) as *Node; n->value = v; return n; }
    if (v < root->value) { root->left = insert(root->left, v); } else { root->right = insert(root->right, v); }
    return root;
}
fn walk(n: *Node) { if (n == null) { return; } walk(n->left); print(n->value); walk(n->right); }
fn destroy(n: *Node) { if (n == null) { return; } destroy(n->left); destroy(n->right); free(n); }

var root: *Node = null;
let ks: int[6] = [5, 2, 8, 1, 9, 3];
for (k in ks) { root = insert(root, k); }
walk(root);                 // 1 2 3 5 8 9, in order (one per line: print ends with a newline)
destroy(root);              // post-order: children first, then the node
```

`alloc` returns **zeroed** memory, so a new node's `left` and `right` are already `null`. Generic functions take `*T` the same way: `fn first<T>(p: *T) -> T { return *p; }`.

<a id="fnptr"></a>
## <img src="docs/assets/pointer/icon-func.svg" width="34" align="top" alt=""> Function pointers

A function has an address too. The type is `fn(A, B) -> R`; named functions and lambdas both fit.

```kc
fn add(a: int, b: int) -> int { return a + b; }
fn mul(a: int, b: int) -> int { return a * b; }

struct Ops { name: string, f: fn(int, int) -> int }
impl Ops { fn call(self, a: int, b: int) -> int { return self.f(a, b); } }

var tbl: Ops[2] = [Ops { name: "add", f: add }, Ops { name: "mul", f: mul }];
for (i in 0..2) { println(tbl[i].name, tbl[i].call(6, 7)); }     // add 13 / mul 42

fn apply(f: fn(int) -> int, x: int) -> int { return f(x); }
var fp: fn(int) -> int = dbl;                // a variable of function-pointer type
println(apply(dbl, 21), fp(4));              // 42 8
```

* `fnaddr(f)` gives the function's address **as an integer**, and `callp(addr, args…)` calls such an address: `callp(fnaddr(dbl), 8)` is `16`. Use them to store code addresses in tables or hardware vectors (see [RISC-V](RISCV.md#bare-metal)).
* A lambda **captures variables by value**, so capturing a **pointer** copies the address — and both lambda and caller still see the same pointee:

```kc
let k = 10; let cap = &k;
let lam = fn(n: int) -> int { return n + *cap; };
println(lam(5));                            // 15
```

<a id="raw"></a>
## <img src="docs/assets/pointer/icon-target.svg" width="34" align="top" alt=""> Raw memory and hardware

On bare metal, a device register is just an address. Cast the number to the right pointer type; the **type is the register width**:

```kc
const UART = 0x10000000;                     // QEMU virt, a 16550
fn putc(c: int) { *(UART as *u8) = c as u8; }                 // one byte store
fn status() -> int { return *((UART + 5) as *u8) as int; }    // line-status register
fn mmio_w32(a: int, v: int) { *(a as *u32) = v as u32; }      // a 32-bit register
```

* Use the **exact width** the hardware wants (`*u8`, `*u16`, `*u32`); a wider or narrower access can fault or hit the wrong register.
* Some CPUs fault on **misaligned** accesses (RISC-V cores often do); keep `*u32` addresses 4-aligned.
* `unsafe { … }` is accepted as an ordinary block that marks code you want reviewers to look at; it does not change what the compiler allows.
* For the full bare-metal story (memory map, interrupts, boot) see [RISCV.md](RISCV.md).

<a id="pitfalls"></a>
## <img src="docs/assets/pointer/icon-warn.svg" width="34" align="top" alt=""> Pitfalls and how the compiler helps

| Mistake | What you see | Fix |
|---|---|---|
| Dereferencing `null` (`*np`, `np[0] = 3`) | segmentation fault (exit 139) | test `if (p)` first |
| Writing to a string literal | segmentation fault | copy with `strdup` first |
| Returning `&local` | garbage values later | allocate, or return the value |
| Using a pointer after `free` | old data, no crash | `p = null;` after `free(p);` |
| `free` twice | `double free`, exit 70 | one owner frees once |
| `a[i]` / `p[i]` past the end | silently reads or writes other memory | pass and check lengths |
| `var c = a;` expecting a copy | `c` aliases `a` | `memcpy` into a second array |
| `p + 1` expecting one byte | it moved `sizeof(T)` bytes | use a `*u8` |
| Different pointer types | `cannot convert *float to *int [KC0302]` | add `as *int` — and make sure you mean it |
| `*v` on a `*void` | `cannot dereference a void pointer [KC0303]` | cast first: `*(v as *int)` |
| `*x` on a non-pointer | `cannot dereference a non-pointer [KC0303]` | you wanted `&x` or just `x` |
| `x->y` on a non-pointer | `'->' needs a pointer to a struct` | use `x.y` |
| `p * 2`, `p + q`, `-p` | `invalid operands to a binary operator [KC0301]` | cast to `int` first if you really mean it |
| `len(p)` | `a pointer does not know its length` | carry the length |
| `int` assigned from a pointer | `cannot convert *int to int [KC0302]` | `p as int` |

`kcs explain KC0302` (or any code) prints a longer explanation with an example.

<a id="cheat"></a>
## Cheat sheet

```kc
var x = 5;           let p = &x;         // address of
*p = 6;              println(*p);        // value at
let q: *int = null;  if (!q) { … }       // null test
p[i]   *(p + i)   p + 1   p - q          // elements, not bytes
p->f   p.f   (*p).f                      // struct fields through a pointer
**pp                                     // two arrows
p as int   addr as *int   p as *u8       // casts: as is required, except to *void
let m = alloc(n * sizeof(T)) as *T;  free(m);   // heap, zeroed
defer free(m);                           // free on every exit path
fnaddr(f)   callp(addr, a, b)            // function addresses
*(0x10000000 as *u8) = 65;               // a register
```

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<p align="center"><sub>← <a href="README.md">README</a> · <a href="LANGUAGE.md">Tutorial</a> · <a href="GRAMMAR.md">Grammar</a> · <a href="FUNCTION.md">Functions</a> · <a href="kcs.toml.md">kcs.toml</a> · <a href="RISCV.md">RISC-V</a></sub></p>
