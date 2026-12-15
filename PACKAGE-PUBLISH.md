<p align="center">
  <img src="docs/assets/publish/hero.svg" alt="Publishing KingCobra packages" width="900">
</p>

<p align="center">
  <a href="README.md">README</a> ·
  <a href="kcs.toml.md">kcs.toml</a> ·
  <a href="STRUCT.md">Structures</a> ·
  <a href="#the-release-flow">Flow</a> ·
  <a href="#layout">Layout</a> ·
  <a href="#git-only">Git only</a> ·
  <a href="#registry">Registry</a> ·
  <a href="#consumers">Consumers</a> ·
  <a href="#yank">Yank</a> ·
  <a href="#ci">CI</a> ·
  <a href="#cheat-sheet">Cheat sheet</a>
</p>

<p align="center">
  <img src="docs/assets/publish/icon-box.svg" width="64" alt=""> <img src="docs/assets/publish/icon-tag.svg" width="64" alt=""> <img src="docs/assets/publish/icon-git.svg" width="64" alt=""> <img src="docs/assets/publish/icon-shield.svg" width="64" alt=""> <img src="docs/assets/publish/icon-registry.svg" width="64" alt=""> <img src="docs/assets/publish/icon-rocket.svg" width="64" alt="">
</p>

# Publishing KingCobra packages

A KingCobra package is **a git repository with a `kcs.toml` at its root and one tag per version**. That is the whole idea. There is no upload and no account: you push a tag, and anybody can install it from your git URL. A *registry* is optional; it only gives the package a short name.

Everything below was first run against the real `kcs` 2.6.0 compiler (the flow is unchanged in 2.10.2; semver ranges were added) with a throw-away package called `greetlib`. The finished package is in [`examples/package/`](examples/package/).

> **Tested:** the local flow (test, tag, directory registry, `add`, `install`, `yank`, `kcs.lock`) was run end to end. **Not tested:** pushing to GitHub and the release workflow in [CI](#ci) — they use the standard git and GitHub behaviour, but were not run against GitHub.

---

## The release flow

<p align="center"><img src="docs/assets/publish/flow.svg" alt="Release flow: test, version, commit, publish, push tag, registry, install" width="900"></p>

In commands:

```sh
kcs test                                   # 1  tests pass
$EDITOR kcs.toml                           # 2  bump  version = "1.2.0"
git add -A && git commit -m "greetlib 1.2.0"   # 3
kcs publish --push                         # 4+5  checks, tag v1.2.0, push the tag
```

Steps 6 and 7 are optional (a registry) and are on the consumer's side (install).

---

## <a id="layout"></a>1. Lay out the package

<p align="center"><img src="docs/assets/publish/tree.svg" alt="Package layout" width="900"></p>

```text
greetlib/
├── kcs.toml
├── greetlib.kc          # public file, named like the package
├── tests/greet.kc
├── README.md
├── LICENSE
└── .gitignore           # build/  vendor/
```

**Name the public file after the package and put it at the root.** `import "greetlib.kc"` only works when `greetlib.kc` is at the root of the package. If your code lives somewhere else, users must write the full path, e.g. `import "greetlib/src/greetlib.kc"`. A root file can simply `import` the rest, so the usual pattern is:

```kc
// greetlib.kc -- the public face; pulls in the internals
import "src/greet.kc";
import "src/counter.kc";
```

### The manifest

```toml
[package]
name        = "greetlib"                      # a-z 0-9 _ -
version     = "1.2.0"
description = "Greetings and a counter, as an example package"
license     = "MIT"                           # required to publish
repository  = "https://github.com/you/greetlib"   # required for a registry
entry       = "greetlib.kc"

[test]
dir = "tests"                                 # kcs test runs every *.kc here
```

Every key of the file is explained in **[kcs.toml.md](kcs.toml.md)**.

### The code

```kc
// greetlib.kc
struct Greeter { name: string, count: int }

impl Greeter {
    fn hello(self) -> string { self.count++; return f"Hello, {self.name}!"; }
    fn times(self) -> int { return self.count; }
}

fn shout(s: string) -> string { return f"{s}!!!"; }
fn clamp_add(a: int, b: int, limit: int) -> int { let s = a + b; return s > limit ? limit : s; }
```

### The tests

A test is a program whose `main` returns `0` on success and anything else on failure; `kcs test` runs each file in `tests/`.

```kc
// tests/greet.kc
import "../greetlib.kc";
fn main() -> int {
    var g = Greeter { name: "Ada" };
    if (strcmp(g.hello(), "Hello, Ada!") != 0) { return 1; }
    if (g.times() != 1) { return 2; }
    if (strcmp(shout("hi"), "hi!!!") != 0) { return 3; }
    if (clamp_add(5, 6, 10) != 10) { return 4; }
    return 0;
}
```

```text
$ kcs test
test tests/greet.kc ... ok (107 ms)

test result: ok. 1 passed; 0 failed; finished in 107 ms
```

> **Compare strings with `strcmp`.** A string is a `*u8`, so `==` and `!=` compare *addresses*. `if (a != "x")` is almost always true; the test above returns the wrong code if you write it that way. See [POINTER.md](POINTER.md).

Tests import with a relative path (`../greetlib.kc`) because they live in the package itself.

---

## 2. Choose the version

Use `MAJOR.MINOR.PATCH`:

| Change | Bump | Example |
|--------|------|---------|
| Bug fix, nothing visible changes | patch | `1.2.0` → `1.2.1` |
| New function or field, old code still builds | minor | `1.2.0` → `1.3.0` |
| Removed or changed a public name, signature or struct layout | major | `1.2.0` → `2.0.0` |

Changing the layout of a public `struct` (see [STRUCT.md](STRUCT.md)) is a **major** change, because code compiled against the old layout reads the fields at the old offsets.

<p align="center"><img src="docs/assets/publish/versions.svg" alt="Versions are immutable; a bad one is yanked" width="900"></p>

Consumers may depend on a **range** (`^1.2`, `~1.4`, `>=1.0, <2`; see [kcs.toml.md](kcs.toml.md#dependencies)), so follow the table above honestly: a breaking change that ships as a minor bump will reach every project that wrote `^1`. `kcs doc src/*.kc -o API.md` generates the API reference of your package from its `///` comments; put it in the repository.

A published version never changes. Each version maps to one tag and one commit, and the hash of its files is recorded by everyone who installs it. If you tag a mistake, publish the next number.

---

## 3. Run `kcs publish`

```sh
kcs publish [--push] [--registry <dir>]
```

<p align="center"><img src="docs/assets/publish/checks.svg" alt="The nine publish gates" width="900"></p>

`kcs publish` checks the package, creates the tag `v<version>` on the current commit (or accepts it if it already points at this commit), prints the package hash, and — with a registry — adds the index line.

```text
$ kcs publish
      Tagged v1.3.0 at 9882718c3a
     Checked greetlib v1.3.0 (sha256-9a2936e9…)
kcs: error: no registry: pass --registry <directory> or set KCS_REGISTRY / [registry] url
```

> **Exit code 1 without a registry is expected.** The tag is created and the checks pass; the last line only says there is nowhere to record the version. For a git-only package use plain `git tag` (below) or ignore that line.

| Option | Meaning |
|--------|---------|
| `--push` | also `git push` the new tag to `origin` |
| `--registry <dir>` | write to this directory registry (or `KCS_REGISTRY`, or `[registry] url`) |

`--push` fails clearly if `origin` is missing: *"cannot push the tag v1.2.0 … 'origin' does not appear to be a git repository"*. Add the remote first with `git remote add origin <url>`.

### What the checks refuse

| Check | Rule |
|-------|------|
| name | only `a-z`, `0-9`, `_`, `-` |
| version | must parse as a version |
| license | `license` is required |
| repository | `repository` is required when publishing to a registry |
| path dependencies | `dep = "../dir"` entries are refused (nobody else has your disk) |
| `[patch]` | refused; patches are for local development only |
| git | must be a git repository |
| tag | `v<version>` must not already point at another commit |
| registry | the version must not already be listed |

---

## <a id="git-only"></a>4. Route A: git only (no registry)

This is the simplest route and needs nothing but git.

```sh
git tag v1.2.0
git push origin v1.2.0        # or:  git push --tags
```

Users install by URL and version:

```sh
kcs install https://github.com/you/greetlib@1.2.0     # into ~/.kcs/packages
kcs add     github.com/you/greetlib@1.2.0             # into a project's kcs.toml
```

This is exactly how the KTLS-backed `kcs install https://github.com/DivyanshuSinha136/TarboCharger@1.0.0` works: kcs fetches the repository over HTTPS with its own TLS 1.3 implementation, checks out tag `v1.0.0` and stores the files.

The version after `@` is matched with the tag `v<version>`, so **always tag as `v` + the version in `kcs.toml`**.

---

## <a id="registry"></a>5. Route B: a registry

A registry maps a short name to repositories, versions, commits and hashes. It is a directory (or a web site serving the same files) with this shape:

```text
registry/
├── names.txt            # one package name per line
└── index/
    └── greetlib         # one line per version
```

An index line is:

```text
<version> <git repository> <commit> <package hash>
```

```text
1.0.0 github.com/you/greetlib f697edc284a3fe5b443dea0f3b048b3f567e7af3 sha256-f70ecb8f…
1.1.0 github.com/you/greetlib e22487067a5aa3cc6f049e86ab7446903a73c67a sha256-c043709d…
yanked 1.0.0
```

### A directory registry (you control it)

Keep it in a git repository so it has a history and others can send pull requests.

```sh
mkdir registry && cd registry && git init
cd ../greetlib
kcs publish --push --registry ../registry
cd ../registry && git add -A && git commit -m "greetlib 1.2.0" && git push
```

`kcs publish --registry` adds the name to `names.txt` and appends the index line. If the version is already listed it refuses:
*"already in the registry (versions are immutable: bump the version)"*.

### A remote registry (someone else's)

A registry that lives on a web server **cannot be written to by kcs**. `kcs publish` prints the index line instead; send it to the registry's owner (a pull request, usually).

```sh
KCS_REGISTRY=https://example.org/registry kcs publish
```

### Using a registry

```toml
# the consumer's kcs.toml
[registry]
url = "https://example.org/registry"    # or a local directory

[dependencies]
greetlib = "1.2"
```

or `KCS_REGISTRY=<url-or-dir>` in the environment. Then:

```sh
kcs search greet            # find packages in the registry
kcs add greetlib            # add the newest version
kcs add greetlib@1.1.0      # a specific version
kcs install greetlib        # global install by name
```

---

## <a id="consumers"></a>6. What your users see

<p align="center"><img src="docs/assets/publish/routes.svg" alt="Three ways to get a package, all pinned in kcs.lock" width="900"></p>

```sh
kcs new app && cd app
kcs add greetlib@1.1.0
```

```kc
// src/main.kc
import "greetlib.kc";
fn main() -> int {
    var g = Greeter { name: "world" };
    println(g.hello());
    println(shout("done"));
    return 0;
}
```

```text
$ kcs run
Hello, world!
done!!!
```

`kcs add` writes the dependency into `kcs.toml` and the exact commit and checksum into `kcs.lock`:

```text
# kcs.lock -- written by kcs; commit it, do not edit it.
reg greetlib 1.1.0 /…/greetlib e22487067a5aa3cc6f049e86ab7446903a73c67a sha256-c043709d…
```

If someone moves a tag or rewrites history so the files change, `kcs` sees a different hash and **refuses to build** instead of silently using different code.

Useful switches for consumers: `KCS_OFFLINE=1` (never touch the network), `KCS_LOCKED=1` (fail if `kcs.lock` would change), `kcs vendor` (copy dependencies into the project), `KCS_CA_FILE` and `KCS_USE_CURL=1` (TLS troubleshooting). All are described in [kcs.toml.md](kcs.toml.md).

Importing a *global* install needs no `kcs.toml`; kcs looks at the installed packages after your own files and `-I` paths and before the standard library:

```sh
kcs install https://github.com/you/greetlib@1.2.0
kcs list
```

---

## <a id="yank"></a>7. Yank a bad version

<p align="center"><img src="docs/assets/publish/icon-yank.svg" width="72" alt=""></p>

Never delete or retag a published version. Yank it:

```sh
kcs yank greetlib@1.0.0 --registry ../registry
kcs yank greetlib@1.0.0 --undo --registry ../registry
```

A yanked version is hidden from new projects (`kcs add greetlib@1.0.0` fails), but projects that already have it in `kcs.lock` keep building. Then publish `1.0.1`.

> **Quirk:** a failed `kcs add greetlib@1.0.0` (for example because the version is yanked) can leave a stray entry such as `old = "greetlib@1.0.0"` in the consumer's `kcs.toml`. Remove the line by hand or run `kcs remove`.

---

## 8. Check the package hash

```sh
kcs hash .              # sha256-… of the package, as kcs.lock and the index record it
kcs hash greetlib.kc    # plain SHA-256 of one file
```

Run it before and after a release if you want to confirm that a tag contains what you think it does.

---

## <a id="ci"></a>9. Release from GitHub Actions

> Not run against GitHub; written from the standard behaviour of `actions/checkout` and the action in this repository.

```yaml
# .github/workflows/release.yml
name: Release
on:
  push:
    tags: ["v*"]

jobs:
  test-and-release:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest, macos-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: OWNER/REPO@v1          # installs kcs for the runner's platform
      - run: kcs test
      - run: kcs publish             # tag already exists; checks the manifest
        shell: bash
        continue-on-error: true      # exit 1 only means "no registry"
```

Replace `OWNER/REPO` with the repository that hosts the setup action (see [README](README.md)). Because the tag already points at the commit, `kcs publish` accepts it and just runs the gates, so the workflow fails if the tag and `kcs.toml` disagree.

A useful extra gate: make sure the tag matches the manifest.

```sh
test "v$(sed -n 's/^version *= *"\(.*\)"/\1/p' kcs.toml)" = "$GITHUB_REF_NAME"
```

---

## 10. Troubleshooting

| Message / symptom | Cause and fix |
|-------------------|---------------|
| `already in the registry (versions are immutable: bump the version)` | that version is already published; bump `version` |
| `cannot push the tag … 'origin' does not appear to be a git repository` | `git remote add origin <url>`, then `kcs publish --push` |
| `no registry: pass --registry <directory> …` | you published without a registry; the tag was still made |
| `import "greetlib.kc"` not found | the public file is not at the package root; move it or import by path |
| `kcs add pkg@1.0.0` fails, `kcs.toml` has a stray `old = …` | the version is yanked or missing; delete the stray line |
| hash mismatch on build | the tag was moved or rewritten; restore it, or publish a new version and `kcs update` |
| a string test passes when it shouldn't | you used `==` on strings; use `strcmp` |

---

## <a id="cheat-sheet"></a>Cheat sheet

<p align="center"><img src="docs/assets/publish/icon-search.svg" width="56" alt=""> <img src="docs/assets/publish/icon-download.svg" width="56" alt=""> <img src="docs/assets/publish/icon-ci.svg" width="56" alt=""> <img src="docs/assets/publish/icon-warn.svg" width="56" alt=""></p>

```sh
# author
kcs test                              # run tests/
kcs publish [--push] [--registry D]   # check, tag v<version>, (push), (index)
kcs hash .                            # package hash
kcs yank NAME@VER [--undo]            # hide / unhide a version

# consumer
kcs search WORD                       # look in the registry
kcs add NAME[@VER] | URL@VER          # dependency of this project
kcs install NAME | URL@VER            # global install
kcs update | kcs vendor | kcs verify  # refresh, copy in, re-check hashes
kcs list | kcs uninstall NAME         # what is installed
```

| Checklist before `git push --tags` | |
|--|--|
| `kcs test` passes | ☐ |
| `version` bumped, `license` and `repository` set | ☐ |
| public file named `<name>.kc` at the root | ☐ |
| no path dependencies, no `[patch]` | ☐ |
| `README.md` shows `import "<name>.kc";` | ☐ |
| tag is `v` + the manifest version | ☐ |

See also: **[kcs.toml.md](kcs.toml.md)** · **[STRUCT.md](STRUCT.md)** · **[POINTER.md](POINTER.md)** · **[FUNCTION.md](FUNCTION.md)**
