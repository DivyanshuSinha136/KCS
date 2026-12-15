<p align="center">
  <img src="docs/assets/functions/hero.svg" alt="KingCobra built-in functions" width="900">
</p>

<p align="center">
  <a href="README.md">README</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="docs/REFERENCE.md">Reference</a> ·
  <a href="#output">Output</a> ·
  <a href="#conversion">Conversion</a> ·
  <a href="#math">Math</a> ·
  <a href="#memory">Memory</a> ·
  <a href="#strings">Strings</a> ·
  <a href="#arrays">Arrays</a> ·
  <a href="#constants">Constants</a>
</p>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

Every KingCobra program can call these functions without importing anything. They are written in KingCobra (`src/builtins.kc`) and compiled into `kcs`, so there is **no libc**
behind them: output goes through raw system calls on Linux and through `kernel32.dll`/`msvcrt.dll` on Windows. A program that calls none of them does not contain them, and a
program that calls three contains three.

<p align="center"><img src="docs/assets/functions/shake.svg" alt="Only the built-in functions a program calls are emitted" width="900"></p>

<p align="center"><img src="docs/assets/functions/overview.svg" alt="Twelve groups of built-in functions with counts" width="900"></p>

> **How to read the signatures.** `int`, `float`, `bool`, `*u8` (a NUL-terminated string) and `*void` are KingCobra types. `= x` marks a default argument. A few
> functions (`print`, `len`, `abs`, `qsort` …) are understood by the compiler itself, so they accept any suitable type; those are shown with `...` or a type in words.
> Every example on this page was compiled and run with `kcs` 2.6.0, and the output shown is what it printed; the section on newer functions was run with 2.10.2.

**Rules that apply to everything below**

* **Your function wins.** Define `fn abs(x: int) -> int` yourself and it replaces the built-in, even for the compiler-known names such as `print` and `len`.
* **`__bi_*` names are private** to the library.
* **Not a freestanding build?** `-ffreestanding`, `-nostdlib`, `-fno-builtin` and `--target=flat` never add the library. `import "builtins.kc";` adds it explicitly.
* **Methods do not exist.** KingCobra has fixed arrays and no objects, so `a.map(f)` and `s.pad_left(8)` are compile errors that say so. The interpreter-only functions
  `map filter zip sorted keys values items has push range` are likewise not provided.

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<a id="output"></a>
<h2><img src="docs/assets/functions/icon-output.svg" width="40" height="40" align="absmiddle" alt=""> Output and formatting</h2>

<p align="center"><img src="docs/assets/functions/formats.svg" alt="The static type of each print argument picks its format" width="900"></p>

| function | what it does |
|---|---|
| `print(a, b, ...)` · `println(a, b, ...)` | write the values separated by one space, then a newline, in a single `write` call. Both end with a newline, as in the interpreter. Struct and array arguments must be variables |
| `printf(fmt, ...)` | formatted output to standard output |
| `eprintf(fmt, ...)` | the same, to standard error |
| `sprintf(fmt, ...)` · `format(fmt, ...)` | the same, returned as a new heap string |
| `puts(s: *u8) -> int` | a string and a newline |
| `putchar(c: int) -> int` | one character; codes 128-255 are written raw, larger codes as UTF-8 |
| `printn(n: int, base: int = 10)` · `putnumb(n: int)` | a number in a base / in decimal, without a newline |
| `fflush() -> int` | does nothing and returns 0: output is never buffered, every call writes at once |
| `f"text {expr}"` | an f-string: any expression inside `{ }`, `{{` and `}}` for literal braces, nesting allowed. The result is a heap string |

`printf` speaks the full format language of the interpreter: `%d %i %u %x %X %o %b %B %c %s %f %F %e %E %g %G %a %A %p %%`, the flags `- + space # 0`, a width, `.precision`
and `*`. Floats are formatted from their exact binary value (round half to even), which matched C's `printf` on 1,700 test conversions. Giving too few arguments is a
runtime error with exit status 70.

```kingcobra
struct P { x: int, y: float }
fn main() -> int {
    let n = 42; let name = "kc";
    var p: P; p.x = 1; p.y = 2.5;
    var xs: int[3] = [1, 2, 3];
    println("hi", n, 2.5, true, null);
    println(p);
    println(xs, len(xs), typeof(p), typeof(xs));
    println(f"n = {n}, next = {n + 1}, {{braces}}");
    printf("%5d|%-5d|%05.1f|%x|%s\n", n, n, 3.14159, 255, name);
    return 0;
}
```

```console
hi 42 2.5 true null
P { x: 1, y: 2.5 }
[1, 2, 3] 3 P array
n = 42, next = 43, {braces}
   42|42   |003.1|ff|kc
```

<a id="conversion"></a>
<h2><img src="docs/assets/functions/icon-convert.svg" width="40" height="40" align="absmiddle" alt=""> Conversion and types</h2>

| function | what it does |
|---|---|
| `str(x)` | any printable value as a new string; a string stays itself |
| `int(x)` | from a number (truncating) or a string: `int(3.9)` is `3`, `int("42")` is `42` |
| `float(x)` | from a number or a string: `float("2.5")` is `2.5` |
| `len(x)` | the length of a fixed array (known at compile time) or of a string |
| `typeof(x)` | one of `int float bool string array pointer fn`, or the struct's name |

```kingcobra
println(str(7), int("42"), float("2.5"), int(3.9));      // 7 42 2.5 3
```

<a id="assert"></a>
<h2><img src="docs/assets/functions/icon-assert.svg" width="40" height="40" align="absmiddle" alt=""> Assertions and errors</h2>

| function | what it does |
|---|---|
| `assert(cond[, msg])` | on failure prints `file:line: assertion failed …` to standard error and exits with status **65** |
| `assert_eq(a, b[, msg])` | the same, and shows both sides |
| `error(msg: *u8) -> *u8` | makes an error value to throw: `throw error("boom")`, caught by `catch (e)` |

```console
e3.kc:3: assertion failed: one is not two (left = 1, right = 2)
```

<a id="math"></a>
<h2><img src="docs/assets/functions/icon-math.svg" width="40" height="40" align="absmiddle" alt=""> Numbers and rounding</h2>

| function | what it does |
|---|---|
| `abs(x)` · `min(a, b)` · `max(a, b)` · `clamp(x, lo, hi)` | generic over `int` and `float` |
| `idiv(a: int, b: int) -> int` | floor division: `idiv(-7, 2)` is `-4` |
| `sqrt(x: float) -> float` | square root |
| `floor` · `ceil` · `round` · `trunc` `(x: float) -> float` | exact; `round` sends halves away from zero |
| `fabs(x)` · `fmod(x: float, y: float) -> float` | absolute value and floating-point remainder |

```kingcobra
println(abs(-3), min(2, 5), max(2.5, 1.5), clamp(15, 0, 10), idiv(-7, 2), sqrt(2.0));  // 3 2 2.5 10 -4 1.41421
println(floor(-1.5), ceil(1.2), round(2.5), trunc(-1.9), fmod(7.5, 2.0));               // -2 2 3 -1 1.5
```

<a id="trig"></a>
<h2><img src="docs/assets/functions/icon-trig.svg" width="40" height="40" align="absmiddle" alt=""> Exponentials and trigonometry</h2>

`pow(x, y)` · `exp(x)` · `log(x)` · `log2(x)` · `log10(x)` · `cbrt(x)` · `hypot(x, y)` · `sin(x)` · `cos(x)` · `tan(x)` · `asin(x)` · `acos(x)` · `atan(x)` · `atan2(y, x)`
— every one takes and returns `float`.

They are **pure KingCobra, with no libm**. Results stay within 1 ulp of glibc on 51,000 random inputs; sines of arguments up to 1e300 use exact big-integer reduction by π/2;
`pow`, `log2`, `log10`, `cbrt` and `hypot` use double-double arithmetic internally.

```kingcobra
println(pow(2.0, 10.0), hypot(3.0, 4.0), cbrt(27.0), log2(8.0), atan2(1.0, 1.0) * 4.0);   // 1024 5 3 3 3.14159
```

<a id="memory"></a>
<h2><img src="docs/assets/functions/icon-memory.svg" width="40" height="40" align="absmiddle" alt=""> Memory</h2>

<p align="center"><img src="docs/assets/functions/memory.svg" alt="Blocks move from the free list to live memory and then into a quarantine" width="900"></p>

| function | what it does |
|---|---|
| `alloc(n: int) -> *void` | a size-class heap with a free list; the memory is **zeroed** |
| `free(p: *void)` | returns a block; a **double free is detected** (exit status 70) |
| `realloc(p: *void, n: int) -> *void` | grow or shrink a block |
| `memcpy` · `memmove(dst, src, n) -> *void` | copy; `memmove` handles overlap |
| `memset(dst: *void, v: int, n: int) -> *void` · `memcmp(a, b, n) -> int` | fill and compare bytes |
| `align_up(v, a)` · `align_down(v, a) -> int` · `is_aligned(v, a) -> bool` | alignment arithmetic |
| `is_freed(p) -> bool` | stays true for a freed block while it waits in the quarantine |
| `mem_stats() -> MemStats` | counters: `heap_allocs heap_frees heap_bytes_in_use heap_bytes_reserved regions_live region_bytes_live quarantined quarantine_bytes` |
| `mem_quarantine(count: int) -> int` | how many freed blocks are held back before reuse (0 turns it off); returns the previous setting |
| `mem_report()` | print the blocks that were never freed |
| `free_deep(p)` | the same as `free`: a raw block has nothing to follow |

Freed blocks wait in a **4,096-block quarantine** (64 on bare metal) before they can be reused, so a stale pointer reads the old data instead of someone else's.

```kingcobra
let p = alloc(64) as *u8; p[0] = 9;
println(p[0], is_aligned(16, 8), align_up(13, 8));      // 9 true 16
free(p); println(is_freed(p));                          // true
```

<a id="strings"></a>
<h2><img src="docs/assets/functions/icon-strings.svg" width="40" height="40" align="absmiddle" alt=""> Strings and parsing</h2>

Strings are NUL-terminated `*u8`; a `null` string reads as `""`. Functions that C would change in place (`strcat`, `strcpy`) **return a new string** instead, and "index" results are
`int`s where **-1 means not found**.

| function | what it does |
|---|---|
| `strlen(s) -> int` | length |
| `strcmp(a, b)` · `strncmp(a, b, n)` · `strcasecmp(a, b) -> int` | compare; results are -1, 0 or 1 |
| `strchr(s, c)` · `strrchr(s, c)` · `strstr(hay, needle) -> int` | **index** of the first / last character, or of the substring; `c` may be a character code or a one-character string |
| `strcat(a, b)` · `strdup(s) -> *u8` | new strings |
| `atoi(s)` · `atol(s) -> int` | parse an integer |
| `strtol(s, base: int = 10) -> int` | any base 0 or 2..36, with C's saturation |
| `atof(s)` · `strtod(s) -> float` | correctly rounded, with an exact big-integer fallback; `inf` and `nan` are accepted |
| `itoa(n: int, base: int = 10) -> *u8` | a number as a new string, in any base |

```kingcobra
println(strlen("hello"), strcmp("a", "b"), strstr("hello", "ll"), strchr("hello", 'o'), strcat("ab", "cd"));   // 5 -1 2 4 abcd
println(atoi("123"), strtol("ff", 16), atof("2.5"), itoa(255, 2));                                             // 123 255 2.5 11111111
```

<a id="characters"></a>
<h2><img src="docs/assets/functions/icon-ctype.svg" width="40" height="40" align="absmiddle" alt=""> Characters</h2>

`isalpha` · `isdigit` · `isalnum` · `isspace` · `isupper` · `islower` · `ispunct` · `isxdigit` · `iscntrl` · `isprint` · `isgraph` `(c) -> bool` and `toupper(c)` · `tolower(c)` are **ASCII**.
A one-character string is accepted wherever a code is expected, and `toupper("abc")` returns a string.

`ord(s: *u8) -> int` gives the code point of the first UTF-8 character; `chr(cp: int) -> *u8` builds a UTF-8 string from a code point.

```kingcobra
println(isalpha('a'), isspace(' '), isxdigit('g'), tolower('Q'), toupper("abc"), ord("A"), chr(955));   // true true false 113 ABC 65 λ
```

<a id="arrays"></a>
<h2><img src="docs/assets/functions/icon-arrays.svg" width="40" height="40" align="absmiddle" alt=""> Arrays</h2>

These work on **fixed arrays**, or on a pointer plus a count (`qsort(ptr, n, cmp)`). The callback is an ordinary function.

| function | what it does |
|---|---|
| `qsort(a, cmp)` | a **stable** merge sort; `cmp(a, b)` returns negative, zero or positive |
| `bsearch(a, key, cmp)` | the index of `key` in a sorted array, or -1; `cmp(key, element)` |
| `sum(a)` | the total |
| `any(a, f)` · `all(a, f)` | does `f` hold for some / every element |
| `find(a, f)` · `find_index(a, f)` | the first element for which `f` holds (zeroed when none) / its index or -1 |
| `each(a, f)` | call `f` on every element |
| `reduce(a, f[, init])` | fold with a two-argument function |

```kingcobra
fn lt(a: int, b: int) -> int { return a < b ? -1 : (a > b ? 1 : 0); }
fn big(x: int) -> bool { return x > 2; }
fn add(a: int, b: int) -> int { return a + b; }
fn main() -> int {
    var a: int[5] = [5, 2, 4, 1, 3];
    qsort(a, lt);
    println(a, bsearch(a, 4, lt), sum(a), any(a, big), all(a, big), find_index(a, big), reduce(a, add, 0));
    return 0;
}
```

```console
[1, 2, 3, 4, 5] 3 15 true false 2 15
```

<a id="process"></a>
<h2><img src="docs/assets/functions/icon-process.svg" width="40" height="40" align="absmiddle" alt=""> Input, time and process</h2>

| function | what it does |
|---|---|
| `input(prompt: *u8 = "") -> *u8` | print the prompt and read a line from standard input; `null` at end of input |
| `getchar() -> int` | one byte from standard input, or `EOF` |
| `clock() -> float` | seconds, as a float |
| `time() -> int` | seconds since the Unix epoch |
| `rand() -> int` · `srand(seed: int)` | xorshift64\*, the interpreter's generator: the same seed gives the same numbers |
| `exit(code: int)` | leave the program with a status |
| `abort()` | abort the program through the system |

```kingcobra
fn main() -> int {
    let name = input("name? ");
    if (name == null) { println("eof"); exit(EXIT_FAILURE); }
    println(f"hello {name}");
    exit(EXIT_SUCCESS);
}
```

```console
$ echo Ada | ./e6
name? hello Ada
```

<a id="b-language"></a>
<h2><img src="docs/assets/functions/icon-blang.svg" width="40" height="40" align="absmiddle" alt=""> B-language helpers</h2>

Small helpers in the spirit of the B language, where everything is a word.

| function | what it does |
|---|---|
| `char(s: *u8, i: int) -> int` · `lchar(s: *u8, i: int, c: int) -> int` | read / write the character at index `i` |
| `getvec(n: int) -> *int` · `rlsevec(v: *int)` | a vector of `n + 1` zeroed words / release it |
| `buffer(n: int) -> *u8` · `buffer_from(s: *u8) -> *u8` | a byte buffer / a copy of a string |

<a id="constants"></a>
<h2><img src="docs/assets/functions/icon-const.svg" width="40" height="40" align="absmiddle" alt=""> Constants</h2>

| constant | value |
|---|---|
| `EOF` | -1 |
| `EXIT_SUCCESS` · `EXIT_FAILURE` | 0 · 1 |
| `RAND_MAX` · `INT_MAX` | 2147483647 |
| `INT_MIN` | -2147483648 |
| `INT64_MAX` · `LLONG_MAX` | 9223372036854775807 |
| `INT64_MIN` · `LLONG_MIN` | -9223372036854775808 |
| `UINT32_MAX` | 4294967295 |
| `CHAR_BIT` | 8 |
| `NULL` | the null pointer (prints as `null`) |
| `M_PI` · `M_E` | 3.14159… · 2.71828… |

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

## <a id="newer"></a>`const fn`, `async fn`, `checked_*` (kcs 2.10)

| Function | Meaning |
|---|---|
| `const fn f(n: int) -> int { ... }` | an ordinary function the compiler can **also run while compiling**, for constants, array sizes and `static_assert`. Integers only; defined before first use; depth 200, 20 M steps. See [PATTERNS.md](PATTERNS.md#const) |
| `async fn f(...)` | calling it starts a **task**; `await f(x)` waits for the result. Up to 6 integer/pointer parameters. See [ASYNC.md](ASYNC.md) |
| `checked_add(a, b, &out)` · `checked_sub` · `checked_mul` | `true` and `*out = result`, or `false` if the result overflowed |
| `wrapping_add(a, b)` · `wrapping_sub` · `wrapping_mul` | explicit wrap-around arithmetic |
| `fn f<T: Iface>(x: *T)` | a generic bounded by an interface ([STRUCT.md](STRUCT.md#interfaces)) |

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

## Exit statuses

| status | meaning |
|---:|---|
| 0 | normal exit (`EXIT_SUCCESS`) |
| 65 | `assert` or `assert_eq` failed |
| 70 | a double free, or `printf` was given too few arguments |
| 101 | a trap in a program built with `--check` (overflow, index out of range, division by zero) |

## Changing the library

The sources are `src/builtins.kc`. After editing it, run `sh contrib/embed-builtins.sh` (it regenerates `src/builtins_src.kc`) and then `sh bootstrap.sh`. The test programs
`tests/bi_*.kc` cover every group above. The pictures on this page are drawn by `python3 docs/assets/generate_functions.py`.
