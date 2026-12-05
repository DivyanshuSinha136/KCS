# KingCobra examples (for `kcs`, the self-hosted KCC)

Twenty small programs, each written for the native core that `kcs` compiles. They were all built and run with `bin/kcs` 2.1.0 on Linux x86-64 (the Windows and bare-metal ones were built only, not executed).

```
kcs 01_hello.kc -o hello && ./hello        # most examples
sh run_all.sh                              # build + run everything (KCS=path/to/kcs if kcs isn't on PATH)
```

| file | shows |
|---|---|
| `01_hello` | `print`/`println`, f-strings, `{{ }}` escapes |
| `02_fizzbuzz` | `for (i in a..b)`, `if / else if` |
| `03_fibonacci` | recursion, `u64`, `do/while` |
| `04_structs_methods` | structs by value, `impl` blocks, `self` as pointer, methods on `int` |
| `05_enums_match` | `enum`, `match` expressions, `switch` with fall-through |
| `06_generics` | `fn max<T>`, inferred type arguments, generic swap/reverse |
| `07_defer_try` | `defer`, `try / catch / throw`, `break` inside `try` |
| `08_function_pointers` | `fn(int, int) -> int`, lambdas, dispatch table, map/fold |
| `09_arrays_pointers` | arrays, `for (i, x in a)`, pointer arithmetic, sort, binary search |
| `10_strings` | `*u8` strings, helpers, `ord/chr/int/float/str` |
| `11_heap_linked_list` | `alloc/free/realloc`, linked list, growable vector |
| `12_macros_preprocessor` | `#define`, `#x`, `##`, variadics, `#if`, `-D` |
| `13_floats` | IEEE doubles, Newton, integration, NaN |
| `14_primes_sieve` | globals, sieve, gcd, modular exponentiation |
| `15_goto_labels` | `goto`, labeled loops, `static` locals, `??`, `unsafe` |
| `16_namespaces` (+ `modules/mathx.kc`) | `import "..." as m;` |
| `17_syscalls_freestanding` | raw `syscall`, intrinsics, `-ffreestanding` |
| `18_shared_library` (+ `18_use_library.c`) | `-c`, `-shared`, `.dll`, called from C |
| `19_bare_metal_kernel` | `--target=flat`, `outb`, `hlt`, VGA text |
| `20_windows_hello` | `extern fn ... from "msvcrt.dll"`, `--target=windows` |

## Things these examples taught (kcs quirks worth knowing)

- `print(...)` ends the line just like `println(...)`; to show several values on one line, put them in one call or an array.
- Enum members such as `Op.Div` can't be passed straight to `println`; assign to an `int` first.
- `for (x in array)` needs integer/bool/float/pointer elements; loop over indices for arrays of structs.
- `kcs` has no string concatenation operator: use f-strings or write into a `u8[N]` buffer.
- `throw` carries an `int` or pointer and doesn't run pending `defer`s while unwinding.
