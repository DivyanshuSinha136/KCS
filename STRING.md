<p align="center">
  <img src="docs/assets/string/hero.svg" alt="KingCobra strings" width="900">
</p>

<p align="center">
  <a href="README.md">README</a> ·
  <a href="ARRAY.md">Arrays</a> ·
  <a href="POINTER.md">Pointers</a> ·
  <a href="#what">What it is</a> ·
  <a href="#literals">Literals</a> ·
  <a href="#places">Where text lives</a> ·
  <a href="#index">Index &amp; slice</a> ·
  <a href="#compare">Compare</a> ·
  <a href="#build">Build</a> ·
  <a href="#parse">Parse</a> ·
  <a href="#utf8">UTF-8</a> ·
  <a href="#toolkit">Toolkit</a> ·
  <a href="#ownership">Ownership</a> ·
  <a href="#cheat-sheet">Cheat sheet</a>
</p>

<p align="center">
  <img src="docs/assets/string/icon-text.svg" width="64" alt=""> <img src="docs/assets/string/icon-quote.svg" width="64" alt=""> <img src="docs/assets/string/icon-scissors.svg" width="64" alt=""> <img src="docs/assets/string/icon-magnify.svg" width="64" alt=""> <img src="docs/assets/string/icon-globe.svg" width="64" alt=""> <img src="docs/assets/string/icon-lock.svg" width="64" alt="">
</p>

# Strings in KingCobra

A **string** is a run of bytes ending in a zero byte. The type `string` and the type `*u8` are the same thing: a pointer to the first byte. There is no hidden length, no object and no garbage collector — which makes strings tiny and fast, and gives them a few rules worth knowing by heart.

```kc
fn main() -> int {
    var name = "Ada";
    var msg = f"hello, {name}! ({len(name)} letters)";
    println(msg);                      // hello, Ada! (3 letters)
    free(msg);
    return 0;
}
```

Everything on this page was compiled and run with `kcs` 2.6.0 on Linux. The runnable programs are in [`examples/strings/`](examples/strings/) and print the same with `-O0` and `-O1`.

| Rule | In one line |
|------|-------------|
| **Bytes + NUL** | `"hi"` is the bytes `104 105 0` |
| **`string` = `*u8`** | a string variable holds an address |
| **Literals are read-only** | writing to one crashes; copy it first |
| **`==` compares addresses** | use `strcmp` for text |
| **No `+`** | join with an f-string or `strcat` |
| **Bytes, not characters** | `len` counts bytes; UTF-8 text is fine but multi-byte |
| **You free what is returned** | f-strings, `strcat`, `strdup`, slices … live on the heap |

---

## <a id="what"></a>1. What a string is

<p align="center"><img src="docs/assets/string/layout.svg" alt="hello as five bytes and a zero" width="900"></p>

```kc
var s = "hello";
println(s, len(s), strlen(s), typeof(s));    // hello 5 5 string
println(s[0], s[1], s[5]);                   // 104 101 0    ← the NUL
```

* The variable `s` is an **address**; the five letters and the terminating `0` sit in memory after it.
* `len(s)` and `strlen(s)` walk the bytes up to (not counting) the zero. Both are *O(n)* — store the length if you use it in a loop.
* An element `s[i]` is a **byte** (an integer): `s[0]` is `104`, not `'h'` as a text value. Compare it with a character literal, `s[0] == 'h'`.
* A `null` string is allowed: it prints as `null`, `len` and `strlen` give `0`, `strcmp(null, "a")` is `-1`, and `strcat(null, "a")` is `"a"` — so a missing string rarely crashes. Provide a default with `??`: `var d = n ?? "default";`.

---

## <a id="literals"></a>2. Literals and escapes

```kc
println("tab\there \"quoted\" back\\slash \x41\x42");     // tab	here "quoted" back\slash AB
println("a" "b" "c");                                      // abc   — adjacent literals are joined
println('A', '\n', '\0', 'A' + 1);                         // 65 10 0 66   — a char literal is an integer
```

| Escape | Meaning | Escape | Meaning |
|--------|---------|--------|---------|
| `\n` | newline | `\\` | backslash |
| `\t` | tab | `\"` | double quote |
| `\r` | carriage return | `\'` | single quote |
| `\0` | NUL (end of string) | `\xHH` | the byte with hex value `HH` |
| `\a \b \f \v \e` | bell, backspace, form feed, vertical tab, escape | | |

Things that are **not** accepted:

| You wrote | Result |
|-----------|--------|
| `"café"` | `error: unknown escape sequence [KC0108]` — write the character itself (`"café"`) or its bytes (`"caf\xC3\xA9"`) |
| `"\101"` (octal) | `error: unknown escape sequence [KC0108]` — use `\x41` |
| a literal split over two lines | `error: unterminated string literal [KC0107]` — use `\n` and adjacent literals: `"line one\n" "line two"` |
| `const MSG = "text";` | `error: const initializer must be a constant expression [KC0901]` — `const` takes **integers**; use a global: `var MSG: string = "text";` |

A literal that contains `\0` ends there as far as every string function is concerned: `len("a\0b")` is `1`.

A character literal is an `int`, so `ch == 'o'`, `ch - '0'` and `'a' + 1` are ordinary arithmetic; `chr(65)` makes the *string* `"A"`.

---

## <a id="places"></a>3. Where text lives

<p align="center"><img src="docs/assets/string/places.svg" alt="Literal, byte array and heap" width="900"></p>

<img src="docs/assets/string/icon-lock.svg" width="48" align="left" alt="">

**A literal is read-only.** Writing into one crashes:

```kc
var s = "hello";
s[0] = 'J';             // Segmentation fault, exit 139
```

To change text, start from a **copy** you own:

```kc
var buf: u8[16] = "hello";        // a byte array on the stack, filled with the text
buf[0] = 'J';
println(buf, strlen(buf), len(buf));    // Jello 5 16

var d = strdup("hello");          // a heap copy
d[0] = 'J';
println(d);                       // Jello
free(d);
```

A `u8[N]` array **prints as text** and converts to `*u8` whenever a function wants a string, but note that `len(buf)` is the array's size (`16`), not the text length — use `strlen(buf)` for that. See [ARRAY.md](ARRAY.md).

---

## <a id="index"></a>4. Length, indexing, looping, slicing

```kc
for (ch in "abc") { println(ch); }          // 97 98 99     each byte
for (i, ch in "xyz") { println(i, ch); }    // 0 120  1 121  2 122
```

`ch` is a byte value; count or test it with a character literal:

```kc
var cnt = 0;
for (ch in "hello world") { if (ch == 'o') { cnt++; } }    // 2
```

A loop over a **pointer** is not allowed (`for (x in p)` needs an array or a string); use a range, `for (i in 0..n)`.

<p align="center"><img src="docs/assets/string/icon-scissors.svg" width="56" alt=""></p>

### Slices

`s[lo..hi]` (end excluded), `s[..hi]` and `s[lo..]` give a **new string** (a heap copy):

```kc
var t = "hello world";
println(t[0..5], t[6..], t[..5], t[3..8]);    // hello world hello lo wo
```

The slice is yours to `free`. Slices and indexes are in **bytes**, so cutting a UTF-8 character in half produces broken text ([UTF-8](#utf8)). There is no bounds check on `s[i]` — see [ARRAY.md](ARRAY.md#traps) for what out-of-range reads do.

---

## <a id="compare"></a>5. Comparing and searching

<p align="center"><img src="docs/assets/string/compare.svg" alt="== compares addresses, strcmp compares text" width="900"></p>

```kc
var a = "apple";
var b = strdup("apple");                 // same text, different address
println(a == b, strcmp(a, b) == 0);      // false true
println(strcmp("a", "b"), strcmp("b", "a"), strcmp("a", "a"));   // -1 1 0
```

`==`, `!=`, `<` and `>` on strings compare **addresses** — they compile without a warning and "work" only when both sides happen to be the same literal (`"b" < "a"` was `true` in the test). Always use:

| Function | Result |
|----------|--------|
| `strcmp(a, b)` | `-1`, `0` or `1` by byte order |
| `strncmp(a, b, n)` | only the first `n` bytes |
| `strcasecmp(a, b)` | ignoring ASCII case: `strcasecmp("HeLLo", "hello")` is `0` |

Searching returns an **index**, with `-1` meaning not found:

```kc
println(strchr("hello", 'l'), strrchr("hello", 'l'), strstr("hello", "ll"), strstr("hello", "z"));   // 2 3 2 -1
```

`strchr` / `strrchr` take a character code or a one-character string; `strstr` takes a substring. To test for a substring: `strstr(hay, needle) >= 0`.

`switch` and `match` do **not** work on strings (`switch needs an integer [KC0503]`, `match needs an integer, character or enum`); use an `if` chain with `strcmp`.

---

## <a id="build"></a>6. Building strings

<p align="center"><img src="docs/assets/string/fstring.svg" alt="f-string pieces" width="900"></p>

There is no `+` for strings (`"a" + "b"` is `invalid operands to a binary operator [KC0301]`). Use one of these. Every one **returns a new heap string**.

### f-strings

```kc
var n = 7; var name = "Ada"; var pi = 3.14159; var arr: int[3] = [1, 2, 3];
println(f"n = {n}, next = {n + 1}, sq = {sq(n)}");            // n = 7, next = 8, sq = 49
println(f"hello {name}! pi={pi} ok={true} arr={arr}");        // hello Ada! pi=3.14159 ok=true arr=[1, 2, 3]
println(f"braces {{literal}} {n}");                           // braces {literal} 7
println(f"cond: {n > 5 ? "big" : "small"}");                  // cond: big
```

Any expression may go inside `{ }` — arithmetic, calls, a ternary, even another f-string. Each value is printed according to its **static type**, exactly like `println` (integers, floats with `%g`, `true`/`false`, arrays as `[…]`, structs as `P { x: 1, y: 2.5 }`; a struct or array argument must be a variable). There is **no format-spec mini language**: `f"{n:5}"` is a syntax error. For widths and precision use `printf`.

### printf and friends

```kc
printf("%5d|%-5d|%05d|%s|%c|%.2f|%x\n", 42, 7, 9, "str", 'Z', 3.14159, 255);
//        42|7    |00009|str|Z|3.14|ff
var t = sprintf("%d-%s-%x", 42, "ab", 255);     // 42-ab-ff   (a new heap string)
free(t);
```

`printf`, `eprintf` (standard error), `sprintf` and `format` all use the C-style format language: `%d %i %u %x %X %o %b %c %s %f %e %g %p %%`, flags `- + space # 0`, a width, `.precision` and `*`. `format` is the same as `sprintf` — it does **not** use `{}` placeholders (`format("x={}", 1)` returns `x={}`). Too few arguments stop the program with exit 70. See [FUNCTION.md](FUNCTION.md).

### Joining and copying

```kc
println(strcat("ab", "cd"), strdup("copy"));         // abcd copy
```

`strcat(a, b)` does **not** modify `a`; it returns a new string. `strdup(s)` makes a writable copy. There is no `strcpy` or `strncpy` (`undefined function`): copy into a byte array with `memcpy(&dst[0], &src[0], strlen(src) + 1)` — the `+ 1` copies the terminating zero.

### Output

| Call | Writes |
|------|--------|
| `println(a, b, …)` | the values separated by spaces, then a newline |
| `print(a, b, …)` | the same — **it also ends the line** |
| `printf(fmt, …)` | exactly what the format says; no newline unless you write `\n` |
| `puts(s)` | the string and a newline |
| `putchar(c)` | one character: codes `< 256` as one byte, larger codes as UTF-8 (`putchar(19990)` writes 世) |
| `printn(n)` | an integer, with no newline |
| `eprintf(fmt, …)` | standard error |

### Numbers to text

```kc
println(str(7), str(2.5), str(true), itoa(255, 16), itoa(-42), itoa(255, 2));   // 7 2.5 true ff -42 11111111
```

`str(x)` turns any printable value into a string (a string stays itself); `itoa(n, base)` writes an integer in base 2–36.

---

## <a id="parse"></a>7. Text to numbers

```kc
println(atoi("123"), atoi("  -45x"), atoi("zz"), atol("9000000000"));    // 123 -45 0 9000000000
println(strtol("ff", 16), strtol("0x1f", 0), strtol("777", 8));          // 255 31 511
println(atof("2.5"), strtod("1e3"), int("42"), float("2.5"));            // 2.5 1000 42 2.5
```

`atoi`/`atol` skip leading spaces, read an optional sign and digits, and stop at the first bad character (`"zz"` is `0` — there is no error to check). `strtol(s, base)` accepts any base `2`–`36`, or `0` to follow a `0x`/`0` prefix. `atof` / `strtod` read floats, including `inf` and `nan`. `int(x)` and `float(x)` also accept strings.

A bad number is silently `0`, so check the text first if `0` is a legal value:

```kc
fn all_digits(s: string) -> bool {
    if (strlen(s) == 0) { return false; }
    for (ch in s) { if (!isdigit(ch)) { return false; } }
    return true;
}
```

### Characters

<p align="center"><img src="docs/assets/string/icon-braces.svg" width="56" alt=""></p>

`isalpha isdigit isalnum isspace isupper islower ispunct isxdigit iscntrl isprint isgraph` return `bool`; `toupper` and `tolower` convert. All are **ASCII**. A one-character string is accepted wherever a code is expected, and `toupper("abc")` returns a whole string:

```kc
println(toupper("abc"), tolower("ABC"), toupper('a'), isdigit('5'), isalpha("x"), isspace(' '));   // ABC abc 65 true true true
```

`ord(s)` gives the code point of the first UTF-8 character; `chr(cp)` builds a string from a code point.

---

## <a id="utf8"></a>8. UTF-8

<p align="center"><img src="docs/assets/string/utf8.svg" alt="héllo世 is 6 characters and 9 bytes" width="900"></p>

String literals are UTF-8 bytes, and printing works as you expect. The functions count **bytes**:

```kc
var u = "héllo, 世界";
println(u, len(u), strlen(u));                 // héllo, 世界 14 14
println(ord("é"), ord("世"), chr(233), chr(19990), chr(65));   // 233 19990 é 世 A
println(u[1], u[2]);                           // 195 169    the two bytes of é
```

To count or walk **characters**, read the lead byte: below `0x80` the character is 1 byte, below `0xE0` 2, below `0xF0` 3, otherwise 4:

```kc
fn char_bytes(lead: int) -> int {
    if (lead < 0x80) { return 1; }
    if (lead < 0xE0) { return 2; }
    if (lead < 0xF0) { return 3; }
    return 4;
}
// héllo, 世界  →  14 bytes, 9 characters
```

[`examples/strings/utf8.kc`](examples/strings/utf8.kc) walks a string one character at a time and prints each code point. ASCII-only functions (`toupper`, `isalpha`) leave non-ASCII bytes alone.

---

## 9. Strings in arrays, structs and globals

`string[N]` is a real **array of strings**:

```kc
var names: string[4] = ["pear", "apple", "fig", "banana"];
println(len(names), sizeof(string[4]));       // 4 32     (each cell is an 8-byte pointer)
qsort(names, cmp);                            // with  fn cmp(a: string, b: string) -> int { return strcmp(a, b); }
println(names);                               // [apple, banana, fig, pear]
println(bsearch(names, "fig", cmp), bsearch(names, "kiwi", cmp));    // 2 -1
for (n in names) { println(n); }
```

Pass it to a function as `*string` with the count: `fn show(p: *string, n: int)`. A global table works with constant initializers:

```kc
var days: string[3] = ["mon", "tue", "wed"];
```

(`*u8[3]` is *not* an array of strings — it is a pointer to an array of three bytes. Write `string[3]`.)

A struct field can be a `string`; it is an address, so copying the struct shares the text:

```kc
struct User { name: string, age: int }
var u = User { name: "Ada", age: 36 };
println(u);                          // User { name: Ada, age: 36 }
```

---

## <a id="toolkit"></a>10. The toolkit

<p align="center"><img src="docs/assets/string/toolkit.svg" alt="Built-in string functions by group" width="900"></p>

Everything above is built in. Other languages have `starts_with`, `trim`, `split`, `join`, `replace`, `upper`, `reverse` — **KingCobra has none of those**, and calling one is `undefined function [KC0202]`. They are a few lines each; [`examples/strings/strutil.kc`](examples/strings/strutil.kc) is a ready toolkit, tested:

```kc
println(starts_with("kingcobra", "king"), ends_with("kingcobra", "cobra"), contains("kingcobra", "gco"));   // true true true
println(count_char("banana", 'a'), upper("kingcobra"), reverse("kcs"), is_palindrome("level"));            // 3 KINGCOBRA sck true
var t = trim("   padded text \n");                 // [padded text]
var parts: string[8];
var n = split("one,two,,four", ',', parts, 8);     // 4 parts: one, two, (empty), four
var j = join(parts, n, "-");                       // one-two--four
```

For example:

```kc
fn starts_with(s: string, prefix: string) -> bool { return strncmp(s, prefix, strlen(prefix)) == 0; }

fn ends_with(s: string, suffix: string) -> bool {
    var a = strlen(s); var b = strlen(suffix);
    if (b > a) { return false; }
    return strcmp(&s[a - b], suffix) == 0;          // &s[i] is the string starting at byte i
}

fn upper(s: string) -> string {
    var n = strlen(s);
    var out = alloc(n + 1) as *u8;                   // alloc is zeroed, so out[n] is already 0
    for (i in 0..n) { out[i] = toupper(s[i]) as u8; }
    return out;
}
```

`&s[i]` — the address of byte `i` — is a string that starts there, which is how `ends_with` compares a tail without copying.

### Building text by hand

When you need to assemble text yourself, use a byte buffer and keep it NUL-terminated:

```kc
fn append(buf: *u8, cap: int, s: string) {
    var n = strlen(buf);
    var i = 0;
    while (s[i] != 0 && n + i < cap - 1) { buf[n + i] = s[i]; i++; }
    buf[n + i] = 0;
}

var buf: u8[32] = "hello";
append(buf, len(buf), ", world");                    // Jello, world
append(buf, len(buf), " -- and a very long tail");   // cut off at 31 characters, never overflows
```

### Reading input

```kc
var line = input("name? ");        // prints the prompt, reads a line; null at end of input
println(f"hi {line}");             // a missing line prints as "hi null"
var c = getchar();                 // one byte, or -1 at end of input
```

`input` returns a new heap string without the newline; `free` it.

---

## <a id="ownership"></a>11. Who frees what

<p align="center"><img src="docs/assets/string/ownership.svg" alt="Which strings you must free" width="900"></p>

There is no garbage collector. Any function that **returns a new string** allocates it, and you free it with `free(s)` when you are done: `f"…"`, `strcat`, `strdup`, `sprintf`, `format`, `itoa`, `str` (of a number), `chr`, `toupper`/`tolower` on a string, `input`, and every slice `s[a..b]`. Each one was measured: 1,000 calls without `free` kept 16,000 bytes (short strings from `strcat`, `strdup`, `chr`, slices) or 64,000 bytes (`f"…"`, `sprintf`, `itoa`, `str`) in use, and freeing each result brought it back to `0`. `str(s)` on a string returns **the same string** — do not free that twice. Literals and `u8[N]` arrays need no `free`.

```kc
var s = f"item {i}";
use(s);
free(s);                // once; freeing twice stops the program (double free, exit 70)
```

In a loop this matters. In the test, 1,000 f-strings that were never freed kept **64,000 bytes** in use; freeing each one brought it back to `0`. For short programs it does not matter — the process frees everything when it exits — but long-running programs and loops should free. `mem_stats()` shows the counters (`heap_bytes_in_use` …), see [FUNCTION.md](FUNCTION.md).

A string that you only **pass along** (a parameter, a struct field) is *borrowed*: do not free it unless you own it, and do not free the same string twice.

---

## 12. Bare metal

On `--target=flat` there is no runtime, so `strlen`, `strcmp` and the rest are **undefined** (`undefined function 'strlen' [KC0202]`), and `len` is refused. Write the loop yourself, which is two lines:

```kc
fn kmain() -> int {
    var s: *u8 = "hello";
    var n = 0;
    while (s[n] != 0) { n++; }
    return n;
}
```

For RISC-V, `lib/mcu.kc` provides plain-memory helpers: `str_len`, `str_cmp`, `str_copy`, `str_eq`, `str_to_int`, `mem_copy`, `mem_move`, `mem_set` and `mem_cmp`:

```text
kcs --target=riscv64-elf -I lib prog.kc     with   import "mcu.kc";
```

Literals still work: they live in the program image. See [RISCV.md](RISCV.md).

---

## 13. Traps and errors

<img src="docs/assets/string/icon-warn.svg" width="48" align="left" alt="">

| Mistake | What you get |
|---------|--------------|
| `s[0] = 'J'` on a literal | **Segmentation fault** (exit 139) |
| `a == b` / `a < b` on strings | compiles; compares addresses; use `strcmp` |
| `"a" + "b"`, `s * 2` | `invalid operands to a binary operator [KC0301]` |
| `switch (s)` / `match (s)` | `switch needs an integer [KC0503]` / `match needs an integer, character or enum [KC0503]` |
| `"café"`, `"\101"` | `unknown escape sequence [KC0108]` |
| a string over two lines | `unterminated string literal [KC0107]` |
| `const MSG = "x";` | `const initializer must be a constant expression [KC0901]` |
| `strcpy`, `trim`, `split`, `starts_with` … | `undefined function [KC0202]` — write them ([toolkit](#toolkit)) |
| `f"{n:5}"` | `expected ')' [KC0105]` — no format specs; use `printf` |
| `var a: u8[3] = "hello";` | `string literal does not fit the array` |
| `len(buf)` on a `u8[N]` | the array size, not the text length: use `strlen` |
| a `u8[N]` text with no zero | `strlen` runs on past the end; always leave room for the NUL |
| slicing UTF-8 at a byte | broken character; cut at character boundaries |
| an unfreed f-string in a loop | memory grows 64 bytes per string |
| `free` on a literal or an array | undefined; free only what a function returned |

More in [ERROR.md](ERROR.md).

---

## <a id="cheat-sheet"></a>Cheat sheet

<p align="center"><img src="docs/assets/string/icon-toolbox.svg" width="56" alt=""></p>

```kc
var s = "text";                  // *u8, read-only, NUL-terminated
var b: u8[16] = "text";          // writable copy on the stack
var d = strdup("text");          // writable copy on the heap — free(d)

len(s)  strlen(s)  s[i]  &s[i]   // bytes; &s[i] = string from byte i
s[lo..hi]  s[..hi]  s[lo..]      // new heap string
for (ch in s)  for (i, ch in s)  // bytes

strcmp(a, b) == 0                // equal?   (== compares addresses)
strncmp  strcasecmp
strchr  strrchr  strstr          // index or -1

f"x = {x}, {a + 1}"              // new string
sprintf("%d", n)  strcat(a, b)  strdup(s)  itoa(n, base)  str(x)
atoi  atol  strtol(s, base)  atof  strtod  int("42")  float("2.5")
isalpha isdigit isspace  toupper tolower  ord("é")  chr(233)

println(...)  printf(fmt, ...)  puts(s)  putchar(c)  input("prompt? ")
free(s)                          // for every string a function returned
```

See also: **[ARRAY.md](ARRAY.md)** · **[POINTER.md](POINTER.md)** · **[FUNCTION.md](FUNCTION.md)** · **[ERROR.md](ERROR.md)** · **[GRAMMAR.md](GRAMMAR.md)**
