<p align="center">
  <img src="docs/assets/grammar/hero.svg" alt="The KingCobra grammar" width="900">
</p>

<p align="center">
  <a href="README.md">README</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="FUNCTION.md">Functions</a> ·
  <a href="docs/REFERENCE.md">Reference</a> ·
  <a href="#lexical">Lexical</a> ·
  <a href="#types">Types</a> ·
  <a href="#declarations">Declarations</a> ·
  <a href="#statements">Statements</a> ·
  <a href="#expressions">Expressions</a> ·
  <a href="#preprocessor">Preprocessor</a> ·
  <a href="PATTERNS.md">Patterns</a> ·
  <a href="ASYNC.md">Async</a> ·
  <a href="#packages">Packages</a> ·
  <a href="#full-grammar">Full grammar</a>
</p>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

This page describes **what a KingCobra source file may contain**, exactly as the compiler (`src/lex.kc` and `src/parse.kc`, `kcs` 2.6.0) accepts it; the section "Newer syntax" covers 2.8 – 2.10.2. It is written for two readers:
people who want to **learn to read and write KingCobra**, and people who want to write **libraries and packages** that others can import.
Every code block with a console output was compiled and run with `kcs`; the diagrams are drawn from the same rules the parser follows.

<p align="center"><img src="docs/assets/grammar/pipeline.svg" alt="Source goes through the lexer, the parser, the checker and the code generator" width="900"></p>

> **How to read the notation.** Rules are written in a small EBNF. `name ::= …` defines a rule; `'text'` is literal text; `a | b` is a choice; `[ a ]` is optional; `{ a }` is zero or more;
> `( a b )` groups; `/* … */` is a comment. Next to each rule there is a **railroad diagram**: follow the line from the green dot to the purple dot — round pills are literal text, boxes are other rules.

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<a id="tour"></a>
<h2><img src="docs/assets/grammar/icon-book.svg" width="40" height="40" align="absmiddle" alt=""> Quick tour in one screen</h2>

```kingcobra
import "mathx.kc";                                   // a declaration: import a file or an installed package

const LIMIT = 1 << 4;                                // integer constant expression
struct Point { x: int, y: float }                    // a type
enum Color { Red, Green = 5, Blue }

impl Point {                                         // methods; self is a pointer
    fn norm(self) -> float { return self.x * 2.0 + self.y; }
}

fn clamp2<T>(a: T, lo: T, hi: T) -> T {              // generic function
    return a < lo ? lo : (a > hi ? hi : a);
}

fn main() -> int {                                   // the entry point
    var p = Point { x: 3, y: 0.5 };
    for (i in 0..LIMIT) { p.x += i; }
    let label = match (p.x) { 123 => "big", _ => "small" };
    println(label, p.norm(), f"p.x = {p.x}", clamp2(7, 0, 5));
    return 0;                                         // exit status
}
```

Three rules explain most of the language: **declarations only at file level** (no statements outside a function), **`if`/`while`/`for`/`switch` always put the condition in parentheses**, and
**every statement ends in `;` or is a block**.

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<a id="lexical"></a>
<h2><img src="docs/assets/grammar/icon-lex.svg" width="40" height="40" align="absmiddle" alt=""> Lexical grammar</h2>

<p align="center"><img src="docs/assets/grammar/tokens.svg" alt="A line of code split into tokens" width="900"></p>

A file is UTF-8 text. The lexer turns it into tokens and **expands the preprocessor on the way** (see [Preprocessor](#preprocessor)), so the parser never sees a macro.

### Whitespace and comments

```ebnf
whitespace ::= ' ' | tab | newline | carriage-return          /* separates tokens, otherwise ignored */
comment    ::= '//' { any-but-newline }  |  '/*' { any } '*/'
```

Block comments **do not nest**: the first `*/` ends them. `///` is an ordinary comment (tools may treat it as documentation).

### Identifiers and keywords

```ebnf
identifier ::= ( letter | '_' ) { letter | digit | '_' }          /* letter = a-z or A-Z; ASCII only */
```

| kind | words |
|---|---|
| **reserved keywords (30)** | `fn let var const struct enum if else while do for in return break continue switch case default as sizeof extern static import true false null NULL offsetof alignof goto` |
| **contextual words** | `union packed impl typedef type from match defer unsafe try catch throw self _` — special only where the grammar expects them, so `match` or `type` can still be a variable name elsewhere |
| **built-in type names** | `int i8 i16 i32 u8 u16 u32 u64 usize bool float f64 double f32 string void` — ordinary identifiers that the type checker knows |

`NULL` and `null` are the same token. Names starting with `__` belong to the compiler and its library.

### Literals

```ebnf
integer ::= digit { digit | '_' }  |  '0x' hexdigit { hexdigit | '_' }  |  '0b' ( '0' | '1' ) { '0' | '1' | '_' }
float   ::= digits '.' digits [ exponent ]  |  digits exponent                 /* 2.5   1e3   2.5e-1 */
exponent ::= ( 'e' | 'E' ) [ '+' | '-' ] digits
char    ::= "'" ( any-but-backslash | escape ) "'"                          /* an integer: 'A' is 65 */
string  ::= '"' { any-but-quote-newline | escape } '"'                      /* adjacent literals are joined */
fstring ::= 'f"' { text | '{{' | '}}' | '{' expression '}' } '"'
escape  ::= '\\' ( 'n' | 't' | 'r' | '0' | 'a' | 'b' | 'f' | 'v' | 'e' | '\\' | '"' | "'" | 'x' hexdigit hexdigit )
```

| you write | you get |
|---|---|
| `42`  `1_000_000`  `0xFF`  `0b1010` | integers; underscores are ignored. There are **no octal literals and no suffixes**: `017` is 17 |
| `2.5`  `1e3`  `2.5e-1` | floats, converted exactly (round to nearest even). `.5` and `5.` are not floats |
| `'x'`  `'\n'` | a character is just an `int` (its code), not a separate type |
| `"tab\there"` | a string, NUL-terminated; it **cannot span lines**. `"ab" "cd"` is `"abcd"` |
| `f"n = {n}, {n + 1}"` | an f-string: any expression in `{ }`, `{{` and `}}` for literal braces; the result is a heap string |

### Operators and punctuation

| group | tokens |
|---|---|
| arithmetic | `+ - * / %` |
| bitwise and shifts | `& \| ^ ~ << >> >>>` (`>>>` shifts in zeros) |
| comparison and logic | `== != < > <= >= && \|\| !` |
| assignment | `= += -= *= /= %= &= \|= ^= <<= >>= >>>=` |
| increment | `++ --` (prefix and postfix) |
| other | `?: ?? -> . .. ... as` and the brackets `( ) [ ] { }` with `, ; :` |

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<a id="types"></a>
<h2><img src="docs/assets/grammar/icon-types.svg" width="40" height="40" align="absmiddle" alt=""> Types</h2>

<p align="center"><img src="docs/assets/grammar/rail-types.svg" alt="Railroad diagram of type expressions" width="900"></p>

```ebnf
type ::= { '*' } base { '[' constant ']' }
base ::= name                                         /* int, u8, Point, ns.Point, a type alias … */
       | name '<' type { ',' type } '>'                /* a generic struct: Pair<int> */
       | 'fn' '(' [ type { ',' type } ] ')' [ '->' type ]   /* a function pointer */
```

**Stars come first and array sizes last**, so `*int` is a pointer to `int`, `int[4]` is an array of four, and `*u8[4]` is a *pointer to* an array of four (use `int[4]` plus casts for a table of addresses).
Array sizes must be constant expressions; up to eight dimensions are allowed.

| type | meaning |
|---|---|
| `int` | 64-bit signed integer. `i8 i16 i32` are narrower signed, `u8 u16 u32 u64 usize` unsigned |
| `bool` | `true` / `false` |
| `float`, `f64`, `double` | IEEE double; `f32` is a storage and ABI type |
| `string` or `*u8` | a NUL-terminated string; a `null` string reads as `""` |
| `*T` | pointer to `T` (`&x` takes an address, `*p` dereferences, `p->field` and `p[i]` work) |
| `T[N]` | a fixed array; `len(a)` is `N` |
| `fn(A, B) -> R` | a function pointer; lambdas and named functions both fit |
| `struct`, `packed struct`, `union`, `enum` | see [Declarations](#declarations) |

Aliases: `type Name = T;` or `typedef T Name;`. An enum is an `int`.

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<a id="declarations"></a>
<h2><img src="docs/assets/grammar/icon-decl.svg" width="40" height="40" align="absmiddle" alt=""> Declarations</h2>

A file is a sequence of declarations in any order. Nothing else may appear at file level — no loose statements, no expression statements.

```ebnf
program     ::= { declaration }
declaration ::= [ 'static' ] function
              | 'extern' 'fn' signature [ 'from' string ] ';'
              | struct | enum | constant | global | alias | impl | import
```

<p align="center"><img src="docs/assets/grammar/rail-program.svg" alt="Railroad diagram of a program" width="900"></p>

### Functions

<p align="center"><img src="docs/assets/grammar/rail-function.svg" alt="Railroad diagram of functions, parameters and lambdas" width="900"></p>

```ebnf
function  ::= 'fn' name [ '<' name { ',' name } '>' ] '(' [ parameter { ',' parameter } ] ')' [ '->' type ] block
parameter ::= name ':' type [ '=' expression ]            /* default argument */
            | '...' name ':' type                         /* ...rest: the last parameter, becomes *T with a length */
            | 'self'                                      /* inside impl: a pointer to the struct */
lambda    ::= 'fn' '(' [ parameter { ',' parameter } ] ')' [ '->' type ] block
```

* No `-> type` means the function returns nothing. `main` is the entry point and may return `int` (the exit status).
* A parameter **without** a default cannot follow one **with** a default (`KC0404`). The caller supplies the default, so it may be any expression.
* `fn name<T, U>(…)` is a **generic**: type arguments are inferred at the call and each instance is compiled separately.
* `static fn` becomes a local symbol in object files and shared libraries; it is still reachable through `import`.
* `extern fn name(…) -> T from "lib.dll";` declares a function from another object, `.so` or Windows DLL.
* A lambda that mentions variables of the enclosing function **captures them by value**; one that captures nothing is a plain function pointer.

### Structs, unions, enums, impl

<p align="center"><img src="docs/assets/grammar/rail-struct.svg" alt="Railroad diagram of struct, enum and impl" width="900"></p>

```ebnf
struct   ::= [ 'packed' ] ( 'struct' | 'union' ) name [ '<' name { ',' name } '>' ] '{' { field ( ',' | ';' ) } '}'
field    ::= name ':' type
enum     ::= 'enum' name '{' [ member { ',' member } [ ',' ] ] '}'          member ::= name [ '=' constant ]
impl     ::= 'impl' type '{' { function } '}'
```

```kingcobra
struct P { x: int, y: float }
packed struct H { a: u8, b: u32 }                 // no padding: sizeof(H) is 5
union U { i: int, f: float }                      // fields share storage
struct Pair<T> { a: T, b: T }                     // generic struct
impl Pair<T> { fn sum(self) -> T { return self.a + self.b; } }
impl P {
    fn norm(self) -> float { return self.x * 2.0 + self.y; }      // p.norm()
    fn make(x: int) -> P { return P { x: x, y: 0.5 }; }            // P.make(3): no self
}
```

A struct is complete before you can contain it by value; use a pointer for recursive types. Structs are passed and returned by value. Enum members are reached as `Color.Red`.

### Constants, globals, aliases, imports

<p align="center"><img src="docs/assets/grammar/rail-import.svg" alt="Railroad diagram of import, const and global declarations" width="900"></p>

```ebnf
constant ::= 'const' name [ ':' type ] '=' constant-expression ';'          /* integers only */
global   ::= [ 'static' ] ( 'let' | 'var' ) declarator { ',' declarator } ';'
alias    ::= 'type' name '=' type ';'  |  'typedef' type name ';'
import   ::= 'import' string [ 'as' name ] ';'
```

`const` takes **integer** constant expressions (`1 << 4`, `3 * 4`, enum members, `sizeof`). Globals need constant initializers: numbers, strings, `&global`, array literals `[1, 2]`, `[0; 64]`.
`import "f.kc" as ns;` puts the file's names under `ns.` (`ns.fn()`, `ns.Type`, `ns.CONST`); a plain `import "f.kc";` merges them into yours. `#include "f.kc"` is the same as a plain import.

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<a id="statements"></a>
<h2><img src="docs/assets/grammar/icon-stmt.svg" width="40" height="40" align="absmiddle" alt=""> Statements</h2>

<p align="center"><img src="docs/assets/grammar/rail-statements.svg" alt="Railroad diagram of statements" width="900"></p>

```ebnf
block      ::= '{' { statement } '}'
statement  ::= block | declaration-stmt | if | while | do-while | for | switch | match
             | 'return' [ expression ] ';'  |  ( 'break' | 'continue' ) [ label ] ';'  |  'goto' label ';'
             | label ':' [ statement ]  |  'defer' statement  |  'try' block 'catch' [ '(' name ')' ] block
             | 'throw' expression ';'  |  'unsafe' block  |  'static' declarator { ',' declarator } ';'
             | destructuring  |  expression ';'  |  ';'
declaration-stmt ::= ( 'let' | 'var' ) declarator { ',' declarator } ';'
declarator ::= name [ ':' type ] [ '=' expression ]            /* needs a type or an initializer */
destructuring ::= ( 'let' | 'var' ) ( '[' name { ',' name } [ ',' '...' name ] ']' | '{' field-pattern { ',' field-pattern } '}' ) '=' expression ';'
```

* **`let` and `var` are the same to the compiler**; use `let` for values you do not change. Locals start zeroed. `static n = 0;` inside a function is one variable shared by all calls.
* A bare `{ … }` and `unsafe { … }` are both just blocks. `defer` runs when the enclosing block ends, last in first out; `try`/`catch` catches a `throw` of an `int` or pointer.
* `let [a, b, ...rest] = array_variable;` and `let {x, y: renamed} = struct_value;` destructure (the right side of an array pattern must be an array **variable**).

### Control flow

<p align="center"><img src="docs/assets/grammar/rail-control.svg" alt="Railroad diagram of if, while, do, for and switch" width="900"></p>

```ebnf
if       ::= 'if' '(' expression ')' body [ 'else' body ]          body ::= block | statement
while    ::= 'while' '(' expression ')' body
do-while ::= 'do' body 'while' '(' expression ')' [ ';' ]
for      ::= 'for' '(' ( name 'in' expression [ '..' expression ]          /* range, array, string, ...rest */
                       | name ',' name 'in' expression                      /* index and element */
                       | ( declaration | [ expression-list ] ';' ) [ expression ] ';' [ expression-list ] ) ')' body
switch   ::= 'switch' '(' expression ')' '{' { ( 'case' expression | 'default' ) ':' { statement } } '}'
match    ::= 'match' '(' expression ')' '{' { arm ( ',' | ';' ) } '}'
arm      ::= ( '_' | pattern { '|' pattern } ) '=>' ( block | expression )
```

* Parentheses around the condition are **required**; the body may be a single statement.
* Ranges are **exclusive** (`0..10` stops at 9). `for (ch in "text")` gives each byte as an `int`.
* `switch` cases **fall through** like C: end each one with `break`. `match` does not fall through and is also an expression; used as a value it must end with `_ =>`.
* Labels name loops: `outer: for (…) { … continue outer; }`. `goto` is function-wide.

```kingcobra
fn main() -> int {
    var s = 0;
    for (var i = 0, j = 9; i < j; i++, j--) s += j - i;                // two counters
    outer: for (a in 0..3) { for (b in 0..3) { if (b == 2) { continue outer; } if (a == 2) { break outer; } print(a * 10 + b); } }
    var n = 3;
    switch (n) { case 3: println("three"); case 4: println("fall"); break; default: println("d"); }
    let r = match (n) { 1 => "a", 2 | 3 => "b", _ => "c" };
    try { throw 42; } catch (e) { println("caught", e); }
    return 0;
}
```

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<a id="expressions"></a>
<h2><img src="docs/assets/grammar/icon-expr.svg" width="40" height="40" align="absmiddle" alt=""> Expressions</h2>

<p align="center"><img src="docs/assets/grammar/precedence.svg" alt="Operator precedence ladder" width="900"></p>

<p align="center"><img src="docs/assets/grammar/rail-expressions.svg" alt="Railroad diagram of expressions" width="900"></p>

```ebnf
expression ::= ternary [ assign-op expression ]                 /* right to left */
ternary    ::= coalesce [ '?' ternary ':' ternary ]
coalesce   ::= binary { '??' binary }                            /* b when a is null or zero */
binary     ::= cast { binary-op cast }                          /* levels 1..10 of the ladder */
cast       ::= unary { 'as' type }
unary      ::= ( '-' | '!' | '~' | '&' | '*' | '++' | '--' ) unary  |  postfix
postfix    ::= primary { '(' [ arguments ] ')' | '[' expression ']' | '[' [ expression ] '..' [ expression ] ']'
                       | ( '.' | '->' ) name | '++' | '--' }
```

Things worth remembering:

* **`& ^ |` bind tighter than comparisons** (unlike C), so `a & b == c` means `(a & b) == c`.
* `as` binds tighter than every binary operator but looser than unary: `-x as float` is `(-x) as float`, and `a + b as float` is `a + (b as float)`.
* `a ?? b` gives `b` when `a` is null or zero; both sides must have the same type, so `null ?? 7` is a type error.
* `s[lo..hi]`, `s[..hi]`, `s[lo..]` slice a string, array or pointer into a **heap copy**.
* `p->x` and `(*p).x` are the same; `x.method()` and `Type.func()` call impl functions.

### Primary expressions

<p align="center"><img src="docs/assets/grammar/rail-primary.svg" alt="Railroad diagram of primary expressions" width="900"></p>

```ebnf
primary ::= integer | float | string | fstring | 'true' | 'false' | 'null' | name
          | '(' expression ')'
          | '[' [ expression { ',' expression } ] ']'  |  '[' expression ';' constant ']'          /* [1, 2, 3]   [0; 64] */
          | type-name [ '<' type { ',' type } '>' ] '{' [ name ':' expression { ',' name ':' expression } ] '}'     /* struct literal */
          | ( 'sizeof' | 'alignof' ) '(' type ')'  |  'offsetof' '(' type ',' name ')'
          | lambda | match
```

`M_PI` and `M_E` are floating-point literals recognised by the parser, so they need no runtime. Arrays need a declared type (`var a: int[3] = [1, 2, 3];`); a bare `let a = [1, 2, 3];` is not enough.

### Newer syntax (kcs 2.8 – 2.10.2)

The rules above describe 2.6. These forms were added since; the complete current grammar of every rule is written out in the compiler's own `docs/GRAMMAR.md`. Programs for each form are in [LANGUAGE.md](LANGUAGE.md), [PATTERNS.md](PATTERNS.md) and [ASYNC.md](ASYNC.md).

```ebnf
import      ::= 'import' string [ 'as' name ] ';'
              | 'import' '{' import-name { ',' import-name } '}' 'from' string ';'
import-name ::= name [ 'as' name ]                       /* naming something the file does not declare is an error */

function    ::= { 'async' } [ 'static' | 'extern' ] 'fn' name [ '<' type-params '>' ] '(' [ params ] ')' [ '->' type ] ( block | ';' )
const-fn    ::= 'const' 'fn' name '(' [ params ] ')' [ '->' type ] block          /* also runs at compile time */
type-param  ::= name [ ':' name ]                                                  /* T: Interface */
attribute   ::= '@align' '(' const-expr ')' | '@packed' | '@used' | '@inline' | '@noinline' | '@cold' | '@hot'
interface   ::= 'interface' name '{' { 'fn' name '(' [ 'self' [ ',' params ] ] ')' [ '->' type ] ';' } '}'
impl-for    ::= 'impl' name 'for' name '{' { function } '}'
type        ::= ... | 'dyn' name | 'Result' '<' type ',' type '>' | 'Chan' '<' type '>'
static-assert ::= 'static_assert' '(' const-expr [ ',' string ] ')' ';'

match       ::= 'match' '(' expression ')' '{' arm { ',' arm } [ ',' ] '}'
arm         ::= pattern [ 'if' expression ] '=>' ( expression | block )
pattern     ::= '_' | constant | range | pattern '|' pattern | name
              | 'Ok' '(' pattern ')' | 'Err' '(' pattern ')' | name '{' field-pattern { ',' field-pattern } '}'
range       ::= [ constant ] ( '..' | '..=' ) [ constant ]

try-expr    ::= expression '?'                                   /* in a function returning Result */
async-stmt  ::= 'join' expression { ',' expression } ';' | 'spawn' call ';' | 'close' expression ';'
              | 'select' '{' { 'case' expression block } [ 'timeout' duration block ] '}'
await       ::= 'await' ( expression | call )
              | 'await' expression 'timeout' duration [ 'else' expression ]
              | 'await' ( 'sleep' duration | 'yield' | 'accept' expression )
              | 'await' 'connect' [ 'tls' ] expression ',' expression
              | 'await' ( 'recv' expression ',' expression ',' expression | 'send' expression ',' ( expression ',' expression | string ) )
listen      ::= 'listen' expression
```

Identifiers may be written in UTF-8 (Greek, Cyrillic, CJK, accented Latin and so on); keywords stay ASCII. `async`, `await`, `spawn`, `join`, `select`, `timeout`, `listen`, `accept`, `connect`, `send`, `recv`, `close`, `sleep` and `yield` are **contextual**: they keep their ordinary meaning as names. The x86-64 intrinsics ([HARDWARE.md](HARDWARE.md)) and `checked_*` / `wrapping_*` ([ERROR.md](ERROR.md#result)) are built-in functions, not syntax.

### Checked examples

```kingcobra
fn main() -> int {
    let a = 6; let b = 3;
    println(a & b == 2, 1 + 2 << 3, 1 << 2 + 1);          // true 24 8
    println(-8 >> 1, -8 >>> 60, 7 / 2, -7 % 3);          // -4 15 3 -1
    println(-3 as float, !0 as int, 3.9 as int);          // -3 1 3
    println(1_000_000, 0xFF, 0b1010, 1e3, 2.5e-1, 'x');   // 1000000 255 10 1000 0.25 120
    var x = 10; x += 5; x <<= 1; x -= 1; x |= 64;         // 93
    var i = 0; println(i++, ++i, i--, --i);               // 0 2 2 0
    return 0;
}
```

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<a id="preprocessor"></a>
<h2><img src="docs/assets/grammar/icon-macro.svg" width="40" height="40" align="absmiddle" alt=""> Preprocessor</h2>

The preprocessor is part of the lexer. A directive starts a line with `#` (spaces before it are fine).

```ebnf
directive ::= '#define' name text                                        /* object-like macro */
            | '#define' name '(' [ name { ',' name } [ ',' '...' ] ] ')' text   /* function-like; __VA_ARGS__ */
            | '#undef' name
            | ( '#ifdef' name | '#ifndef' name | '#if' pp-expression ) ... [ '#else' ... ] '#endif'
            | '#include' string                                        /* same as: import "file"; */
            | '#error' text
```

`#x` inside a function-like macro turns the argument into a string, `a ## b` pastes two tokens, `\` at the end of a line continues the definition, and `__LINE__` and `__FILE__` are predefined.
`#if` understands numbers, macro names, `defined(NAME)`, `!`, `&&` and `||`. There is **no `#elif`**: nest `#if` inside `#else`.

```kingcobra
#define SQ(x) ((x) * (x))
#define NAME "kc"
#define STR(x) #x
#define CAT(a, b) a ## b
#ifdef NAME
fn main() -> int { let CAT(my, x) = 3; println(SQ(4), NAME, STR(hello), myx, __LINE__, __FILE__); return 0; }
#else
#error no name
#endif
```

```console
16 kc hello 3 6 demo.kc
```

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<a id="packages"></a>
<h2><img src="docs/assets/grammar/icon-pkg.svg" width="40" height="40" align="absmiddle" alt=""> Writing libraries and packages</h2>

<p align="center"><img src="docs/assets/grammar/package-flow.svg" alt="From kcs new to import" width="900"></p>

A **library** is just a `.kc` file whose declarations other programs import. A **package** is a directory with a `kcs.toml` that `kcs install` can copy into a shared store.
Everything below was run with `kcs` 2.6.0.

### 1 · Lay it out

```text
mathx/
├── kcs.toml          name = "mathx", version = "0.1.0"
├── mathx.kc          the library: the file named like the package is what `import "mathx.kc"` finds
├── src/main.kc       optional demo program (kind = "exe")
└── tests/smoke.kc    every tests/*.kc with `fn main` is run by `kcs test`; it passes when main returns 0
```

`kcs new mathx` creates the skeleton (`kcs.toml`, `src/main.kc`, `tests/smoke.kc`, `.gitignore`). Put the importable code in `mathx.kc` next to `kcs.toml`.

### 2 · Write the library

```kingcobra
// mathx.kc — tiny integer helpers
const MATHX_VERSION = 1;

/// greatest common divisor
fn gcd(a: int, b: int) -> int {
    while (b != 0) { let t = a % b; a = b; b = t; }
    return a < 0 ? -a : a;
}

fn lcm(a: int, b: int) -> int { return a / gcd(a, b) * b; }

struct Frac { num: int, den: int }

impl Frac {
    fn make(n: int, d: int) -> Frac { let g = gcd(n, d); return Frac { num: n / g, den: d / g }; }
    fn add(self, o: Frac) -> Frac { return Frac.make(self.num * o.den + o.num * self.den, self.den * o.den); }
}
```

### 3 · Test it

```kingcobra
// tests/smoke.kc
import "../mathx.kc";
fn main() -> int {
    if (gcd(12, 18) != 6) { return 1; }
    if (lcm(4, 6) != 12) { return 2; }
    let s = Frac.make(1, 2).add(Frac.make(1, 3));
    if (s.num != 5 || s.den != 6) { return 3; }
    return 0;
}
```

```console
$ kcs test
running 1 test (debug profile)
test tests/smoke.kc ... ok (1.3 ms)

test result: ok. 1 passed; 0 failed
```

### 4 · Install and use it

```console
$ kcs install .
   Installed mathx v0.1.0 (4 files)
```

```kingcobra
// anywhere on the machine
import "mathx.kc";
fn main() -> int { println(gcd(100, 75), lcm(2, 3)); return 0; }      // 25 6
```

Imports are searched in this order: next to the importing file, `-I` directories and `[build] include`, `KCS_PATH`, **installed packages**, then the standard library. Use `import "mathx.kc" as m;` to keep names apart
(`m.gcd(…)`, `m.Frac`). To publish, put the package in a git repository, tag `v0.1.0`, and others install it with `kcs install https://github.com/you/mathx@0.1.0` or list it under `[dependencies]` in their `kcs.toml`.

### Rules for good libraries

| do | why |
|---|---|
| name the main file like the package and keep one purpose per package | `import "name.kc"` then works anywhere |
| mark helpers `static fn` | they become local symbols in object files and shared libraries |
| prefix constants and globals (`MATHX_VERSION`) | plain imports merge names into the importer's scope, so clashes are real |
| keep the API small and plain: functions, structs, enums, `impl` blocks | all of them are exported; a module's globals are shared state |
| accept pointers for structs you modify | `self` is a pointer; struct arguments are copied |
| write `tests/*.kc` with `main` returning 0 on success | `kcs test` and CI use them |
| check with `-Wall` (`kcs check`) | it warns about unused functions and variables |
| ship `kind = "shared"` or `"object"` in `kcs.toml` for a C-callable build | `kcs build` then writes a `.so`/`.dll` or `.o` |

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<a id="gotchas"></a>
<h2><img src="docs/assets/grammar/icon-warn.svg" width="40" height="40" align="absmiddle" alt=""> Gotchas and errors</h2>

Each of these was reproduced with `kcs` 2.6.0. Run `kcs explain KC0105` (any code) for a longer explanation.

| you write | what happens | fix |
|---|---|---|
| `if x > 0 { … }` | `expected '(' [KC0105]` | `if (x > 0) { … }` |
| `return 0` | `expected ';' [KC0105]` | end every statement with `;` |
| `let x;` | `a declaration needs a type or an initializer [KC0901]` | `let x: int;` or `let x = 0;` |
| `fn f(a: int = 1, b: int)` | `a parameter without a default cannot follow one with a default [KC0404]` | defaults go last |
| `0 ?? 5` is fine, `null ?? 7` | `cannot convert int to *void [KC0302]` | both sides must have one type |
| `let [a, ...r] = [1, 2, 3];` | `...rest needs an array variable on the right` | store the array in a variable first |
| `println(Color.Blue)` | `undefined name 'Color' [KC0201]` | `println(Color.Blue as int)` (or assign it to a variable first) |
| `m.Frac.make(1, 2)` with `import … as m` | `no such function or method [KC0204]` | use a plain `import`, or a free function `m.make_frac` |
| `let a = [1, 2, 3];` | arrays need a declared type | `var a: int[3] = [1, 2, 3];` |
| `"a" + "b"` | `KC0301` | `strcat(a, b)` or `f"{a}{b}"` |
| `0..=9` | syntax error | ranges are exclusive: `0..10` |
| `#elif` | `unknown preprocessor directive` | nest `#if` inside `#else` |
| a macro that expands to a keyword used as a name | `expected a name [KC0102]` | macros paste text; the result must still be a valid name |

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<a id="full-grammar"></a>
<h2><img src="docs/assets/grammar/icon-book.svg" width="40" height="40" align="absmiddle" alt=""> The whole grammar on one page</h2>

```ebnf
/* ---------- program ---------- */
program      ::= { declaration }
declaration  ::= [ 'static' ] function | 'extern' 'fn' signature [ 'from' string ] ';'
               | struct | enum | constant | global | alias | impl | import

function     ::= 'fn' name [ '<' name { ',' name } '>' ] '(' [ parameter { ',' parameter } ] ')' [ '->' type ] block
parameter    ::= name ':' type [ '=' expression ] | '...' name ':' type | 'self'
struct       ::= [ 'packed' ] ( 'struct' | 'union' ) name [ '<' name { ',' name } '>' ] '{' { name ':' type ( ',' | ';' ) } '}'
enum         ::= 'enum' name '{' [ name [ '=' constant ] { ',' name [ '=' constant ] } [ ',' ] ] '}'
impl         ::= 'impl' type '{' { function } '}'
constant     ::= 'const' name [ ':' type ] '=' constant-expression ';'
global       ::= [ 'static' ] ( 'let' | 'var' ) declarator { ',' declarator } ';'
alias        ::= 'type' name '=' type ';' | 'typedef' type name ';'
import       ::= 'import' string [ 'as' name ] ';'

/* ---------- types ---------- */
type         ::= { '*' } base { '[' constant ']' }
base         ::= name | name '<' type { ',' type } '>' | 'fn' '(' [ type { ',' type } ] ')' [ '->' type ]

/* ---------- statements ---------- */
block        ::= '{' { statement } '}'
statement    ::= block | ( 'let' | 'var' ) declarator { ',' declarator } ';' | destructuring
               | 'if' '(' expression ')' body [ 'else' body ] | 'while' '(' expression ')' body
               | 'do' body 'while' '(' expression ')' [ ';' ] | for | switch | match
               | 'return' [ expression ] ';' | ( 'break' | 'continue' ) [ name ] ';' | 'goto' name ';' | name ':' [ statement ]
               | 'defer' statement | 'try' block 'catch' [ '(' name ')' ] block | 'throw' expression ';'
               | 'unsafe' block | 'static' declarator { ',' declarator } ';' | expression ';' | ';'
body         ::= block | statement
declarator   ::= name [ ':' type ] [ '=' expression ]
for          ::= 'for' '(' ( name 'in' expression [ '..' expression ] | name ',' name 'in' expression
                           | ( ( 'let' | 'var' ) declarator { ',' declarator } | [ expression { ',' expression } ] ) ';'
                             [ expression ] ';' [ expression { ',' expression } ] ) ')' body
switch       ::= 'switch' '(' expression ')' '{' { ( 'case' expression | 'default' ) ':' { statement } } '}'
match        ::= 'match' '(' expression ')' '{' { ( '_' | pattern { '|' pattern } ) '=>' ( block | expression ) [ ',' | ';' ] } '}'

/* ---------- expressions (loosest to tightest) ---------- */
expression   ::= ternary [ ( '=' | '+=' | '-=' | '*=' | '/=' | '%=' | '&=' | '|=' | '^=' | '<<=' | '>>=' | '>>>=' ) expression ]
ternary      ::= coalesce [ '?' ternary ':' ternary ]
coalesce     ::= binary { '??' binary }
binary       ::= cast { binop cast }   /* 1 || · 2 && · 3 == != · 4 < > <= >= · 5 | · 6 ^ · 7 & · 8 << >> >>> · 9 + - · 10 * / % */
cast         ::= unary { 'as' type }
unary        ::= ( '-' | '!' | '~' | '&' | '*' | '++' | '--' ) unary | postfix
postfix      ::= primary { '(' [ expression { ',' expression } ] ')' | '[' expression ']' | '[' [ expression ] '..' [ expression ] ']'
                          | ( '.' | '->' ) name | '++' | '--' }
primary      ::= integer | float | string | fstring | 'true' | 'false' | 'null' | name | '(' expression ')'
               | '[' [ expression { ',' expression } ] ']' | '[' expression ';' constant ']'
               | type-name [ '<' type { ',' type } '>' ] '{' [ name ':' expression { ',' name ':' expression } ] '}'
               | ( 'sizeof' | 'alignof' ) '(' type ')' | 'offsetof' '(' type ',' name ')'
               | 'fn' '(' [ parameter { ',' parameter } ] ')' [ '->' type ] block | match
```

<p align="center"><sub>Generated pictures: <code>python3 docs/assets/generate_grammar.py</code> · the parser itself: <a href="docs/REFERENCE.md">src/parse.kc</a> (1,838 lines) and <code>src/lex.kc</code> (754 lines)</sub></p>
