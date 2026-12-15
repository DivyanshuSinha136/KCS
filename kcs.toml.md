<p align="center">
  <img src="docs/assets/kcstoml/hero.svg" alt="kcs.toml, the KingCobra project file" width="900">
</p>

<p align="center">
  <a href="README.md">README</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="GRAMMAR.md">Grammar</a> ·
  <a href="FUNCTION.md">Functions</a> ·
  <a href="docs/REFERENCE.md">Reference</a> ·
  <a href="#package">[package]</a> ·
  <a href="#build">[build]</a> ·
  <a href="#profiles">Profiles</a> ·
  <a href="#dependencies">Dependencies</a> ·
  <a href="#publishing">Publishing</a> ·
  <a href="#environment">Environment</a> ·
  <a href="#troubleshooting">Troubleshooting</a>
</p>

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

`kcs.toml` is the **project file** of a KingCobra program or library. It says what the project is called, which file starts it, how it is compiled, which packages it needs, and what to run as tests.
With one next to your sources, `kcs build`, `kcs run`, `kcs check`, `kcs test` and `kcs watch` need no other arguments.
This page describes every key as `kcs` **2.10.2** reads it (first written against 2.6.0; semver ranges were added in 2.10) (`src/cli.kc`, `src/dep.kc`, `src/depcmd.kc`); the examples were built and run with the real compiler.

<p align="center"><img src="docs/assets/kcstoml/anatomy.svg" alt="The eight sections of kcs.toml: package, build, profile.debug, profile.release, test, dependencies, patch, registry" width="900"></p>

<table>
<tr>
<td width="64"><img src="docs/assets/kcstoml/icon-file.svg" width="56" alt=""></td>
<td><b>Everything is optional.</b> A project with no <code>kcs.toml</code> still builds with <code>kcs file.kc</code>. A <code>kcs.toml</code> with no keys at all builds <code>src/main.kc</code> (or <code>main.kc</code>) as a debug executable.</td>
</tr>
</table>

## Contents

1. [Quick start](#quick-start)
2. [How the file is found and read](#syntax)
3. [`[package]`](#package) · [`[build]`](#build) · [`[profile.*]`](#profiles) · [`[test]`](#test)
4. [From keys to compiler options](#flags)
5. [`[dependencies]`, `[dev-dependencies]`, `[patch]`, `[registry]`](#dependencies)
6. [`kcs.lock`, `vendor/` and reproducible builds](#lock)
7. [Publishing a package](#publishing)
8. [Environment variables](#environment)
9. [Recipes](#recipes)
10. [Troubleshooting](#troubleshooting)
11. [Key reference](#key-reference)

<a id="quick-start"></a>
## <img src="docs/assets/kcstoml/icon-file.svg" width="34" align="top" alt=""> Quick start

```bash
kcs new hello          # creates hello/ with kcs.toml, src/main.kc and tests/
cd hello
kcs run                # build (debug) and run
kcs build --release    # optimized build  ->  build/release/hello
kcs test               # run tests/*.kc
```

`kcs init` does the same inside an existing directory. The file it writes is a complete, commented starting point:

```toml
# kcs project file -- `kcs help project` lists every key
[package]
name = "hello"
version = "0.1.0"
entry = "src/main.kc"
kind = "exe"          # exe | shared | object | flat
# target = "linux"    # see `kcs targets`

[build]
warnings = ["all"]
# include = ["lib"]
# define = ["DEBUG=1"]

[profile.debug]
opt = 0
symbols = true

[profile.release]
opt = 1
symbols = false
```

<a id="syntax"></a>
## <img src="docs/assets/kcstoml/icon-file.svg" width="34" align="top" alt=""> How the file is found and read

* **Where.** `kcs` looks for `kcs.toml` in the current directory and then in up to **eight parent directories**, so you can run it from any sub-folder. The directory that holds the file is the **project root**; every relative path in the file (entry, `include`, `out-dir`, `tests`, `path = "…"`) is relative to it.
* **Which TOML.** `kcs` reads a small, strict subset of TOML — enough for project files, nothing more:

| Supported | Example |
|---|---|
| Comments | `# anything to the end of the line` |
| Sections | `[package]`, `[profile.release]`, `[dependencies.hal]` |
| Strings | `"double"` or `'single'`; escapes `\n` `\t` and `\x` (the character itself) |
| Bare values | `true`, `false`, `2`, `0.1.0` — read as text; booleans are `true`, `yes` or `1` |
| Arrays | `["a", "b"]`, may span several lines and contain comments |
| Inline tables | `{ path = "../x", version = "1" }` — on **one line**, scalar values only |
| Quoted keys | `"github.com/you/repo" = "…"` (needed for [patch] keys with slashes) |

* **Dotted keys** work: `package.name = "x"` at the top of the file means the same as `name = "x"` under `[package]` (inside a section the parts are joined, so `foo.bar` under `[build]` is the key `build.foo.bar`).
* **Not supported:** nested arrays and tables inside arrays, multi-line strings (`"""`), multi-line inline tables, dates, and arrays of tables (`[[x]]`).
* **Duplicates.** If a key appears twice, the **last one wins**. A file may hold at most **512** key/value entries.
* **Typos are caught.** An unknown key is a warning (`-Wproject`), with a suggestion, not an error:

```text
kcs.toml:3:1: warning: unknown key 'package.verion' in the project file [-Wproject]
   3 | verion="1"
     | ^
     = help: did you mean the key 'package.version'?
```

<a id="package"></a>
## <img src="docs/assets/kcstoml/icon-package.svg" width="34" align="top" alt=""> `[package]`

What the project **is**.

| Key | Type | Default | Meaning |
|---|---|---|---|
| `name` | string | the entry file's name | Name of the output file and of the package. For a published package: `a-z`, `0-9`, `_`, `-`, at most 64 characters, not starting with `-`. |
| `version` | string | `"0.0.0"` | Shown in progress lines (`Compiling demo v0.3.0`) and used by packages. Letters, digits, `. + - _`, at most 64 characters, not starting with `.` and without `..`. |
| `entry` | string | `src/main.kc`, then `main.kc` | The main source file. |
| `sources` | array | — | Several files that form **one program** (used instead of `entry`). |
| `kind` | string | `"exe"` | `exe`, `shared`, `object` or `flat` — see below. |
| `target` | string | the host | Any `--target` value; list them with `kcs targets` (`linux`, `windows`, `macos`, `riscv64`, `aarch64`, …). |
| `description` | string | — | Free text; shown by registries. |
| `authors` | array | — | Free text. |
| `license` | string | — | An SPDX name such as `"MIT"`. **Required to publish.** |
| `repository` | string | — | Where the package lives, e.g. `"github.com/you/kc-hal"`. Required by a directory registry when you publish. |

### `kind` — what the build produces

| `kind` | Passed to the compiler | Output file (`<out-dir>/<profile>/<name>…`) |
|---|---|---|
| `exe` | *(nothing)* | `name` — `name.exe` for a Windows target (or on a Windows host) |
| `shared` | `-shared` | `name.so` — `.dll` for Windows, `.dylib` for macOS |
| `object` | `-c` | `name.o` |
| `flat` | target `flat` | `name.bin`, a raw binary with no headers |

Any other value stops the build: `package.kind must be exe, shared, object or flat`.

> **`flat` needs an entry function.** A flat image has no loader, so the program must define the function the target starts with (`kmain` by default); otherwise the build says *"the flat target needs the entry function (default kmain)"*. `kind = "flat"` also makes `target` default to `flat`.

### `entry` versus `sources`

```toml
[package]
name = "tool"
entry = "src/main.kc"                 # one file; it imports the others

# or, a program made of several files compiled together:
# sources = ["src/main.kc", "src/io.kc", "src/parse.kc"]
```

If neither is given, `kcs` uses `src/main.kc`, then `main.kc`; if both are missing the build stops with *"the project file names no entry point and src/main.kc does not exist"*. A **library** (a package other people import) usually has an `entry` that is its public file, named like the package.

<a id="build"></a>
## <img src="docs/assets/kcstoml/icon-build.svg" width="34" align="top" alt=""> `[build]`

How the sources are **compiled**. These options apply to every profile.

| Key | Type | Default | Becomes | Meaning |
|---|---|---|---|---|
| `include` | array | — | `-I <root>/dir` | Directories searched by `import`. Relative to the project root. |
| `define` | array | — | `-DNAME=value` | Preprocessor macros (`"DEBUG=1"`, `"TRACE"`). See the [preprocessor](GRAMMAR.md#preprocessor). |
| `libs` | array | — | `-lname` | Shared libraries to link (shared-library targets only). |
| `warnings` | array | — | `-Wname` | Warning groups: `"all"`, `"shadow"`, … (`kcs help warnings`). |
| `werror` | bool | `false` | `-Werror` | Turn warnings into errors. |
| `opt` | `0` `1` `2` | by profile | `-On` | Optimization level for **both** profiles — see the note below. |
| `flags` | array | — | as written | Any other `kcs` option: `["-mfma", "-fno-gc-functions"]`. |
| `out-dir` | string | `"build"` | — | Where outputs and the build cache go. Must be **relative and inside the project**: an absolute path or one containing `..` is refused. |

> **`build.opt` beats the profile defaults.** The optimization level is the first of: `profile.<name>.opt`, then `build.opt`, then `0` (debug) / `1` (release). So `opt = 2` under `[build]` makes the *debug* build `-O2` too, unless `[profile.debug]` sets its own `opt`. Put per-profile levels in the profiles.

<a id="profiles"></a>
## <img src="docs/assets/kcstoml/icon-profile.svg" width="34" align="top" alt=""> `[profile.debug]` and `[profile.release]`

<p align="center"><img src="docs/assets/kcstoml/profiles.svg" alt="debug: -O0 and symbols into build/debug; release: -O1, no symbols into build/release" width="900"></p>

The **debug** profile is the default; `--release` selects **release**. Each profile has its own output directory (`build/debug/`, `build/release/`) and its own cache entries, so switching never rebuilds the other one.

| Key | Type | Debug default | Release default | Meaning |
|---|---|---|---|---|
| `opt` | `0` `1` `2` | `0` | `1` | Optimization level. `1` is the register-allocating optimizer. |
| `symbols` | bool | `true` | `false` | `true` adds `-g` (debug information). |
| `define` | array | — | — | Extra `-D` macros for this profile only. |
| `flags` | array | — | — | Extra compiler options for this profile only. |

```toml
[profile.debug]
opt = 0
symbols = true
define = ["TRACE"]          # `#ifdef TRACE` code is compiled only in debug builds

[profile.release]
opt = 1
symbols = false
flags = ["-fgc-report"]
```

There is no way to define new profile names: only `debug` and `release` exist.

<a id="test"></a>
## <img src="docs/assets/kcstoml/icon-test.svg" width="34" align="top" alt=""> `[test]`

```toml
[test]
dir = "tests"        # the default
```

`kcs test` builds and runs every `*.kc` program in `dir` (relative to the project root). A test **passes when its `main` returns `0`**. Packages listed under `[dev-dependencies]` are available to tests only.

```text
test tests/t1.kc ... ok (0.9 ms)

test result: ok. 1 passed; 0 failed; finished in 1.1 ms
```

> `test.filter` is an accepted key (so it does not trigger the unknown-key warning) but 2.6.0 does not read it. Select tests by file name with `kcs test` arguments instead.

<a id="flags"></a>
## <img src="docs/assets/kcstoml/icon-build.svg" width="34" align="top" alt=""> From keys to compiler options

<p align="center"><img src="docs/assets/kcstoml/flags.svg" alt="Each key of kcs.toml turns into one compiler option" width="900"></p>

`kcs build` does nothing magic: it turns the file into an ordinary command line and compiles. The options are added in this order, and **your own command-line options come after them**, so they can add to or override the file:

1. `-O<n>` and `-g` from the profile (and `build.opt`)
2. `--target=…` from `package.target`
3. `-shared` or `-c` from `package.kind`
4. `-I` from `build.include`, then `-D` from `build.define` and the profile's `define`
5. `-l` from `build.libs`, `-W` from `build.warnings`, `-Werror`
6. `build.flags`, then the profile's `flags`
7. the inputs (`sources`, or `entry`) and `-o <out-dir>/<profile>/<name><ext>`

The same options can always be given by hand — `kcs -O1 -Ilib -DDEBUG=1 src/main.kc -o app` — and `KCS_FLAGS` adds default options to every run. Compiling is **cached** per profile: the cache key covers the sources, their imports, the options and the compiler itself, so a repeat `kcs run` prints `Fresh … (cached)`. Use `--no-cache` or `kcs clean` to force a rebuild.

### A complete example

```toml
[package]
name        = "demo"
version     = "0.3.0"
description = "A demo"
authors     = ["Ada <ada@example.com>"]
license     = "MIT"
repository  = "github.com/you/demo"
entry       = "src/main.kc"
kind        = "exe"

[build]
include  = ["lib"]
define   = ["GREETING=7"]
warnings = ["all", "shadow"]
werror   = false
out-dir  = "out"

[profile.debug]
opt = 0
symbols = true
define = ["TRACE"]

[profile.release]
opt = 1
symbols = false

[test]
dir = "tests"
```

with `lib/util.kc` and `src/main.kc`:

```kc
// lib/util.kc
fn twice(x: int) -> int { return x * 2; }

// src/main.kc
import "util.kc";                // found through build.include = ["lib"]
fn main() -> int {
#ifdef TRACE
    println("trace on");
#endif
    println(twice(GREETING));    // GREETING comes from build.define
    return 0;
}
```

```text
$ kcs build
   Compiling demo v0.3.0 (debug) [x86_64-linux-gnu, -O0]
    Finished out/debug/demo (16.7 KB, 141 ms)
$ kcs run
trace on
14
$ kcs build --release
   Compiling demo v0.3.0 (release) [x86_64-linux-gnu, -O1]
    Finished out/release/demo (8.0 KB, 122 ms)
$ kcs run --release
14
```

The debug build prints `trace on` (the `TRACE` macro) and is bigger; the release build is smaller and silent. Output is under `out/` because of `out-dir`.

<a id="dependencies"></a>
## <img src="docs/assets/kcstoml/icon-link.svg" width="34" align="top" alt=""> Dependencies

<p align="center"><img src="docs/assets/kcstoml/sources.svg" alt="git, registry and path dependencies are pinned in kcs.lock and put on the import search path" width="900"></p>

`[dependencies]` lists the packages your project imports; `[dev-dependencies]` lists those only `kcs test` needs. The key is the **name you import by**; the value says where the package comes from.

```toml
[dependencies]
hal   = "github.com/you/kc-hal@1.2.0"      # git: tag v1.2.0 (or 1.2.0)
net   = "https://example.org/x/kc-net.git@2.0.1"   # any git URL
i2c   = "1.0.0"                            # registry package, same name as the key
bus   = "i2c@1.0.0"                        # registry package under another name
dev   = { path = "../dev" }                # a local directory (never published)

[dependencies.crypto]                      # the same information as a table
git     = "github.com/you/kc-crypto"
version = "0.4.0"

[dev-dependencies]
fixtures = { path = "../fixtures" }
```

### The four forms

| Form | Example | Where it comes from |
|---|---|---|
| **git** | `"github.com/you/kc-hal@1.2.0"` | A git repository at a **tag** (`v1.2.0` or `1.2.0`); a branch name or a 40-digit commit also works after the `@`. The host/path form and any full git URL are accepted. |
| **registry** | `"1.0.0"` or `"i2c@1.0.0"` | The registry given by `KCS_REGISTRY` or `[registry] url`. |
| **path** | `{ path = "../dev" }` | A local directory with a `kcs.toml`. Great while developing two projects together; **cannot be published**. |
| **table** | `[dependencies.x]` with `git`, `path`, `package` or `version` | The same, one key per line. |

If two requirements name the same repository, the **highest version wins**.

### Version requirements (semver ranges, kcs 2.10)

A version written after `@` (git) or on its own (registry) can be a **range** instead of one exact number:

| Written | Means |
|---|---|
| `1.2.3` | exactly that version |
| `^1.2` | `>=1.2.0, <2.0.0` |
| `~1.4` | `>=1.4.0, <1.5.0` |
| `>=1.0, <2` | both conditions |
| `1.x` | any `1.y.z` |
| `*` | any version |

```toml
[dependencies]
i2c = "^1.0"                               # registry package, any 1.x from 1.0.0 up
hal = "github.com/you/kc-hal@~1.2"         # git: the highest 1.2.z tag
```

`kcs` picks the **highest non-yanked version** that satisfies every requirement of the package and **pins it in `kcs.lock`** with its commit and SHA-256. Later builds follow the lock, not the range, until you run `kcs update`. A pre-release such as `1.3.0-beta` only matches a requirement that names a pre-release.

### Managing dependencies from the command line

`kcs` edits `kcs.toml` for you, keeping your comments and layout:

| Command | Effect |
|---|---|
| `kcs add <repo@ver \| name[@ver]> [--name n] [--dev]` | add a dependency (to `[dev-dependencies]` with `--dev`) |
| `kcs add --path <dir>` | add a local path dependency |
| `kcs remove <name>` | remove it |
| `kcs update [name]` | re-resolve one or all dependencies and rewrite `kcs.lock` |
| `kcs fetch [--locked]` | download everything the lock file lists; `--locked` fails if the lock would change |
| `kcs vendor` | copy all dependencies into `vendor/` |
| `kcs verify` | check that what is on disk still matches `kcs.lock` |
| `kcs tree` | print the dependency tree |
| `kcs patch <name\|repo> <dir>` / `--remove` | add or drop a `[patch]` entry |

```text
$ kcs tree
app v0.3.0
|-- greet v1.0.0  [vendor]
|-- local (local)  [path ../local]
`-- greet2 v1.0.0  [vendor]
```

The bracket tells you where each package is being read from: `[patch]`, `[vendor]`, the store (`~/.kcs/src`), or the network.

### `[patch]` — replace a dependency locally

```toml
[patch]
"github.com/you/kc-hal" = "../kc-hal"     # use my working copy instead
```

A `[patch]` entry replaces the dependency named (by key name **or** by repository) with a local directory, **for this project only**. It is the way to fix a bug in a dependency and test it before the fix is released. Remove it again with `kcs patch --remove <name>`. A package with `[patch]` entries cannot be published.

### `[registry]`

```toml
[registry]
url = "https://registry.example.org"       # or a local directory
```

A registry is a directory (or a URL serving that directory) with `index/<name>` files and `names.txt`. Each index line is `<version> <git repository> <commit> <package hash>`; a line starting `yanked <version>` hides a version from new projects. The environment variable `KCS_REGISTRY` **overrides** `url`. Downloads use the built-in HTTPS client (TLS 1.3, written in KingCobra); `KCS_CA_FILE` trusts a private CA and `KCS_USE_CURL=1` goes through `curl` (for proxies).

### Where `import` looks

A dependency's files become importable by its name. For `import "x.kc";` the search order is: next to the importing file, the `-I` directories (`build.include`), `KCS_PATH`, the installed packages (`~/.kcs/packages`), then the standard library. The sources of a **dependency** themselves are taken from the first match of: `[patch]`, `vendor/`, `~/.kcs/src`, the network.

```kc
import "hal/hal.kc";          // a file of the package hal
import "i2c.kc" as bus;       // the package's file named like the package; `as` avoids name clashes
```

<a id="lock"></a>
## <img src="docs/assets/kcstoml/icon-lock.svg" width="34" align="top" alt=""> `kcs.lock` and reproducible builds

The first time dependencies are resolved, `kcs` writes **`kcs.lock`** next to `kcs.toml`. **Commit it; never edit it.** Every line pins one package:

```text
# kcs.lock -- written by kcs; commit it, do not edit it.
# kind key version locator commit hash
git /tmp/greet 1.0.0 /tmp/greet c598a661e718350ac06fc1aaffbe5c10f50cfa6c sha256-382acd90b772e1a6…
```

The **commit** says which revision, the **hash** is the SHA-256 of the package's files. If a tag is moved or a server serves different bytes, the hash no longer matches and the build is **refused** — that is what makes a build reproducible and a supply-chain swap visible.

| You want | Do |
|---|---|
| Builds use exactly the lock | nothing; the build reads `kcs.lock` |
| Fail if the lock would change (CI) | `KCS_LOCKED=1 kcs build`, or `kcs fetch --locked` |
| Never touch the network | `KCS_OFFLINE=1` |
| Build from a source tree you ship | `kcs vendor`, commit `vendor/` |
| Change versions | edit `kcs.toml`, then `kcs update` |
| Check the files against the lock | `kcs verify` |

Commands that change dependencies (`add`, `remove`, `update`, `patch`, `fetch`) re-resolve the lock; a plain `build` only checks it.

<a id="publishing"></a>
## <img src="docs/assets/kcstoml/icon-publish.svg" width="34" align="top" alt=""> Publishing a package

<p align="center"><img src="docs/assets/kcstoml/publish.svg" alt="Eight checks kcs publish makes: name, version, license, no path dependencies, no patch entries, clean git tree, version tag, kcs.toml at the repository root" width="900"></p>

A package **is a git repository**: `kcs.toml` at its root, one tag per version. Anyone can install it straight from git with no registry:

```bash
kcs install https://github.com/DivyanshuSinha136/TarboCharger@1.0.0     # a tagged git repository
kcs add github.com/you/kc-hal@1.2.0                                    # or depend on it from a project
```

(Both go through the built-in TLS 1.3 client; the TarboCharger command above was run on real Windows and real Linux.)

A minimal publishable manifest:

```toml
[package]
name       = "kc-hal"
version    = "1.2.0"
license    = "MIT"
repository = "github.com/you/kc-hal"
entry      = "src/hal.kc"
```

`kcs publish [--push] [--registry <dir>]` then checks, in order:

1. `name` is valid and `version` is valid.
2. `license` is present.
3. No dependency is a `{ path = … }` one — a published package can only depend on git or registry packages.
4. There is no `[patch]` section.
5. The directory is inside a git repository, the working tree is **clean**, and there is at least one commit.
6. The tag `v<version>` is created (or already points at this commit; if it points elsewhere, bump `version`). `--push` also pushes the tag.
7. A fresh checkout of the tag contains `kcs.toml` at its **root**; its SHA-256 is computed.
8. For a directory registry: `repository` is set and the version is **not already listed** — published versions are immutable.

A remote (URL) registry cannot be written to; `kcs publish` prints the index line for you to add:

```text
1.2.0 github.com/you/kc-hal 3f9c0e…  sha256-ab12…
```

Other registry commands: `kcs search [term]`, `kcs yank name@version [--undo]` (hide a bad version without deleting it), `kcs hash <file|dir>`.

### Using a package that is installed

`kcs install` copies a package into the **store** `~/.kcs/packages` (Windows: `%LOCALAPPDATA%\kcs\packages`; `KCS_HOME` moves it), laid out as `<store>/<name>/<version>/`. Every version stays side by side; `kcs use name@version` picks the default, `kcs list` shows them (`*` marks the default) and `kcs paths` shows the import search order.

<a id="environment"></a>
## <img src="docs/assets/kcstoml/icon-env.svg" width="34" align="top" alt=""> Environment variables

| Variable | Effect |
|---|---|
| `KCS_FLAGS` | Extra default compiler options for every run. |
| `KCS_PATH` | Extra directories searched by `import`. |
| `KCS_HOME` | Moves the package store (default `~/.kcs`, Windows `%LOCALAPPDATA%\kcs`). |
| `KCS_LIB` | Where the standard library is found. |
| `KCS_REGISTRY` | The registry; overrides `[registry] url`. |
| `KCS_CA_FILE` | A PEM file of CA certificates to trust for HTTPS instead of the system roots. |
| `KCS_USE_CURL` | `1`: download with `curl` (useful behind proxies). |
| `KCS_OFFLINE` | `1`: never use the network. |
| `KCS_LOCKED` | `1`: fail if `kcs.lock` would change (`kcs fetch --locked` does the same for that command). |
| `NO_COLOR`, `TMPDIR`, `XDG_CACHE_HOME` | Colour, temporary files and the cache location. |

<a id="recipes"></a>
## <img src="docs/assets/kcstoml/icon-profile.svg" width="34" align="top" alt=""> Recipes

**A library other projects import**

```toml
[package]
name = "mathx"
version = "0.2.0"
license = "MIT"
repository = "github.com/you/mathx"
entry = "mathx.kc"         # the file users write: import "mathx.kc";

[test]
dir = "tests"
```

**A shared library (`.so` / `.dll` / `.dylib`)**

```toml
[package]
name = "plugin"
entry = "src/plugin.kc"
kind = "shared"
```

**Cross-compile to Windows from Linux**

```toml
[package]
name = "tool"
target = "windows"          # output: build/debug/tool.exe
```

**A bare-metal image**

```toml
[package]
name = "kernel"
entry = "src/boot.kc"
kind = "flat"               # build/debug/kernel.bin; the file must define kmain
```

**Strict CI build**

```toml
[build]
warnings = ["all", "shadow"]
werror = true
```

```bash
KCS_LOCKED=1 kcs build --release     # fails on any warning, or if kcs.lock would change
```

**Develop two projects together**

```toml
[dependencies]
core = "github.com/you/kc-core@1.4.0"

[patch]
"github.com/you/kc-core" = "../kc-core"      # test my local fix, this project only
```

**A tuned release**

```toml
[profile.release]
opt = 2
symbols = false
flags = ["-mfma"]
```

<a id="troubleshooting"></a>
## <img src="docs/assets/kcstoml/icon-warn.svg" width="34" align="top" alt=""> Troubleshooting

| Message | Cause and fix |
|---|---|
| `unknown key 'package.verion' … did you mean 'package.version'?` | A typo (a warning, `-Wproject`). The key is ignored until you fix it. |
| `expected 'key = value' in the project file` | A line that is neither a `[section]`, a comment nor `key = value` (for example a key with no `=`). |
| `unterminated '{' in the project file` | An inline table must be on **one line**. Use a `[dependencies.name]` table instead. |
| `unterminated string in the project file` | A missing closing quote; strings cannot span lines. |
| `package.kind must be exe, shared, object or flat, not 'x'` | Wrong `kind`. |
| `the project file names no entry point and src/main.kc does not exist` | Set `entry` or `sources`, or create `src/main.kc`. |
| `build.out-dir must be a relative path inside the project` | `out-dir` was absolute or contained `..`. |
| `the flat target needs the entry function (default kmain)` | `kind = "flat"` without a `kmain` function. |
| `util: no such file (looked next to the importing file, in the -I directories, …)` | The import is not on the search path: add the folder to `build.include`, or write the file extension (`import "util.kc";`). |
| `[package] license is missing` (publish) | Add `license = "MIT"` (or your license). |
| `… is a path dependency: a published package can only depend on git or registry packages` | Replace `{ path = … }` by a git or registry dependency before publishing. |
| `the git working tree has uncommitted changes` (publish) | Commit first, so the tag matches what you publish. |
| `the tag v1.2.0 exists but does not point at the current commit` | Bump `version` in `kcs.toml`; a released version never changes. |
| a hash mismatch against `kcs.lock` | The package content changed since it was locked. Investigate, then `kcs update <name>` if you trust the new content. |

When something is unclear, `kcs help project` and `kcs help dependencies` print the key tables from the compiler itself, and `kcs doctor` checks the installation.

<a id="key-reference"></a>
## Key reference

| Key | Type | Default | Section |
|---|---|---|---|
| `package.name` | string | entry file name | [package](#package) |
| `package.version` | string | `0.0.0` | [package](#package) |
| `package.entry` | string | `src/main.kc` → `main.kc` | [package](#package) |
| `package.sources` | array | — | [package](#package) |
| `package.kind` | `exe` `shared` `object` `flat` | `exe` | [package](#package) |
| `package.target` | string | host (`flat` for kind flat) | [package](#package) |
| `package.description` `authors` `license` `repository` | string / array | — | [package](#package) |
| `build.include` `define` `libs` `warnings` `flags` | array | — | [build](#build) |
| `build.werror` | bool | `false` | [build](#build) |
| `build.opt` | `0` `1` `2` | by profile | [build](#build) |
| `build.out-dir` | string | `build` | [build](#build) |
| `profile.debug.opt` `symbols` `define` `flags` | — | `0` / `true` | [profiles](#profiles) |
| `profile.release.opt` `symbols` `define` `flags` | — | `1` / `false` | [profiles](#profiles) |
| `test.dir` | string | `tests` | [test](#test) |
| `test.filter` | — | accepted, not read | [test](#test) |
| `dependencies.*` `dev-dependencies.*` | string / table | — | [dependencies](#dependencies) |
| `patch.*` | string | — | [dependencies](#dependencies) |
| `registry.url` | string | — | [dependencies](#dependencies) |

<p align="center"><img src="docs/assets/divider.svg" alt="" width="900"></p>

<p align="center"><sub>← <a href="README.md">README</a> · <a href="GRAMMAR.md">Grammar</a> · <a href="FUNCTION.md">Functions</a> · <a href="docs/REFERENCE.md">Reference</a></sub></p>
