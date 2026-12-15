# 5. Modules and packages

## import

A file is a module. Three forms:

```kc
import "geometry.kc";                          // every name of the file is global
import "geometry.kc" as g;                     // reach names as g.Point, g.area(), g.PI, g.Shape.Box
import { area, Point as P } from "geometry.kc"; // only these names, optionally renamed
```

Rules:

* **One file, one module instance**, whatever it is called: importing it as `a` and as `b` (even from different files) shares its types and variables.
* An alias is private to the file that writes it. Two files can use the same alias for different modules.
* Through an alias you reach functions, `var`/`const`, types (`var v: g.Point`), enums (`g.Shape.Box`, also in `switch`/`match`), methods (`v.len()`), static methods (`g.Point.new()`), struct literals (`g.Point { x: 1 }`), generic functions and generic structs (`g.Pair<int>.make(1, 2)`), `typedef`s and `static` locals.
* A selective import of a name the file does not declare is an error (`'f.kc' does not declare 'x'`). Names a module imports itself are not re-exported.
* Plain `import "f.kc";` and `import "f.kc" as x;` in the same program give two independent copies.
* Importing the same file twice plainly is harmless.

A tiny example (two files):

```kc
// geometry.kc
const PI_TIMES_1000 = 3141;
struct Point { x: int, y: int }
impl Point {
    fn new(x: int, y: int) -> Point { return Point { x: x, y: y }; }
    fn manhattan(self) -> int { return self->x + self->y; }
}
```
```kc
// main.kc
import "geometry.kc" as g;
fn main() -> int {
    var p = g.Point.new(3, 4);
    return p.manhattan() == 7 && g.PI_TIMES_1000 == 3141 ? 0 : 1;
}
```

## Where imports are found

In order: next to the importing file, the `-I` directories (`[build] include`), `KCS_PATH`, installed packages, the standard library (`lib/` next to the compiler, `<prefix>/share/kcs/lib`, or `KCS_LIB`). `import "i2c/i2c.kc"` names a file inside the package `i2c`; `import "i2c.kc"` names the package's file with the package's own name.

Library files that are embedded in the compiler (`async.kc`, `result.kc`, `chan.kc`, the TLS stack) are loaded automatically when a program uses the words that need them; you do not import them.

## Projects and kcs.toml

```
$ kcs new app          # or kcs init in an existing directory
```

```toml
[package]
name    = "app"
version = "0.3.1"
entry   = "src/main.kc"
license = "MIT"

[build]
include  = ["lib"]
warnings = ["all"]

[profile.debug]
opt = 0
symbols = true
flags = ["--check"]

[dependencies]
hal  = "github.com/you/kc-hal@1.2.0"       # git tag v1.2.0 or 1.2.0
i2c  = "^1.0"                               # a registry package, semver range
dev  = { path = "../dev" }                  # a local directory

[dev-dependencies]
testkit = "~0.4"
```

`kcs help project` prints every key.

## Version requirements (semver)

| Written | Means |
|---|---|
| `1.2.3` | exactly that version |
| `^1.2` | `>=1.2.0, <2.0.0` |
| `~1.4` | `>=1.4.0, <1.5.0` |
| `>=1.0, <2` | both conditions |
| `1.x` | any 1.y.z |
| `*` | any |

The highest non-yanked version that satisfies every requirement is chosen and **pinned** in `kcs.lock` together with the commit and a SHA-256 of the package files. Later builds follow the lock, so a moved tag or a tampered copy is refused. A pre-release (`1.3.0-beta`) only matches a requirement that names one.

## Dependency commands

| Command | Does |
|---|---|
| `kcs add repo@ver` / `name[@ver]` / `--path dir` (`--dev`) | add a dependency |
| `kcs remove name` | remove one |
| `kcs update [name]` | re-resolve to the newest matching version |
| `kcs fetch [--locked]` | download what the lock names; `--locked` fails if the lock would change |
| `kcs vendor` | copy every dependency into `vendor/` for offline builds |
| `kcs verify` | re-hash the cache and `vendor/` against the lock |
| `kcs tree` | show the dependency tree |
| `kcs patch name dir` (`--remove`) | replace a dependency with a local directory for this project only |
| `kcs install [dir]`, `uninstall`, `use name@ver`, `list`, `paths` | the global package store `~/.kcs/packages/<name>/<version>/` |
| `kcs publish`, `search`, `yank` | the registry workflow |

Sources, first match: `[patch]`, `vendor/`, the cache `~/.kcs/src`, the network. `KCS_OFFLINE=1` never touches the network; `KCS_LOCKED=1` fails if the lock would change. `KCS_REGISTRY` or `[registry] url` selects a registry; it is a directory, web server or git repository with `index/<name>` files.

## Documentation comments and `kcs doc`

A `///` comment before a declaration documents it; `//!` comments describe the file.

```kc
/// Distance between two points, measured along the axes.
fn manhattan(a: Point, b: Point) -> int { ... }
```

```
$ kcs doc src/*.kc -o API.md           # Markdown (files or directories; none means the project's sources)
$ kcs doc src/*.kc --html -o api.html  # a self-contained web page
$ kcs doc --private                    # also list `static` items
```

The output lists functions, structs, enums, constants and aliases with their signatures and comments.

## Publishing

`kcs publish` checks the package (name, version, license, no path dependencies, no `[patch]`, a clean git tree), tags `v<version>`, hashes a fresh checkout and appends an index line to the registry. Versions are immutable; `kcs yank name@ver` hides one from new projects while existing locks keep working.
