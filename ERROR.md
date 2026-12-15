<p align="center">
  <img src="docs/assets/error/hero.svg" alt="KingCobra errors, explained" width="900">
</p>

<p align="center">
  <a href="README.md">README</a> ·
  <a href="CLI.md">CLI</a> ·
  <a href="#reading">Reading an error</a> ·
  <a href="#syntax">Syntax</a> ·
  <a href="#names">Names</a> ·
  <a href="#types">Types</a> ·
  <a href="#calls">Calls</a> ·
  <a href="#flow">Control flow</a> ·
  <a href="#program">Program</a> ·
  <a href="#uncoded">No code</a> ·
  <a href="#silent">Silent</a> ·
  <a href="#runtime">Runtime</a> ·
  <a href="#cheat-sheet">Cheat sheet</a>
</p>

<p align="center">
  <img src="docs/assets/error/icon-bug.svg" width="64" alt=""> <img src="docs/assets/error/icon-stop.svg" width="64" alt=""> <img src="docs/assets/error/icon-bulb.svg" width="64" alt=""> <img src="docs/assets/error/icon-magnify.svg" width="64" alt=""> <img src="docs/assets/error/icon-wrench.svg" width="64" alt=""> <img src="docs/assets/error/icon-book.svg" width="64" alt="">
</p>

# KingCobra errors, explained

Every problem you can hit falls into one of five kinds. This guide covers all of them: what the message means, **why** the compiler or the program stops, and **how to fix it**.

| Kind | Looks like | Section |
|------|-----------|---------|
| **Compile errors with a code** | `error: undefined name 'count' [KC0201]` | [1–9](#reading) |
| **Compile errors without a code** | `error: struct values are not supported here; …` | [No code](#uncoded) |
| **Command-line, project and package errors** | `kcs: error: unknown target 'mars' [KD0005]` | [KD](#command-line), [Projects](#project) |
| **Warnings** | `warning: unused variable 'u' [-Wunused-variable]` | [Warnings](#warnings) |
| **Run-time failures** | `Segmentation fault`, `assertion failed`, exit 139 | [Runtime](#runtime) |

Every example below was compiled with `kcs` 2.6.0 on Linux (the error-code list was re-checked against `kcs explain` in 2.10.2 and is unchanged; the Result and `--check` section was run with 2.10.2) and the message is copied from the real output. Two codes, `KC0801` and `KC9901`, cannot be triggered on purpose; they are described from the compiler's own explanation.

---

## <a id="reading"></a>Reading an error

<p align="center"><img src="docs/assets/error/pipeline.svg" alt="Where an error comes from" width="900"></p>

```text
bad.kc:1:38: error: undefined name 'count' [KC0201]
   1 | fn main() -> int { let x = 1; return count; }
     |                                      ^
     = help: declare it with let/var/const, import the file that defines it, or fix the spelling (kcs explain KC0201)
```

| Part | Meaning |
|------|---------|
| `bad.kc:1:38` | file, line, column; the caret `^` points at the column |
| `error` / `warning` | an error stops the build; a warning does not (unless `-Werror`) |
| `undefined name 'count'` | what is wrong, with the name involved |
| `[KC0201]` | a stable code; look it up with `kcs explain KC0201` |
| `= help:` | the compiler's suggestion (hidden by `-fno-diagnostics-hints`) |

A misspelled name, option, command or project key also gets a **did you mean** line.

### The fix loop

<p align="center"><img src="docs/assets/error/loop.svg" alt="Read, explain, fix, check" width="900"></p>

1. **Fix the first error first.** A missing `)` can make the next ten lines look wrong.
2. `kcs explain KCxxxx` shows the meaning, an example and the fix.
3. Fix one thing, then run `kcs check` (it parses and type-checks only, and is fast). `kcs watch check` does it on every save.
4. Repeat until it prints `Finished no errors`.

For editors and scripts, `-fdiagnostics-format=json` prints one JSON object per error: `kind`, `code`, `file`, `line`, `column`, `message`, `hint`.

<p align="center"><img src="docs/assets/error/families.svg" alt="The nine code families" width="900"></p>

---

## <a id="syntax"></a>KC01xx — syntax errors

The parser could not read your text as KingCobra. **Why it happens:** a character is missing, extra or in the wrong place. The caret usually points just *after* the real mistake.

### KC0101 · expected an expression

A value was needed and something else was found.

```kc
fn main() -> int { let y = 1 +; return y; }
```
```text
error: expected an expression [KC0101]
```

**Fix:** a dangling operator (`1 +`), a missing argument or a stray comma. Add the missing value or delete the operator.

### KC0102 · expected a name

A name was needed after `let`, `var`, `fn`, `struct`, … or after a dot.

```kc
fn main() -> int { let 3x = 1; return 0; }
```

**Why:** a name may use letters, digits and `_`, but cannot start with a digit and cannot be a keyword. Note that a broken parameter list such as `fn main( -> int {` is also reported as `KC0102`, because the parser was still waiting for a parameter name.

**Fix:** write a plain identifier (`let x3 = 1;`).

### KC0103 · expected a type

```kc
fn main() -> int { let x: = 1; return x; }
```

**Why:** after `:` a type must follow.
**Fix:** write one — `int`, `u8`, `*T`, `T[N]`, `fn(A) -> R`, or a struct, enum or alias name — or drop the `:` and let it be inferred.

### KC0104 · expected a declaration

```kc
x = 3;                         // a statement at the top level
fn main() -> int { return 0; }
```

**Why:** the top level of a file may only contain `fn`, `struct`, `enum`, `const`, `let`, `var`, `extern`, `import` and `type`. Statements belong inside a function.
**Fix:** move the statement into `main` (or another function), or make it a declaration: `var x = 3;`.

### KC0105 · expected `)` / `]` / `;` / …

```kc
fn main() -> int { return (1 + 2; }          // expected ')'
fn main() -> int { var a = [1, 2; return 0; } // expected ']'
fn main() -> int { if (1) return 0 }          // expected ';'
```

**Why:** an opening bracket was never closed, or a `;` is missing. The message names the missing token.
**Fix:** look **just before** the caret for the missing `) ] } ; ,`. An editor that matches brackets finds these instantly.

### KC0106 · unexpected end of file inside a block

```kc
fn main() -> int {
```
```text
KC0106.kc:2:1: error: unexpected end of file inside a block [KC0106]
```

**Why:** a `{`, `(` or `[` was opened and the file ended. **Fix:** close it; the real mistake is usually somewhere above, where one brace is missing.

### KC0107 · unterminated string, comment or f-string

```kc
fn main() -> int { let s = "abc; return 0; }       // string never closed
fn main() -> int { /* never closed
return 0; }                                        // comment never closed
fn main() -> int { let s = f"abc {1"; return 0; }  // f-string expression never closed
```

**Why:** the lexer reads to the end of the file looking for the closing `"` or `*/`. **Fix:** add the closing quote, `*/` or `}`. If a string contains a quote, escape it: `"say \"hi\""`.

### KC0108 · unknown escape sequence

```kc
let s = "a\qb";
```

**Why:** only some backslash sequences exist. **Fix:** use `\n \t \r \0 \\ \" \' \xHH`; to print a literal backslash write `\\`.

### KC0109 · preprocessor error

```kc
#bogus
```
```text
error: unknown preprocessor directive [KC0109]
```

**Why:** a line beginning with `#` is not a known directive, or its arguments are malformed. **Fix:** check the spelling and arguments of the `#` line.

---

## <a id="names"></a>KC02xx — names

The code parses, but a name does not mean anything (or means two things).

### KC0201 · undefined name

```kc
fn main() -> int { return count; }
```
```text
error: undefined name 'count' [KC0201]
```

**Why:** `count` was never declared where it is used. Local variables exist only inside the block that declares them; a variable declared inside an `if` is gone after the `}`.
**Fix:** declare it with `let`/`var`/`const`, `import` the file that defines it, move the declaration to a wider block, or fix the spelling (the compiler suggests close names).

### KC0202 · undefined function

```kc
fn main() -> int { return compute(3); }
```
```text
error: undefined function 'compute' [KC0202]
```

**Why:** no `fn compute` exists in this program, in an imported file or in the built-in runtime. It also appears when you **call a variable that is not a function**: `var x = 3; x(1);` reports `undefined function 'x'`. And a target-specific intrinsic that does not exist for the current target (for instance `csr_read` when building for x86-64) is reported as undefined too.
**Fix:** declare the function, import its file, fix the spelling, or pick the right target. Methods are written `value.method()`, not `method(value)`.

### KC0203 · no such field

```kc
struct P { x: int, y: int }
fn main() -> int { var p = P { x: 1, y: 2 }; return p.z; }
```
```text
error: no such field 'z' [KC0203]
```

**Why:** the struct does not declare that field. **Fix:** compare with the `struct` definition ([STRUCT.md](STRUCT.md)); watch for typos and for fields that were renamed.

### KC0204 · no such method

```kc
struct C { n: int }
fn main() -> int { var c = C { n: 1 }; return c.bump(); }
```
```text
error: no such method [KC0204]
```

**Why:** `value.name()` calls the function `name` declared in an `impl` block of the value's type, and there is none. **Fix:** add it:

```kc
impl C { fn bump(self) -> int { self.n++; return self.n; } }
```

### KC0205 · name defined twice

```kc
fn f() -> int { return 1; }
fn f() -> int { return 2; }
```
```text
error: name defined twice [KC0205]
```

**Why:** two declarations in one scope use one name. This also happens **across files**: if `main.kc` and an imported `b.kc` both define `g`, the second definition is reported. **Fix:** rename one, or delete the duplicate. Files that import each other in a cycle are read once and are not an error.

---

## <a id="types"></a>KC03xx — types

The names exist, but the values do not fit together. KingCobra is statically typed: every expression has a type known at compile time.

### KC0301 · invalid operands

```kc
fn main() -> int { var p: *int = null; var q = p * 2; return 0; }   // pointer * int
fn main() -> int { var s = "a"; var q = s * s; return 0; }          // string * string
fn main() -> int { var f = 1.5; var q = f % 2; return 0; }          // % on a float
```
```text
error: invalid operands to a binary operator [KC0301]
error: this operator does not apply to floating-point values (only + - * / and comparisons) [KC0301]
```

**Why:** the operator does not exist for those types. Floats support `+ - * /` and comparisons only; pointers support only addition, subtraction and comparison.
**Fix:** convert one side with `as` (`x as float`), or use the right operator or function for the job (for the remainder of a float, convert to integers first).

### KC0302 · cannot convert

```kc
fn main() -> int { let x: int = "a"; return 0; }
fn f(x: int) -> int { return x; }
fn main() -> int { return f("s"); }
fn main() -> int { var p: *int = 5; return 0; }
```
```text
error: cannot convert *u8 to int [KC0302]
error: cannot convert int to *int [KC0302]
```

**Why:** a value of one type was put where another is required, and there is no implicit conversion. A string is a `*u8`, so a string where a number is expected shows `*u8`.
**Fix:** use the right type, or convert on purpose with `as` between integers, floats and pointers: `5 as *int`, `x as u8`. Parsing text into a number is a function call, not a cast (see [FUNCTION.md](FUNCTION.md)).

### KC0303 · dereferencing a non-pointer

```kc
fn main() -> int { var x = 3; var y = *x; return 0; }
```
```text
error: cannot dereference a non-pointer [KC0303]
```

**Why:** `*` and `->` work on pointers; `.` works on structs (or a pointer to one — kcs accepts both). `x` is an `int`.
**Fix:** take the address first (`&x`), or remove the `*`. See [POINTER.md](POINTER.md).

### KC0304 · expression is not an lvalue

```kc
fn main() -> int { 3 = 4; return 0; }
```
```text
error: expression is not an lvalue [KC0304]
```

**Why:** the left side of `=` must be somewhere a value can be stored. **Fix:** assign to a variable, a field, an array element or a dereferenced pointer (`*p = 4`).

### KC0306 · struct used before it is defined

```kc
struct A { b: B }          // B is not defined yet
struct B { x: int }
fn main() -> int { return 0; }
```
```text
error: field has an incomplete struct type; use a pointer [KC0306]
```

**Why:** to lay out `A` the compiler needs the size of `B`, which it has not seen. **Fix:** declare `B` first, or store a pointer (`b: *B`), which has a known size. A related slip: creating a struct literal of a struct declared *later* in the file (`var a = Later { x: 1 };`) is reported by the parser as `expected ';' [KC0105]`, because `Later` is not yet known to be a type. Declare structs before you use them by value.

---

## <a id="calls"></a>KC04xx — calls and functions

### KC0401 · wrong number of arguments

```kc
fn add(a: int, b: int) -> int { return a + b; }
fn main() -> int { return add(1); }
```
```text
error: wrong number of arguments [KC0401]
```

**Why:** too few or too many arguments. **Fix:** compare the call with the declaration. Parameters with a default value (`b: int = 0`) and `...rest` parameters may be left out.

### KC0402 · cannot be called

```kc
fn main() -> int { return 5(1); }
```
```text
error: this expression cannot be called [KC0402]
```

**Why:** the thing in front of `( )` is not a function. Only functions, function pointers and closures can be called. (A plain variable name gives `KC0202` instead.) **Fix:** remove the parentheses, or call something callable.

### KC0403 · missing return value

```kc
fn f() -> int { return; }          // error: this function must return a value
fn g() { return 1; }               // error: a void function cannot return a value
```
```text
error: this function must return a value [KC0403]
error: a void function cannot return a value [KC0403]
```

**Why:** a `return` disagrees with the declared type. **Fix:** write `return value;` in an `int`-returning function, or give the function a return type (`-> int`) or drop the value.

> **Important:** the compiler does **not** detect a function that *runs off the end* without returning (`fn sign(x: int) -> int { if (x > 0) { return 1; } }`). It compiles, and the result is whatever was left over. See [Silent mistakes](#silent).

### KC0404 · default parameter order

```kc
fn f(a: int = 1, b: int) -> int { return a + b; }
```
```text
error: a parameter without a default cannot follow one with a default [KC0404]
```

**Why:** once one parameter has a default, a caller may omit it, so every later one must be omittable too. **Fix:** put parameters with defaults last.

---

## <a id="flow"></a>KC05xx — control flow

### KC0501 · break or continue outside a loop

```kc
fn main() -> int { break; return 0; }
```
```text
error: break outside a loop or switch [KC0501]
```

**Why:** `break` and `continue` need a surrounding `while`, `for` or `do` (`break` also works in `switch`). **Fix:** move it inside a loop, or use `return`.

### KC0502 · label problem

```kc
fn main() -> int { goto done; return 1; }                 // label 'done' used but not defined
fn main() -> int { for (;;) { break outer; } return 0; }  // no enclosing loop or switch labeled 'outer'
```

**Why:** a `goto` or `break name;` names a label that does not exist or does not enclose the statement. Labels are function-wide, and a `goto` may not jump forward out of a `try` block. **Fix:** define the label (`done:`), or put the label on the loop you want to leave (`outer: for (...) { ... break outer; }`).

### KC0503 · match / switch problem

```kc
fn f(x: int) -> int { return match (x) { 1 => 10 }; }        // a match used as a value needs a `_` arm
fn main() -> int { var s = "a"; switch (s) { case 1: return 1; } return 0; }   // switch needs an integer
fn main() -> int { return match (1.5) { _ => 1 }; }          // match needs an integer, character or enum
```

**Why:** `switch` and `match` work on integers, characters and enums only — **not on strings or floats**. A `match` that produces a value must cover every case, so it needs a `_` (default) arm.
**Fix:** add `_ => …`, switch on an integer, or use an `if` chain with `strcmp` for strings.

### KC0504 · try without catch

```kc
fn main() -> int { try { return 1; } return 0; }
```
```text
error: expected 'catch' after the try block [KC0504]
```

**Fix:** `try { … } catch (e) { … }`.

---

## <a id="program"></a>KC06xx and KC07xx — the program as a whole

### KC0601 · no entry point

```kc
fn helper() -> int { return 1; }
```
```text
kcs: error: an executable needs a `fn main` [KC0601]
```

**Why:** an executable starts at `main`. Libraries (`-shared`), objects (`-c`) and flat images (`--entry`) do not need one — and `kcs check` does not demand it either, so a file can pass `check` and still fail to build.
**Fix:** add `fn main() -> int`, or build with `-shared` / `-c`, or `--target=flat --entry name`.

### KC0602 · imported function in this output

```kc
extern fn puts(s: *u8) -> int;
fn main() -> int { puts("x"); return 0; }
```
```text
error: imports (extern fn) need an object, shared-library or Windows output [KC0602]
```

**Why:** `extern fn` needs a dynamic loader or a linker, and a static Linux executable has neither.
**Fix:** use a built-in (`println`), or talk to the kernel with `syscall(...)` (see [FUNCTION.md](FUNCTION.md)); or build an object (`-c`), a shared library (`-shared`) or a Windows/macOS output.

### KC0603 · import syntax

```kc
import std.io;
```
```text
error: import expects a file name string (std.* modules are not part of the native subset) [KC0603]
```

**Fix:** `import "file.kc";` or `import "file.kc" as name;`. Standard-library modules are ordinary files you import by name.

### KC0604 · file not found

```text
KC0604.kc:1:1: error: cannot read file [KC0604]
nothere.kc: no such file (looked next to the importing file, in KCS_PATH, the installed packages and the standard library)
```

**Why:** the source file or an imported file could not be opened — a typo, a wrong folder, or a package that is not installed. A mistyped **command** (`kcs buidl`) ends up here too, because anything that is not a command name is treated as a file.
**Fix:** check the path. `import` is searched next to the importing file, then `-I` directories and `[build] include`, `KCS_PATH`, installed packages, then the standard library; `kcs paths` prints the list. Install the missing package ([PACKAGE-PUBLISH.md](PACKAGE-PUBLISH.md)).

### KC0605 · needs the built-in runtime

```kc
fn main() -> int { var n = 3; var f = fn(x: int) -> int { return x + n; }; return f(1); }
```
Built with `kcs -ffreestanding -nostdlib …`:
```text
error: closures that capture variables need the runtime (builtins.kc): drop -ffreestanding / -nostdlib [KC0605]
```

**Why:** a closure that captures `n` needs helper code that lives in `builtins.kc`, which `-ffreestanding` / `-nostdlib` / `-fno-builtin` switch off. **Fix:** remove those flags, or avoid capturing variables.

### KC0606 · target-specific intrinsic

```text
syscall exists only for riscv64 Linux programs (use --target=riscv64) [KC0606]      (on --target=riscv64-elf)
syscall is a Linux intrinsic; it does not exist on Windows [KC0606]                 (on --target=windows)
this intrinsic belongs to x86-64 (RISC-V uses memory-mapped I/O through pointers) [KC0606]   (inb on RISC-V)
```

**Why:** intrinsics like `syscall`, `inb`/`outb`, `csr_read` or `sysreg_read` exist only on some targets. **Fix:** use the one that belongs to your `--target`; see [RISCV.md](RISCV.md) for RISC-V.

### KC0701 · built-in call shape

```kc
fn main() -> int { return len(1, 2, 3); }
```
```text
error: len takes exactly 1 argument [KC0701]
```

**Why:** a built-in (`len`, `str`, `typeof`, `assert`, …) got the wrong arguments. **Fix:** check [FUNCTION.md](FUNCTION.md) for the arguments of each. (Some of these, such as `len()` with nothing, are reported without a code — see [below](#uncoded).)

### KC0702 · print argument not printable

```kc
struct P { x: int }
fn make() -> P { return P { x: 1 }; }
fn main() -> int { println(make()); return 0; }
```
```text
error: print: a struct value must be a variable (assign it to one first) [KC0702]
```

**Why:** `print`, `println`, `str` and f-strings format a value by its **static type**, so a struct has to be a named variable. **Fix:** `var p = make(); println(p);`.

---

## KC08xx and KC09xx — limits and globals

### KC0901 · global initializer is not a constant

```kc
fn f() -> int { return 1; }
var n = f();
fn main() -> int { return n; }
```
```text
error: a global initializer must be a constant [KC0901]
```

**Why:** a global is laid into the program image at compile time, so it cannot call functions. Struct initializers on globals are rejected for the same reason.
**Fix:** use a constant (numbers, strings, `&global`, array literals) and assign the real value at the start of `main`:

```kc
var n = 0;
fn main() -> int { n = f(); return n; }
```

### KC0801 · compiler capacity limit

A fixed-size table inside `kcs` is full. It is very rare. **Fix:** split the function or the file into smaller pieces; the limit is fixed in the compiler.

### KC9901 · internal compiler error

`kcs` reached a state that should be impossible. **This is a compiler bug, not a mistake in your code.** Report it with the smallest program that triggers it, and the output of `kcs version`.

---

## <a id="uncoded"></a>Errors without a code

Some messages carry no `[KC…]` tag and `kcs explain` cannot help. They are still compile errors.

| Message | Why | Fix |
|---------|-----|-----|
| `struct values are not supported here; use a pointer or access a field` | you used a whole struct as an operand: `a + a`, `a as int`, `var n: int = s`, `a == b` | work with fields (`a.x + b.x`), or pass a pointer ([STRUCT.md](STRUCT.md)) |
| `a float can only be cast to an integer or another float` | `f as *int` | cast the float to an integer first |
| `only integers can be converted to a floating-point type` | `"abc" as float` | parse the text with a function, or cast an integer |
| `'len' needs an argument` · `'assert' needs an argument` · `'typeof' needs an argument` | a built-in called with nothing | pass the argument |
| `nothere.kc: no such file (looked next to the importing file, …)` | an `import` that cannot be found — the same as `KC0604`, without the tag | fix the path or install the package |

---

## <a id="silent"></a>Silent mistakes: no error, still wrong

<p align="center"><img src="docs/assets/error/silent.svg" alt="Mistakes the compiler does not catch" width="900"></p>

<img src="docs/assets/error/icon-skull.svg" width="48" align="left" alt="">

The compiler cannot catch everything. These compile cleanly and go wrong at run time, so they are worth knowing by name.

**Running off the end of a function.** Only `return;` in the wrong place is checked.

```kc
fn sign(x: int) -> int { if (x > 0) { return 1; } }     // no return when x <= 0
```

The function returns whatever happens to be in the result register. **Fix:** end every path with `return value;` (this is what `KC0403`'s help text asks for, but it is not enforced for fall-through).

**Arithmetic on a string.** `a + "x"` and `x as string` compile, because a string is just a pointer (`*u8`). The result is pointer arithmetic or a number pretending to be an address, not concatenation. **Fix:** build text with an f-string: `f"{a}x"`.

**Comparing strings with `==`.** It compares addresses. Two identical literals may happen to share one address and look equal, but a string built at run time will not. **Fix:** `strcmp(a, b) == 0`.

**Array bounds.** `a[i]` is not checked. An index far outside the array can read unrelated memory or crash. **Fix:** compare `i` with `len(a)` yourself.

**Duplicate `case` labels.** `case 1: … case 1: …` compiles; the first one wins and the second is never reached.

**Null pointers.** Nothing stops `*p` when `p` is `null`; see [Runtime](#runtime).

Use warnings to catch the cheap ones early: `kcs check -Wextra -Werror`.

---

## <a id="command-line"></a>KD00xx — command-line errors

| Code | Message | Why | Fix |
|------|---------|-----|-----|
| `KD0001` | `unrecognized command-line option '--releas'; did you mean '--release'?` | options are matched exactly | use the suggestion; `kcs --help` lists them |
| `KD0002` | `no input files [KD0002]` | `kcs -o prog` with no source, and no `kcs.toml` found | name a `.kc` file, or run inside a project (`kcs init` creates one) |
| `KD0003` | `missing argument after '-o'` | an option that needs a value was last | `-o out`, `-I dir`, `--base 0x1000` |
| `KD0004` | `x.o: linking is not supported …` | an object file was given as input | kcs writes finished binaries itself; pass all the `.kc` files together |
| `KD0005` | `unknown target 'bogus' (use linux, windows, macos, flat, riscv32, …)` | misspelled `--target`, or `target = ` in `kcs.toml` | `kcs targets` lists the names |

Exit status for command-line misuse is `1` for option errors and `2` for usage errors in commands such as `kcs use` and `kcs get` (see [CLI.md](CLI.md)).

---

## <a id="project"></a>Project-file and package errors

### `kcs.toml`

| What you see | Why | Fix |
|--------------|-----|-----|
| `warning: unknown key 'package.entri' in the project file [-Wproject]` + `did you mean the key 'package.entry'?` | a misspelled key; it is ignored | fix the spelling |
| `expected ']' after the section name in the project file [KC0105]` | broken TOML syntax | close the bracket |
| `src/nope.kc:1:1: error: cannot read file [KC0604]` | `entry = "src/nope.kc"` does not exist | fix `entry`, or create the file |
| `unknown target 'mars' [KD0005]` | bad `target` | see `kcs targets` |
| `kcs: error: .: there is no kcs.toml here` (exit 2) | a package command outside a project | `kcs init`, or `cd` into the project |

A value of the wrong type (for example `version = 1` instead of `"1"`) is **accepted silently** and shows up as `v1`; always quote versions. Every key is in [kcs.toml.md](kcs.toml.md).

### Publishing

<img src="docs/assets/error/icon-flag.svg" width="48" align="left" alt="">

| Message | Fix |
|---------|-----|
| `[package] name is missing or not valid (a-z, 0-9, '_' and '-')` | rename (`"Bad Name"` is invalid) |
| `[package] license is missing: a published package needs a license` | add `license = "MIT"` |
| `the git working tree has uncommitted changes: commit them first …` | `git commit` before `kcs publish` |
| `this directory is not inside a git repository: a package is published as a git tag` | `git init` and commit |
| `the dependency 'x' is a path dependency: a published package can only depend on git or registry packages` | replace the `path` dependency |
| `already in the registry (versions are immutable: bump the version)` | publish a new version number |

More in [PACKAGE-PUBLISH.md](PACKAGE-PUBLISH.md).

### Installing and locking

<p align="center"><img src="docs/assets/error/icon-lock.svg" width="56" alt=""></p>

| Message | Why | Fix |
|---------|-----|-----|
| `'nosuch' would come from the registry, but none is configured: set KCS_REGISTRY or [registry] url` | a bare name needs a registry | set one, or use a git URL |
| `cannot fetch /no/such/repo at version 1.0.0 (is there a tag v<version> or <version>, and is the URL reachable?)` | wrong URL, missing tag, or no network | check the URL and that tag `v1.0.0` exists |
| `the registry has no version '9.9.9' of greetlib (or all of them are yanked)` | version missing or yanked | choose another version |
| `version 1.0.0 of greetlib was yanked from the registry; choose another version` | the author withdrew it | pick a newer one (a stray entry may be left in `kcs.toml` — delete it) |
| `the files of … differ from the hash pinned in kcs.lock` (shows `pinned:` and `found:`) | a tag was moved or the cache is corrupt; kcs **refuses** the new code | restore the tag, or delete the cached copy and run `kcs fetch`; for a deliberate new release, publish a new version and `kcs update` |
| `MISMATCH … (the cached copy is corrupt: delete it and run kcs fetch)` from `kcs verify` | the stored files changed | delete the cached copy and `kcs fetch` |
| `… is not in the cache or in vendor/ and KCS_OFFLINE is set` | offline and not downloaded yet | unset `KCS_OFFLINE`, or `kcs fetch` once while online |
| `the package 'nosuch' is not installed` / `nosuch has no installed version 1.0.0` | `uninstall` or `use` of something not installed | `kcs list` |

---

## <a id="warnings"></a>Warnings

A warning does not stop the build, but it usually points at a real mistake.

```text
w.kc:2:24: warning: unused variable 'u' [-Wunused-variable]
```

| Flag | Warns about |
|------|-------------|
| `-Wunused-variable` · `-Wunused-function` | declared but never used (part of `-Wall`) |
| `-Wunused-parameter` | unused parameter (`-Wextra`) |
| `-Wshadow` | a declaration hides another variable |
| `-Wproject` | unknown key in `kcs.toml` (always on) |

`-Wall` and `-Wextra` turn groups on, `-Wno-<name>` turns one off, `-w` silences everything and `-Werror` makes warnings errors — nothing is written, and the message changes to `error: … [-Werror=unused-variable]`. Using `-Werror` in CI keeps the code clean.

---

## <a id="result"></a>Result, `?` and checked arithmetic (kcs 2.10)

Not every failure is a crash. A function that can fail returns `Result<T, E>`: `Ok(value)` or `Err(error)`. The `?` operator unwraps an `Ok` or returns the `Err` from the current function at once. Ordinary arithmetic wraps around; when overflow must be noticed use `checked_add`, `checked_sub`, `checked_mul` (they return `false` on overflow) or the explicit `wrapping_*` versions.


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

| Method | Meaning |
|---|---|
| `r.is_ok()` · `r.is_err()` | which case |
| `r.unwrap()` | the value, or stops with an assertion failure if it is an `Err` |
| `r.expect("msg")` | like `unwrap` with your message |
| `r.unwrap_or(d)` | the value, or `d` for an `Err` |
| `r.value` · `r.error` | the fields |
| `match (r) { Ok(v) => .., Err(e) => .. }` | both cases, checked for completeness ([PATTERNS.md](PATTERNS.md#exhaustive)) |

`?` works only in a function that itself returns a `Result` with the same error type.

**`--check` builds** turn the *bugs* into traps instead: `kcs --check` (or `--check-overflow`, `--check-bounds`, `--check-div`) prints `file:line: integer overflow` / `array index out of bounds (length N)` / `division by zero` and exits with status **101**; x86-64 targets only. Details: [TOOLS.md](TOOLS.md#check-checked-arithmetic).

**Errors inside tasks.** `try`/`catch` is per task, so a task can `await` inside `try` and a `throw` reaches the `catch` of the task that threw ([ASYNC.md](ASYNC.md#select)).

---

## <a id="runtime"></a>Run-time failures

<p align="center"><img src="docs/assets/error/runtime.svg" alt="Runtime exit statuses" width="900"></p>

The program compiled, then stopped. The **exit status** tells you why (`echo $?`; `kcs run` returns the program's own status).

### `assertion failed` — exit 65

```kc
fn main() -> int { assert(1 == 2, "one is not two"); return 0; }
```
```text
n3.kc:1: assertion failed: one is not two
```

`assert(cond)` / `assert(cond, "message")` ends the program when the condition is false. Inside `kcs test` the failure is shown with the line:

```text
test tests/a.kc ... FAILED (exit 65)
    | tests/a.kc:1: assertion failed: bad math
test tests/b.kc ... FAILED (exit 3)
test tests/c.kc ... FAILED (compile error)
```

**Fix:** the message names the file and line. A test that simply `return 3;` fails with exit 3; a compile error counts as a failure too.

### `uncaught exception` — exit 70

```kc
fn main() -> int { throw "boom"; return 0; }
```

**Why:** a `throw` with no `try`/`catch` around it. **Fix:** wrap the call in `try { … } catch (e) { … }`, or avoid throwing.

### `double free` — exit 70

```kc
fn main() -> int { var p = alloc(8); free(p); free(p); return 0; }
```

**Why:** the same block was freed twice. **Fix:** free once; set the pointer to `null` after freeing it (freeing `null` is harmless).

### Segmentation fault — exit 139

```kc
fn main() -> int { var p: *int = null; return *p; }
```
```text
Segmentation fault        (exit status 139 = 128 + SIGSEGV 11)
```

**Why:** the program touched memory it does not own. The usual causes are a null pointer, a pointer to freed memory or to a local that is gone, an index far outside an array (`a[1000000]`), and **endless recursion** (the stack runs out).
**Fix:** find the exact line with a debugger. Build with `-g`:

```text
$ kcs -g g1.kc -o g1
$ gdb -batch -ex run -ex bt ./g1
Program received signal SIGSEGV, Segmentation fault.
0x0000000000400163 in deref ()
#0  0x0000000000400163 in deref ()
#1  0x000000000040013d in main ()
```

The backtrace shows `deref` called from `main`. Check the pointer there; see [POINTER.md](POINTER.md).

### Arithmetic fault — exit 136

```kc
fn main() -> int { var a = 10; var b = 0; return a / b; }     // also  a % b
```
```text
Floating point exception   (exit status 136 = 128 + SIGFPE 8)
```

**Why:** integer division or remainder by zero (despite the name, it is the integer unit). **Fix:** test the divisor first: `if (b == 0) { … }`.

### Other exit statuses

`return n;` from `main` is the exit status, and only the low 8 bits survive: `return 300;` exits with `44`. Exit `0` is success.

---

## Debugging toolbox

| Need | Command |
|------|---------|
| fast syntax and type check | `kcs check` / `kcs watch check` |
| meaning of a code | `kcs explain KC0201` |
| all codes | `kcs explain` |
| stop at any warning | `kcs check -Wextra -Werror` |
| a backtrace after a crash | `kcs -g f.kc -o f` then `gdb -batch -ex run -ex bt ./f` |
| disassemble | `kcs -g f.kc -o f` then `objdump -d f` |
| what did the optimizer do | `kcs -O1 -fo1-report f.kc` |
| bypass the cache | `kcs run --no-cache` |
| an optimizer bug? | compare with `-O0`: if the result differs, report it |
| is my install healthy | `kcs doctor` |

---

## <a id="cheat-sheet"></a>Cheat sheet

| You see | Most likely cause | Quick fix |
|---------|-------------------|-----------|
| `expected ';'` / `')'` / `']'` (`KC0105`) | a missing closing token **before** the caret | add it |
| `expected a name` (`KC0102`) | a bad identifier, or a broken parameter list | rename; check `fn name(` |
| `unexpected end of file` (`KC0106`) | an unclosed `{` | close it |
| `undefined name` (`KC0201`) | typo, or out of scope | declare / import / fix spelling |
| `undefined function` (`KC0202`) | typo, missing import, or calling a variable | declare / import |
| `no such field` / `no such method` | typo, or no `impl` | check the struct and `impl` |
| `name defined twice` (`KC0205`) | duplicate (also across imports) | rename one |
| `cannot convert A to B` (`KC0302`) | wrong type | use the right type or `as` |
| `invalid operands` (`KC0301`) | unsupported operator for the types | convert with `as` |
| `struct values are not supported here` | a whole struct as an operand | use fields or a pointer |
| `wrong number of arguments` (`KC0401`) | arity mismatch | match the declaration |
| `an executable needs a fn main` (`KC0601`) | no `main` | add one, or `-shared` / `-c` |
| `imports (extern fn) need …` (`KC0602`) | `extern fn` in a static executable | use built-ins or `syscall` |
| `no such file` / `cannot read file` | wrong path or missing package | check `kcs paths` |
| `a global initializer must be a constant` (`KC0901`) | a call in a global | assign in `main` |
| exit 139 | null / bad pointer, bad index, endless recursion | `-g` + `gdb` |
| exit 136 | divide by zero | check the divisor (or build with `--check`: exit 101 and a message) |
| exit 65 | failed `assert` | read the message |
| a function "returns garbage" | no `return` on some path | return on every path |
| a string comparison is always false | `==` compares addresses | `strcmp` |

See also: **[TOOLS.md](TOOLS.md)** · **[PATTERNS.md](PATTERNS.md)** · **[CLI.md](CLI.md)** · **[GRAMMAR.md](GRAMMAR.md)** · **[POINTER.md](POINTER.md)** · **[STRUCT.md](STRUCT.md)** · **[FUNCTION.md](FUNCTION.md)** · **[kcs.toml.md](kcs.toml.md)**
