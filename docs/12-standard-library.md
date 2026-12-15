# 12. Standard library

Two layers: the **built-in functions** (compiled into `kcs`, added to a program only when it calls one) and the **library modules** in `lib/` (imported by name, or loaded automatically when the language needs them).

## Built-in functions

Only the functions a program really uses are emitted (a `println("hi")` program is about 4 KB). Linux uses raw system calls, Windows `msvcrt.dll`/`kernel32.dll`, macOS BSD system calls. `-ffreestanding`, `-nostdlib`, `-fno-builtin` and `--target=flat` never add them. A function of your own with the same name replaces a built-in (`fn abs(x: int) -> int` wins); names starting with `__bi_` are private.

### Output and formatting

| Function | Notes |
|---|---|
| `print(a, b, ...)`, `println(...)` | arguments separated by a space; the **static type** picks the format: integers (`u64` unsigned), `bool`, floats (`%g`, six digits), `*u8`/`string` as text, pointers in hex, structs field by field, arrays |
| `str(x)` | any value as a new string |
| `f"x = {x}, {a + 1}"` | interpolation of any expression; `{{` `}}` for braces |
| `printf(fmt, ...)`, `sprintf`/`format`, `eprintf` | `%d %i %u %x %X %o %b %B %c %s %f %F %e %E %g %G %a %A %p %%`, flags `- + space # 0`, width, `.precision`, `*` |
| `puts putchar getchar fflush printn putnumb itoa` | `itoa(n[, base])` returns a new string; `putchar` writes bytes 128-255 raw, larger codes as UTF-8 |
| `input([prompt])` | a line from standard input (`null` at the end) |

### Values and types

| Function | Notes |
|---|---|
| `len(x)` | length of a fixed array (compile time) or a string; also `...rest` |
| `typeof(x)` | `int float bool string array pointer fn`, or the struct's name |
| `int(x)`, `float(x)` | from numbers (truncating) or strings (`int("42")`) |
| `abs min max clamp idiv sqrt ord chr` | generic; `idiv` is floor division; `ord`/`chr` are UTF-8 |
| `assert(c[, msg])`, `assert_eq(a, b[, msg])` | failure prints `file:line:` and ends with status 65 |
| `error(msg)` | an error value for `throw` |
| `exit(code)`, `abort()`, `clock()`, `time()`, `rand()`, `srand(seed)` | `rand` is xorshift64*: the same seed gives the same numbers |
| `checked_add/sub/mul`, `wrapping_add/sub/mul` | see [chapter 4](04-errors-and-safety.md) |

### Strings and characters

| Function | Notes |
|---|---|
| `strlen strcmp strncmp strcasecmp` | compare results are -1, 0, 1 |
| `strchr strrchr strstr` | return an **index** (-1 = not found); accept a character code or a one-character string |
| `strcat strdup` | return new strings |
| `atoi atol atof strtol strtod` | `strtol(s, base)` for bases 0 and 2..36 with C's saturation; `strtod`/`atof` are correctly rounded |
| `isalpha isdigit isalnum isspace isupper islower ispunct isxdigit iscntrl isprint isgraph toupper tolower` | ASCII; a one-character string is accepted where a code is |
| `char(s, i)`, `lchar(s, i, c)` | B-style byte access |

### Memory

`alloc free realloc memcpy memmove memset memcmp align_up align_down is_aligned free_deep is_freed mem_stats mem_quarantine mem_report`, plus `getvec(n)`, `rlsevec(v)`, `buffer(n)`, `buffer_from(s)`: [chapter 3](03-types-and-memory.md).

### Math

| Function | Notes |
|---|---|
| `floor ceil round trunc fabs fmod` | exact (`round`: halves away from zero) |
| `pow exp log log2 log10 sin cos tan asin acos atan atan2 cbrt hypot` | pure KingCobra, no libm; within 1 ulp of glibc on 51,000 random inputs |
| `M_PI`, `M_E` | constants |

### Arrays

| Function | Notes |
|---|---|
| `qsort(a, cmp)`, `qsort(ptr, n, cmp)` | stable merge sort on a fixed array or pointer + count |
| `bsearch(a, key, cmp)` | an index or -1; `cmp(key, element)` |
| `sum(a)`, `any(a, f)`, `all(a, f)`, `find(a, f)`, `find_index(a, f)`, `each(a, f)`, `reduce(a, f[, init])` | on fixed arrays (or pointer + count) |

### Constants

`EOF EXIT_SUCCESS EXIT_FAILURE RAND_MAX INT_MAX INT_MIN INT64_MAX INT64_MIN LLONG_MAX LLONG_MIN UINT32_MAX CHAR_BIT NULL M_PI M_E`.

### Not provided

KingCobra has fixed arrays and no built-in objects, so there are no dynamic arrays, maps or array/string *methods* (`map filter zip sorted keys values items has push range`, `a.map(f)`). Calling one is a compile error that says so. Write `alloc(n * sizeof(T)) as *T` for a growable buffer.

## Library modules (`lib/`)

| Module | Loaded | Content |
|---|---|---|
| `async.kc` | automatically, when a program uses `async`, `await`, `spawn`, `join`, `select`, `listen`, `connect`, `Mutex`, `Chan<`, ... | the task scheduler, sockets, DNS, TLS client glue, `Mutex`, `WaitGroup`, `Ticker`, UDP/IPv6, worker pool, async files |
| `chan.kc` | automatically, when `Chan<` appears | generic `Chan<T>` |
| `result.kc` | automatically, when `Result` appears | `Result<T, E>` |
| `rv.kc`, `mcu.kc` | `import "rv.kc";` with `-I lib` | RISC-V and microcontroller helpers |
| `x86.kc`, `hw.kc` | import | x86-64 kernel helpers (GDT/IDT, PIC, PIT, APIC, PCI, paging) and Linux hardware access without libc (sysfs, I2C, SPI, GPIO, serial, `/dev/mem`), see [chapter 9](09-systems-programming.md) |
| `hal.kc i2c.kc spi.kc uart.kc can.kc usb.kc` | import | peripheral drivers ([chapter 9](09-systems-programming.md)) |

Embedded modules live in the compiler itself, so a program built with only `kcs` and no `lib/` directory still works. To change one, edit it and run `sh contrib/embed-builtins.sh` then `sh bootstrap.sh`.

`kcs doc lib/ -o LIB.md` produces a reference of every documented function of the library.
