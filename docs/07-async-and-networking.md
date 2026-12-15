# 7. Async and networking

KingCobra tasks are **stackful coroutines** scheduled cooperatively by an event loop on one thread. A task owns a 256 KiB stack (with a guard page); it runs until it waits (`await`, `sleep`, a socket call, ...). Nothing is preempted, so plain data shared between tasks needs no locks unless a task waits in the middle of an update (see [`Mutex`](08-concurrency-toolkit.md)).

The runtime is `lib/async.kc`, ordinary KingCobra, built into the compiler and loaded automatically when a program uses one of the words below. Targets: x86-64 Linux, Windows and macOS (see [platforms](13-platforms-and-limits.md)).

## Tasks

```kc run
async fn work(a: int, b: int) -> int { await sleep 20ms; return a + b; }

async fn count(name: int, times: int) -> int {
    var i = 0;
    while i < times { await yield; i++; }        // let the other tasks run
    return name * 10;
}

async fn main() -> int {
    let t1 = work(1, 2);                          // calling an async fn starts a task and returns its handle
    let a = count(1, 3);
    let b = spawn count(2, 3);                    // spawn is the same, spelled out
    let r: int = await count(3, 2);               // await a call: the value has the function's type
    join a, b;                                    // wait for several tasks
    if (await t1) != 3 || r != 30 { return 1; }  // await a stored handle: an int
    return 0;
}
```

| Syntax | Meaning |
|---|---|
| `async fn f(...) -> T { }` | a function whose call starts a task. Up to 6 integer or pointer parameters (pass structs by pointer); result: nothing, an integer or a pointer. `async fn main()` is allowed |
| `f(x);` as a statement | the result is discarded and the task frees itself when it ends |
| `spawn g(x)` | run any function (not only an `async fn`) as a task |
| `await t`, `await f(x)` | wait for a task; inside a task it suspends only that task; outside any task it runs the event loop until the task finishes, so a plain `fn main` can `await` |
| `join a, b, c;` | wait for all |
| `await sleep 100ms` | pause this task. Units: `ms`, `s`, `sec`, `min`; a bare number is milliseconds |
| `await yield` | let the other ready tasks run |
| `await t timeout 5s else -1` | the task's value, or the `else` value (default 0) after the time; **a timed-out task keeps running** |
| `select { case a { } case b { } timeout 2s { } }` | run the block of the first task to finish; inside it `await a` returns at once; `timeout` is optional |

`await` also works inside any function a task calls: it suspends the whole task, not only the `async fn` body.

### select and timeouts

```kc run
async fn slow(ms: int, v: int) -> int { await sleep ms * 1ms; return v; }

async fn main() -> int {
    let late = await slow(80, 1) timeout 5ms else -1;          // gives up after 5 ms
    let ok = await slow(1, 2) timeout 2s else -1;
    if late != -1 || ok != 2 { return 1; }

    let x = slow(60, 100);
    let y = slow(5, 200);
    var winner = 0;
    select {
        case x { winner = await x; }
        case y { winner = await y; }
        timeout 5s { winner = -1; }
    }
    return winner == 200 ? 0 : 2;                              // y finishes first
}
```

## Errors in tasks

`try`/`catch` is per task. A task may `await` inside a `try` block, tasks interleave, and each one's `throw` goes to its own `catch`:

```kc run
async fn guarded(id: int) -> int {
    try {
        await sleep 5ms;
        if id == 1 { throw 11; }
        return 0;
    } catch (e) {
        await yield;               // awaiting inside catch is fine too
        return e + id;
    }
}
async fn main() -> int {
    let a = guarded(1);
    let b = guarded(2);
    return (await a == 12 && await b == 0) ? 0 : 1;
}
```

## TCP

| Syntax | Meaning |
|---|---|
| `let srv = listen 8080;` | non-blocking TCP socket bound to 0.0.0.0; returns the descriptor, or a negative errno. Port 0 picks a free port: `sock_port(srv)` tells which |
| `await accept srv` | a new connection (descriptor) |
| `await connect "host", port` | an outgoing connection (see "Names" below) |
| `await recv c, buf, n` | bytes read; 0 when the peer closed; negative errno on error |
| `await send c, buf, n` or `send c, "text"` | sends **everything**; returns the byte count |
| `close c;` | close |

`recv`, `send`, `accept` and `connect` suspend by themselves, so the `await` in front is optional but recommended. These words are *contextual*: `close(fd)`, `join(a, b)` or a variable called `send` still mean what they always did.

A complete round trip on the loopback interface:

```kc run
async fn server(srv: int) {
    let c = await accept srv;
    var buf: u8[64];
    let n = await recv c, buf, 64;
    await send c, buf, n;                  // echo
    close c;
}
async fn main() -> int {
    let srv = listen 0;                    // any free port
    if srv < 0 { return 1; }
    let port = sock_port(srv);
    server(srv);
    let c = await connect "127.0.0.1", port;
    if c < 0 { return 2; }
    await send c, "ping", 4;
    var back: u8[16];
    let n = await recv c, back, 16;
    close c;
    return (n == 4 && back[0] == 'p') ? 0 : 3;
}
```

A server that handles many clients is one task per connection:

```kc check
async fn handle(c: int) {
    var buf: u8[1024];
    loop {
        let n = await recv c, buf, 1024;
        if n <= 0 { break; }
        await send c, buf, n;
    }
    close c;
}
async fn main() -> int {
    let srv = listen 8080;
    loop { let c = await accept srv; handle(c); }
}
```

## Names, DNS and TLS

`connect host, port` accepts a dotted IPv4 literal, an IPv6 literal, `localhost`, a name in the hosts file, or any DNS name. Names are resolved by a UDP resolver written in KingCobra (Linux/macOS): it reads `/etc/hosts` first, then `/etc/resolv.conf` (falling back to 1.1.1.1 and 8.8.8.8), follows CNAMEs, and keeps a 60-second cache of 16 entries. Several lookups in different tasks overlap rather than queue. On Windows names go through `gethostbyname`, which blocks the loop while it runs.

`connect tls host, port` returns a connection whose `send`/`recv`/`close` are encrypted. The TLS layer is **KTLS 2.0.0** (vendored in `src/tls/`, written in KingCobra): TLS 1.3 with the suites ChaCha20-Poly1305, AES-128-GCM and AES-256-GCM; key exchange **X25519MLKEM768** (post-quantum hybrid, offered first), X25519, secp256r1 and secp384r1 (with HelloRetryRequest); server signatures Ed25519, ECDSA P-256/P-384 and RSA-PSS/PKCS#1 (2048-8192 bit); strict X.509 chain building and name checking (DNS SANs with wildcards, IPv4 and IPv6 literals, no CN fallback). The certificate must be valid for `host` and chain to a trusted root: Linux reads the usual bundles under `/etc/ssl`, macOS `/etc/ssl/cert.pem`, Windows the `ROOT` store; `KCS_CA_FILE` (or `SSL_CERT_FILE`) names a PEM file that replaces them. If the handshake fails, `connect` returns a negative value (`-71`: failed, `-5`: no trusted roots, `-38`: too many TLS connections) and `tls_verify_error()` says why (expired, not yet valid, untrusted, wrong name, bad signature, no certificate).

KTLS also contains a TLS server, session resumption with tickets, mutual TLS, RSA/ECDSA signing, an exporter and an NSS key log. `connect tls` uses the client side; the rest is available to your own programs by importing the library from the compiler source tree (`kcs -I <kcc>/src prog.kc`, then `import "tls/ktls.kc";`); see [15 Using KTLS directly](15-using-ktls.md) and [ktls.h](ktls.h). The compiler's own `kcs get` (HTTPS download) uses the same library.

```kc check
async fn main() -> int {
    let c = await connect tls "example.com", 443;
    if c < 0 { println("handshake failed:", c, tls_verify_error()); return 1; }
    await send c, "GET / HTTP/1.0\r\nHost: example.com\r\n\r\n";
    var buf: u8[512];
    let n = await recv c, buf, 511;
    if n > 0 { buf[n] = 0; println(buf); }
    close c;
    return 0;
}
```

Limits: TLS is client-side only; no certificate revocation checking; no client certificates; at most 64 concurrent TLS connections.

## Under the hood

The words compile to plain functions in `lib/async.kc` that you can also call directly: `async_spawn`, `async_await`, `async_sleep`, `async_now` (milliseconds), `sock_listen`, `sock_accept`, `sock_connect`, `sock_recv`, `sock_send`, `sock_close`, `sock_resolve`. The scheduler is a poll loop (`poll` on Linux/macOS, fibers plus ws2_32 on Windows). Timers are checked each turn; a task that sleeps or waits with a timeout never oversleeps because another task holds a longer timeout.

On macOS the system call interface has no monotonic clock, so timers use the wall clock, clamped so that it never runs backwards.

## Rules of thumb

* Do not block a task: a long computation or a blocking call stalls every task. Move CPU-heavy work to the [worker pool](08-concurrency-toolkit.md).
* Tasks do not share a stack: local arrays live in the task's own 256 KiB. Keep big buffers on the heap (`alloc`) or global.
* A task that never awaits never lets others run; put `await yield;` in long loops.
* Pass a task's results with its return value or with a [channel](08-concurrency-toolkit.md).
