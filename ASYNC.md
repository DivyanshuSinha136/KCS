<p align="center">
  <a href="README.md">README</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="#tasks">Tasks</a> ·
  <a href="#select">select</a> ·
  <a href="#tcp">TCP</a> ·
  <a href="#dns-tls">DNS and TLS</a> ·
  <a href="#toolkit">Channels and locks</a> ·
  <a href="#udp">UDP and IPv6</a> ·
  <a href="#pool">Worker pool</a> ·
  <a href="#limits">Limits</a>
</p>

# Async, networking and concurrency

KingCobra tasks are **stackful coroutines** run by a cooperative event loop on one thread. A task has its own 256 KiB stack (with a guard page) and runs until it waits for something — `await`, `sleep`, a socket call. Nothing is preempted, so plain data shared between tasks needs no lock unless a task waits in the middle of an update.

The runtime (`lib/async.kc`, ordinary KingCobra) is **embedded in the compiler** and loaded automatically when a program uses one of the words below. It works for **x86-64 executables on Linux, Windows and macOS**; it is not available for RISC-V, AArch64, flat images, shared libraries or object files.

> Everything on this page was compiled and run with `kcs` 2.10.2 on Linux. Windows and macOS were exercised only in emulated hosts (a PE loader harness and a macOS system-call model), and the Windows build has no UDP, IPv6, worker threads or async files (those return `-38`).

## <a id="tasks"></a>Tasks, `await`, `select`

| Syntax | Meaning |
|---|---|
| `async fn f(...) -> T { }` | calling `f(..)` starts a task and returns its handle. Up to 6 integer or pointer parameters (pass structs by pointer); result: nothing, an integer or a pointer. `async fn main()` is allowed |
| `f(x);` as a statement | the result is discarded and the task frees itself when it ends |
| `spawn g(x)` | run any function as a task |
| `await t` · `await f(x)` | wait for a task. Inside a task it suspends only that task; outside any task it runs the event loop until the task finishes |
| `join a, b, c;` | wait for all of them |
| `await sleep 100ms` | pause this task (units `ms`, `s`, `sec`, `min`; a bare number is milliseconds) |
| `await yield` | let the other ready tasks run |
| `await t timeout 5s else -1` | the value, or the `else` value (default 0) after the time. **A timed-out task keeps running** |
| `select { case a { } case b { } timeout 2s { } }` | run the block of the first task to finish; `timeout` is optional |

`await` also works inside any function a task calls: it suspends the whole task, not only the `async fn` body.

## <a id="select"></a>One program: timeouts, select, errors, channels, locks

<!-- sync: examples/tutorial/17_async.kc -->
```rust
// tasks, await, select with timeout, try/catch inside a task, channels, a mutex and a wait group
var shared: int;

async fn slow(ms: int, v: int) -> int { await sleep ms * 1ms; return v; }

async fn guarded(id: int) -> int {
    try {
        await sleep 5ms;                             // await inside try: the handler chain is per task
        if (id == 1) { throw 11; }
        return 0;
    } catch (e) {
        await yield;
        return e + id;
    }
}

async fn producer(ch: *Chan<int>, n: int) {
    for (i in 0..n) { ch->send(i * 10); }
    ch->close();
}

async fn consumer(ch: *Chan<int>) -> int {
    var sum = 0;
    var v = 0;
    while (ch->recv(&v)) { sum += v; }               // false once closed and drained
    return sum;
}

async fn bump(m: *Mutex, wg: *WaitGroup, n: int) {
    for (i in 0..n) {
        m->lock();
        let old = shared;
        await yield;                                 // another task runs while the lock is held
        shared = old + 1;
        m->unlock();
    }
    wg->done();
}

async fn main() -> int {
    let late = await slow(80, 1) timeout 5ms else -1;       // the task keeps running, we stop waiting
    let ok = await slow(1, 2) timeout 2s else -1;
    println("timeout:", late, "in time:", ok);

    let x = slow(60, 100);
    let y = slow(5, 200);
    var winner = 0;
    select {
        case x { winner = await x; }
        case y { winner = await y; }
        timeout 5s { winner = -1; }
    }
    println("select winner:", winner);

    let a = guarded(1);
    let b = guarded(2);
    println("try in tasks:", await a, await b);

    var ch = Chan<int>.new(2);
    producer(&ch, 20);
    let c = consumer(&ch);
    println("channel sum:", await c);

    var m = Mutex.new();
    var wg = WaitGroup.new();
    wg.add(3);
    for (i in 0..3) { bump(&m, &wg, 40); }
    wg.wait();
    println("mutex counter:", shared);
    return 0;
}
```

`try`/`catch` is **per task**: a task may `await` inside a `try` block and each task's `throw` goes to its own `catch` (before 2.10.1 the exception chain was global, so this was impossible).

## <a id="tcp"></a>TCP

| Syntax | Meaning |
|---|---|
| `let srv = listen 8080;` | non-blocking TCP socket on `0.0.0.0`; returns the descriptor or a negative errno. Port `0` picks a free port: `sock_port(srv)` says which |
| `await accept srv` | a new connection |
| `await connect "host", port` | an outgoing connection |
| `await recv c, buf, n` | bytes read; `0` when the peer closed; negative errno on error |
| `await send c, buf, n` · `send c, "text"` | sends **everything**; returns the byte count |
| `close c;` | close |

The words are *contextual*: `close(fd)`, `join(a, b)` or a variable called `send` still mean what they always did. A complete round trip on the loopback interface:

```rust
async fn server(srv: int) {
    let c = await accept srv;
    var buf: u8[64];
    let n = await recv c, buf, 64;
    await send c, buf, n;                  // echo
    close c;
}
async fn main() -> int {
    let srv = listen 0;                    // any free port
    let port = sock_port(srv);
    server(srv);
    let c = await connect "127.0.0.1", port;
    await send c, "ping", 4;
    var back: u8[16];
    let n = await recv c, back, 16;
    close c;
    return (n == 4 && back[0] == 'p') ? 0 : 3;
}
```

A server for many clients is one task per connection: `loop { let c = await accept srv; handle(c); }`.

## <a id="dns-tls"></a>Names, DNS and TLS

`connect host, port` accepts a dotted IPv4 literal, an IPv6 literal, `localhost`, a hosts-file name or any DNS name. Names are resolved by a UDP resolver written in KingCobra (Linux and macOS): `/etc/hosts`, then `/etc/resolv.conf` (falling back to 1.1.1.1 and 8.8.8.8), CNAMEs, a 60-second cache; lookups in different tasks overlap. On Windows names use the blocking `gethostbyname`.

`connect tls host, port` returns an encrypted connection (**KTLS 2.0.0**, see [KTLS.md](KTLS.md)). The certificate must be valid for `host` and chain to a trusted root (Linux `/etc/ssl`, macOS `/etc/ssl/cert.pem`, Windows the `ROOT` store; `KCS_CA_FILE` or `SSL_CERT_FILE` replaces them). On failure `connect` returns a negative value (`-71` failed, `-5` no trusted roots, `-38` too many TLS connections, at most 64) and `tls_verify_error()` says why.

```rust
async fn main() -> int {
    let c = await connect tls "example.com", 443;
    if (c < 0) { println("handshake failed:", c, tls_verify_error()); return 1; }
    await send c, "GET / HTTP/1.0\r\nHost: example.com\r\n\r\n";
    var buf: u8[512];
    let n = await recv c, buf, 511;
    if (n > 0) { buf[n] = 0; println(buf); }
    close c;
    return 0;
}
```

The client side only: no revocation checking, no client certificates through `connect tls`.

## <a id="toolkit"></a>Channels, Mutex, WaitGroup, Ticker

All are cooperative and load automatically. They matter only when a task **waits while holding something** (the program above uses every one).

| Type | Methods |
|---|---|
| `Chan<T>` | `Chan<T>.new(cap)`, `send(v) -> bool`, `recv(&out) -> bool` (false once closed and drained), `recv_or(default)`, `try_send(v)` (`1` sent, `0` closed, `-1` full), `try_recv(&out)`, `close()`, `len()`, `is_closed()` |
| `Mutex` | `Mutex.new()`, `lock()`, `try_lock() -> bool`, `unlock()` |
| `WaitGroup` | `WaitGroup.new()`, `add(n)`, `done()`, `wait()` |
| `Ticker` | `Ticker.new(ms)`, `tick()` — a drift-free periodic timer; returns how many whole periods were missed (those ticks are skipped, not queued) |

A `Chan<T>` is a small struct, so **async functions take it by pointer** (`*Chan<int>`, `ch->send(..)`): async parameters cannot be structs.

## <a id="udp"></a>UDP and IPv6 (Linux and macOS)

| Function | Meaning |
|---|---|
| `udp_open(port)` · `udp6_open(port)` | datagram socket (0 = any port); `udp6_open` is dual-stack |
| `sock_port(fd)` | the bound port |
| `udp_sendto(fd, buf, n, host, port)` | send one datagram |
| `udp_recvfrom(fd, buf, n, &addr)` · `udp_recvfrom_to(fd, buf, n, &addr, ms)` | wait for a datagram (size returned); the second gives up after `ms` with `-110` (`addr` may be `null`) |
| `udp_addr_str(&addr)` · `udp_addr_of(host, port, &addr)` | a `UdpAddr` as text / parse one |
| `sock_listen6(port)` · `sock_connect6(host, port)` | TCP over IPv6; `connect "::1", port` works too |
| `sock_ipv6(text, &out16)` | parse an IPv6 literal into 16 bytes |

Several tasks may wait on one descriptor (each has its own poll entry). The IPv6 sockets were compiled but **not run** (the test machine's kernel had no IPv6); only the address parser is tested.

## <a id="pool"></a>Worker pool and async files

`pool_start(n)` starts `n` worker **threads** (real `clone` threads, Linux); `pool_run(fnaddr(f), arg)` runs `f(arg)` on a worker, suspends only the calling task and returns the result. Jobs are `fn(int) -> int` pure computations — **no allocation, printing or task operations**. Without `pool_start`, the first `pool_run` starts 4 workers. macOS and Windows run a job inline on the calling thread (correct, but it blocks the loop). Programs end with `exit_group`, so a worker cannot keep the process alive.

```rust
fn heavy(n: int) -> int {                      // runs on a worker thread
    var x = 1;
    for (i in 0..n) { x = (x * 31 + i) % 1000003; }
    return x;
}
async fn crunch(n: int) -> int { return pool_run(fnaddr(heavy), n); }
```

Async file I/O runs as pool jobs (Linux and macOS; failures are negative errno, `-2` = no such file):

| Function | Meaning |
|---|---|
| `afile_read(path, buf, cap)` | read a whole file; returns the byte count |
| `afile_write(path, buf, n, append)` | create/truncate (`0`) or append (`1`) |
| `afile_open(path, mode)` | mode `0` read, `1` write, `2` append, `3` read/write |
| `afile_pread(fd, buf, n, off)` · `afile_pwrite(...)` · `afile_close(fd)` | positioned I/O |

## <a id="limits"></a>Limits

* A task that never awaits blocks all the others; put `await yield;` in long loops and move CPU work to `pool_run`.
* Keep big buffers on the heap or global: a task's stack is 256 KiB.
* macOS has no monotonic clock in its raw system calls, so timers use the wall clock **clamped never to run backwards**.
* Not done: async on aarch64 and riscv64 Linux, Windows IOCP (very large connection counts), TLS server through `connect`.
