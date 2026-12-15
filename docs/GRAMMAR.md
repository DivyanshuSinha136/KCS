# KingCobra language reference and grammar (kcs 2.10.2)

This is the grammar of the language that `kcs` compiles. It is written as EBNF and followed by the meaning of each form. Every form in it is exercised by `tests/grammar_tour.kc`; the async/network forms are exercised by `tests/async_*.kc`. See "Verification" at the end.

Notation: `A B` sequence, `A | B` choice, `[A]` optional, `{A}` zero or more, `( )` grouping, `'x'` literal text. *Italic-looking* names such as `Expr` are grammar rules. A trailing `;` inside quotes is a literal semicolon.

---

## 1. Lexical structure

**Source files** are UTF-8 (a byte order mark is accepted) or UTF-16 LE/BE (recognised by the byte order mark) and are converted to UTF-8 on reading.

**Comments** `// to end of line` and `/* block */`; `///` before a declaration is a doc comment used by `kcs doc`.

**Identifiers**
```
Ident     = IdStart { IdPart } ;
IdStart   = letter of any script | '_' ;
IdPart    = IdStart | digit ;           (* non-ASCII digits and combining marks only after the first character *)
```
Keywords cannot be used as identifiers (section 2). Names such as `loop`, `match`, `async`, `await`, `spawn`, `join`, `select`, `timeout`, `listen`, `accept`, `connect`, `send`, `recv`, `close`, `sleep`, `yield`, `defer`, `try`, `catch`, `throw`, `unsafe`, `volatile`, `asm`, `impl`, `interface`, `dyn`, `type`, `typedef`, `union`, `static_assert`, `container_of` are **contextual**: they only act as keywords where the grammar expects them, so existing programs that use them as variable names keep compiling.

**Literals**
```
Int       = Dec | '0x' Hex | '0b' Bin ;   (* '_' may separate digits: 1_000 *)
Float     = Dec '.' Dec [ ('e'|'E') ['+'|'-'] Dec ] ;
Char      = '\'' ( char | Escape ) '\'' ;           (* an int: 'A' == 65 *)
String    = '"' { char | Escape } '"' ;             (* type string / *u8, NUL terminated *)
FString   = 'f' '"' { char | '{' Expr '}' } '"' ;  (* f"x = {x}, {a + 1}" *)
Escape    = '\\' ( 'n' | 'r' | 't' | '0' | '\\' | '"' | '\'' | 'x' Hex Hex | 'u{' Hex+ '}' ) ;
Bool      = 'true' | 'false' ;
Null      = 'null' | 'NULL' ;
Duration  = Int [ 'ms' | 's' | 'sec' | 'min' ] ;   (* only after timeout / sleep; bare number = ms *)
```

**Preprocessor** (line based, before parsing): `#define NAME text`, `#define F(a, b) ...` (with `#x` stringify, `a ## b` paste, `...` and `__VA_ARGS__`, `\` continuation), `#undef`, `#ifdef`, `#ifndef`, `#if`, `#else`, `#endif`, `#include "f"`, `#error`, and the names `__LINE__`, `__FILE__`, `__WINDOWS__`, `__MACOS__`.

---

## 2. Keywords

Reserved: `fn let var const struct enum if else while do for in return break continue switch case default as sizeof alignof offsetof extern static import true false null NULL goto`.

---

## 3. Program structure

```
Program      = { TopLevel } ;
TopLevel     = Import | Const | ConstFn | Global | Function | StructDecl | UnionDecl
             | EnumDecl | Alias | ImplBlock | IfaceDecl | StaticAssert | Attribute TopLevel ;

Attribute    = '@align' '(' ConstExpr ')' | '@packed' | '@used' | '@inline' | '@noinline' | '@cold' | '@hot' ;
```
`@align(N)` N a power of two up to 4096 (before a `struct`, `union` or global); `@packed` equals `packed struct`; `@used` keeps a function when `-fgc-functions` would drop it; `@inline @noinline @cold @hot` are accepted as hints.

### 3.1 Imports
```
Import       = 'import' String [ 'as' Ident ] ';'
             | 'import' '{' ImportName { ',' ImportName } '}' 'from' String ';' ;
ImportName   = Ident [ 'as' Ident ] ;
```
* `import "f.kc";` puts the file's names in the global scope.
* `import "f.kc" as ns;` reaches everything through the alias: `ns.fn()`, `ns.Type`, `ns.CONST`, `ns.Enum.Member`, `ns.Type.make()`, `ns.Pair<int>`. One file is one module instance whatever its alias; aliases are private to the file that writes them.
* `import { add, V as Vec } from "f.kc";` brings only those names; naming one the file does not declare is an error.

### 3.2 Constants and globals
```
Const        = 'const' Ident [ ':' Type ] '=' ConstExpr ';' ;
Global       = ( 'let' | 'var' ) Declarator { ',' Declarator } ';' ;
Declarator   = Ident ( ':' Type [ '=' Init ] | '=' Init ) ;
Init         = ConstExpr | String | '&' Ident | ArrayLit | '[' ConstExpr ';' ConstExpr ']' ;
ArrayLit     = '[' [ Expr { ',' Expr } ] ']' ;
```
`[0; 64]` repeats a value. A global initializer must be a constant. `let` is read-only, `var` is mutable.

### 3.3 Functions
```
Function     = { 'async' } [ 'static' | 'extern' ] 'fn' Ident [ TypeParams ] '(' [ Params ] ')' [ '->' Type ] ( Block | ';' ) ;
ConstFn      = 'const' 'fn' Ident '(' [ Params ] ')' [ '->' Type ] Block ;
TypeParams   = '<' Ident [ ':' Ident ] { ',' Ident [ ':' Ident ] } '>' ;
Params       = Param { ',' Param } ;
Param        = Ident ':' Type [ '=' Expr ]            (* default argument: the caller supplies it *)
             | '...' Ident ':' Type ;                 (* must be last; Ident is a *T plus a hidden count *)
```
* `extern fn name(...) -> T;` declares a C function (optionally `from "lib"`); it has no body.
* Generic functions are instantiated per use: `fn biggest<T>(a: T, b: T) -> T`. `<T: Iface>` requires `T` to implement the interface.
* `async fn` starts a task when called (section 7).
* A **const fn** is an ordinary function that kcs can also run while compiling. It may only use integers, local `let`/`var`, assignments, `++ --`, `if`, `while`, `do`, `for`, `break`, `continue`, `return` and calls to other const fns; it must be defined before it is used; recursion depth is limited to 200 and evaluation to 20 million steps. Used in `const X = f(3);`, array sizes, `static_assert`, patterns.

### 3.4 Types and type declarations
```
Type         = 'int' | 'i8' | 'i16' | 'i32' | 'i64' | 'isize'
             | 'u8' | 'u16' | 'u32' | 'u64' | 'usize'
             | 'bool' | 'float' | 'f64' | 'double' | 'f32' | 'string' | 'void'
             | '*' Type                                   (* pointer *)
             | Type '[' ConstExpr ']'                     (* array *)
             | 'fn' '(' [ Type { ',' Type } ] ')' [ '->' Type ]
             | 'dyn' Ident                                (* interface object: data pointer + method table *)
             | 'Result' '<' Type ',' Type '>'
             | 'Chan' '<' Type '>'
             | [ Ident '.' ] Ident [ '<' Type { ',' Type } '>' ] ;     (* struct, enum, alias, generic instance *)

StructDecl   = [ 'packed' ] 'struct' Ident [ '<' Ident { ',' Ident } '>' ] '{' [ Field { ',' Field } [ ',' ] ] '}' ;
UnionDecl    = 'union' Ident '{' Field { ',' Field } [ ',' ] '}' ;
Field        = Ident ':' Type ;
EnumDecl     = 'enum' Ident '{' Member { ',' Member } [ ',' ] '}' ;
Member       = Ident [ '=' ConstExpr ] ;                  (* Enum.Member *)
Alias        = 'typedef' Type Ident ';' | 'type' Ident '=' Type ';' ;
```
`int` is a 64-bit signed integer. `*u8[4]` is a pointer to an array; use `int[N]` for tables of addresses. Struct values are copied, passed and returned by value.

### 3.5 impl blocks and interfaces
```
ImplBlock    = 'impl' Ident [ '<' Ident { ',' Ident } '>' ] '{' { Function } '}'
             | 'impl' Ident 'for' Ident '{' { Function } '}' ;
IfaceDecl    = 'interface' Ident '{' { 'fn' Ident '(' [ 'self' [ ',' Params ] ] ')' [ '->' Type ] ';' } '}' ;
```
`self` in a method of a struct is a **pointer**: write `self->x`, and changes are visible to the caller. A method call needs an addressable receiver (a variable, field or element), not a temporary. `impl Iface for Type` is checked: every method must exist. `dyn Iface(&x)` or `&x as dyn Iface` builds an interface object; calls on it dispatch dynamically.

### 3.6 static_assert
```
StaticAssert = 'static_assert' '(' ConstExpr [ ',' String ] ')' ';' ;
```
At top level or inside a function. `sizeof`, `alignof`, `offsetof` and const fn calls are allowed.

---

## 4. Statements

```
Block        = '{' { Stmt } '}' ;
Stmt         = Block | LetStmt | IfStmt | WhileStmt | DoStmt | ForStmt | LoopStmt | SwitchStmt | MatchStmt
             | 'return' [ Expr ] ';' | 'break' [ Ident ] ';' | 'continue' [ Ident ] ';'
             | 'goto' Ident ';' | Ident ':' Stmt
             | 'defer' ( Expr ';' | Block ) | TryStmt | 'throw' Expr ';'
             | 'unsafe' Block | AsmStmt | AsyncStmt | StaticAssert | Expr ';' ;

LetStmt      = ( 'let' | 'var' | 'static' ) Declarator { ',' Declarator } ';'
             | ( 'let' | 'var' ) '[' Ident { ',' Ident } [ ',' '...' Ident ] ']' '=' Expr ';'
             | ( 'let' | 'var' ) '{' Ident [ ':' Ident ] { ',' Ident [ ':' Ident ] } '}' '=' Expr ';' ;
```
Locals are zero-initialised. `static n = 0;` is a function-local variable that keeps its value between calls. `let [a, b] = arr;` and `let {x, y: renamed} = s;` destructure scalar elements/fields.

```
Cond         = '(' Expr ')' | Expr ;                     (* parentheses are optional *)
IfStmt       = 'if' Cond Block [ 'else' ( IfStmt | Block ) ] ;
WhileStmt    = 'while' Cond Block ;
DoStmt       = 'do' Block 'while' Cond ';' ;
LoopStmt     = 'loop' Block ;                            (* infinite; leave with break *)
ForStmt      = 'for' [ '(' ] ForHead [ ')' ] Block ;
ForHead      = [ LetOrExprList ] ';' [ Expr ] ';' [ ExprList ]       (* C style; comma lists allowed *)
             | Ident 'in' Expr '..' Expr                              (* range, end excluded *)
             | Ident 'in' Expr                                        (* array, string, ...rest *)
             | Ident ',' Ident 'in' Expr ;                            (* index, value *)
SwitchStmt   = 'switch' Cond '{' { 'case' ConstExpr ':' { Stmt } } [ 'default' ':' { Stmt } ] '}' ;
```
`switch` **falls through** from one case to the next like C; end a case with `break;` to leave. `if (a & 1) == 0 { }` is read as one expression; `if (c) *p = 1;` still means a parenthesised condition followed by a statement. A label before a loop lets `break outer;` and `continue outer;` leave nested loops. `goto` is function wide; it does not run pending `defer`s forward and may not jump forward out of a `try`.

```
TryStmt      = 'try' Block 'catch' '(' Ident ')' Block ;
```
`throw v;` carries an `int` or pointer to the nearest enclosing `catch`. `try`/`catch` is per task: a task may `await` inside a `try`. A throw does not run pending `defer`s while unwinding.

`defer` runs its statement when the enclosing block is left (also by `return`, `break`, `continue`), last-in first-out.

```
AsmStmt      = 'asm' '(' String ')' ';' | 'asm' '{' Int { ',' Int } '}' ;
```
`asm("nop")` accepts fixed operand-less instructions per target; `asm { 0x0F, 0x05 }` emits raw bytes (x86-64) or 32-bit words (RISC-V, AArch64).

### 4.1 match

```
MatchStmt    = 'match' '(' Expr ')' '{' { Arm } '}' ;
Arm          = Pattern { '|' Pattern } [ 'if' Expr ] '=>' ( Expr ',' | Block | Stmt ) ;
Pattern      = '_'
             | ConstExpr                                   (* 5, 'a', Color.Red, NAME *)
             | [ ConstExpr ] ( '..' | '..=' ) [ ConstExpr ] (* ranges: 1..5, 1..=5, ..0, 10.. *)
             | Ident                                       (* binds the value *)
             | 'Ok' '(' Pattern ')' | 'Err' '(' Pattern ')'
             | Ident '{' FieldPat { ',' FieldPat } '}' ;   (* Pt { x: 0, y }  *)
FieldPat     = Ident [ ':' Pattern ] ;
```
* `match` can be a statement or an expression (`return match (n) { ... };`); as an expression every case must produce a value.
* `a..b` excludes `b`, `a..=b` includes it, `..b` means "below b", `a..` means "a and above".
* Arms are tried **top to bottom**, the first that matches (and whose `if` guard is true) wins.
* A bare name binds the matched value; `Pt { x, y }` binds the fields `x` and `y`.
* **Exhaustiveness**: a value-producing `match` on an `enum` must name every member or end in `_` (otherwise an error); a statement `match` on an enum that misses members warns (`-Wmatch`). A `match` on a `Result` must cover both `Ok` and `Err`, or have `_`. A match on a struct needs an arm that always matches.

---

## 5. Expressions

Precedence, from loosest to tightest (all binary operators are left associative):

| Level | Operators |
|---|---|
| 0 | assignment `= += -= *= /= %= &= \|= ^= <<= >>= >>>=` (right associative) |
| 1 | `?:` ternary (right associative) |
| 2 | `??` |
| 3 | `\|\|` |
| 4 | `&&` |
| 5 | `== !=` |
| 6 | `< > <= >=` |
| 7 | `\|` |
| 8 | `^` |
| 9 | `&` |
| 10 | `<< >> >>>` |
| 11 | `+ -` |
| 12 | `* / %` |
| 13 | `as` (cast) |
| 14 | prefix `- ! ~ & * ++ -- sizeof volatile await` |
| 15 | postfix `() [] . -> ++ -- ?` |

Note that **comparisons bind looser than `& | ^`** (unlike C): `x & 1 == 0` is `(x & 1) == 0`. `>>` is arithmetic, `>>>` is logical.

```
Primary      = Int | Float | Char | String | FString | Bool | Null | Ident | '(' Expr ')'
             | ArrayLit | StructLit | Lambda | Sizeof | Intrinsic | MatchExpr | 'volatile' Unary ;
StructLit    = [ Ident '.' ] Ident [ '<' Type '>' ] '{' [ Ident ':' Expr { ',' Ident ':' Expr } ] '}' ;
Lambda       = 'fn' '(' [ Params ] ')' [ '->' Type ] Block ;
Sizeof       = ( 'sizeof' | 'alignof' ) '(' Type ')' | 'offsetof' '(' Type ',' Ident ')' ;
Postfix      = Primary { '(' [ Expr { ',' Expr } ] ')' | '[' Expr ']' | '[' [Expr] '..' [Expr] ']'
             | '.' Ident | '->' Ident | '++' | '--' | '?' } ;
```
* `a ?? b` is `b` when `a` is null/zero.
* `s[lo..hi]`, `s[..hi]`, `s[lo..]` on strings, arrays and pointers return a **copy** (a pointer slice needs `hi`).
* Lambdas capture variables of the enclosing function **by value**. A lambda is an ordinary function pointer.
* `expr?` on a `Result` returns the `Err` from the current function or yields the `Ok` value. `return Ok(v);` / `return Err(e);` build results; methods `is_ok`, `is_err`, `unwrap`, ...
* `volatile *p`, `volatile a[i]`: an access that is always performed, in order.
* Intrinsics (full tables in chapter 9): x86-64 hardware control (`cpuid rdmsr wrmsr read_cr0 lgdt lidt invlpg rep_movsb popcnt rotl atomic_or ...`), `syscall(n, a1..a6)`, `inb/inw/inl outb/outw/outl cli sti hlt pause rdtsc int3 ud2 mfence`, `atomic_xchg/add/cas`, `fnaddr(f)`, `callp(addr, args...)`, `fsqrt`, `fabs`, `container_of(ptr, Type, field)`, `len(x)`.
* Checked arithmetic functions: `checked_add/sub/mul(a, b, &out) -> bool`, `wrapping_add/sub/mul(a, b)`. Build with `--check` (or `--check-overflow`, `--check-bounds`, `--check-div`) to trap on overflow, bounds and division by zero (exit code 101 with file:line).

---

## 6. Constant expressions

`ConstExpr` is evaluated by the compiler: integer/char/bool literals, earlier `const` names, `Enum.Member`, `sizeof`/`alignof`/`offsetof`, casts to integer types, `- ~ !`, every binary operator, `?:`, `&&`, `||`, and calls to a `const fn`. Division by zero is a compile error.

---

## 7. Concurrency and networking (async)

Loaded automatically when a program uses one of these words. Tasks are stackful coroutines scheduled cooperatively by an event loop on one thread; nothing is preempted, a task runs until it awaits.

```
AsyncStmt    = 'join' Expr { ',' Expr } ';'
             | 'spawn' Call ';'
             | 'close' Expr ';'
             | 'select' '{' { 'case' Expr Block } [ 'timeout' Duration Block ] '}' ;
AwaitExpr    = 'await' ( Expr | Call )
             | 'await' Expr 'timeout' Duration [ 'else' Expr ]
             | 'await' 'sleep' Duration | 'await' 'yield'
             | 'await' 'accept' Expr
             | 'await' 'connect' [ 'tls' ] Expr ',' Expr
             | 'await' 'recv' Expr ',' Expr ',' Expr
             | 'await' 'send' Expr ',' ( Expr ',' Expr | String ) ;
ListenExpr   = 'listen' Expr ;
```
* `async fn f(...)`: calling `f(..)` starts a task and returns its handle. Parameters: up to 6 integers/pointers (structs are passed by pointer). Result: nothing, an integer or a pointer. `async fn main()` is allowed.
* `await t` waits for a task; outside any task it runs the event loop until the task is done.
* `await t timeout 5s else -1`: the value, or the `else` value (default 0) after the time; a timed-out task keeps running.
* `connect tls host, port` gives an encrypted connection (TLS 1.3 client); names are resolved by the built-in DNS client (Linux/macOS).
* Library types (all cooperative): `Chan<T>` (`new(cap)`, `send`, `recv`, `recv_or`, `try_send`, `try_recv`, `close`, `len`, `is_closed`; tasks take `*Chan<T>`), `Mutex`, `WaitGroup`, `Ticker` (drift-free), UDP (`udp_open`, `udp6_open`, `udp_sendto`, `udp_recvfrom`), IPv6 (`sock_listen6`, `sock_connect6`), worker pool (`pool_start`, `pool_run`) and async files (`afile_open/read/write/pread/pwrite/close`).

---

## 8. Tools that go with the language

`kcs fmt` (formatter), `kcs lint` (rules L001-L007), `kcs lsp` (language server), `kcs doc` (documentation from `///` comments), `-g` (DWARF 4 debug info). See `docs/editors.md`.

---

## 9. Verification

Each row says where the check ran and what it covers. A row is ticked only when it was actually executed on that machine.

| What | Linux (Claude's machine) | Windows (your machine) |
|---|---|---|
| `tests/grammar_tour.kc`, 50 checks: literals, operators, types, declarations, statements, match, Result and `?`, system syntax | ✔ 50/50 at -O0, -O1, -O2 | run it, see below |
| `tests/const_fn.kc` (const fn) | ✔ -O0/-O1/-O2 | ✔ printed `const fn ok` |
| `tests/match_patterns.kc` (ranges, guards, destructuring) | ✔ -O0/-O1/-O2 | built; exit code not yet confirmed |
| `tests/checked_fns.kc`, `trap_demo.kc` (checked arithmetic, `--check`) | ✔ traps exit 101 | `trap_demo` with no argument printed `fine ...`; run `trap_demo.exe 1` to confirm a trap |
| Async/network (`tests/async_*.kc`) | ✔ except IPv6 sockets (the sandbox kernel has no IPv6) | async examples not yet run |
| Same grammar tour on an **emulated** Windows host (PE loader harness) | ✔ 50/50 | not applicable |

**Linux** (Claude's machine): Linux 6.18 x86-64 sandbox, kcs 2.10.1 built by `sh bootstrap.sh` (fixed point reached), full `tests/run.sh`: all checks pass except `flat binary`, which fails only because `xxd` is not installed there.

**Windows** (your machine): to complete the column, run in `tests` or the examples folder:

```
kcs tests\grammar_tour.kc -o grammar_tour.exe
grammar_tour.exe
echo %ERRORLEVEL%
```
Expected output `grammar tour: 50 / 50 ok` and `0`. Then `kcs match_patterns.kc -o m.exe`, `m.exe`, `echo %ERRORLEVEL%` should print `0`, and `kcs trap_demo.kc --check -o t.exe` then `t.exe 1` should end with exit code `101`.

Not verified anywhere: macOS on real hardware (only an emulated host), aarch64/riscv64 async, IPv6 sockets at run time.
