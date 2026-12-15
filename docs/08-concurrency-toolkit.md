# 8. Concurrency toolkit

Everything here builds on the [task scheduler](07-async-and-networking.md). All types are loaded automatically when a program uses their names. Because tasks are cooperative, these primitives only matter when a task **waits while holding something**.

## Chan&lt;T&gt;: typed channels

A bounded queue for values of any size. `send` waits when the buffer is full, `recv` waits when it is empty.

```kc run
struct Job { id: int, cost: int }

async fn producer(ch: *Chan<int>, n: int) {
    for (i in 0..n) { ch->send(i * 10); }
    ch->close();
}
async fn consumer(ch: *Chan<int>) -> int {
    var sum = 0;
    var v = 0;
    while ch->recv(&v) { sum += v; }               // false when closed and drained
    return sum;
}
async fn worker(jobs: *Chan<Job>, results: *Chan<int>, wg: *WaitGroup) {
    var j: Job;
    while jobs->recv(&j) { await sleep 1ms; results->send(j.id * j.cost); }
    wg->done();
}

fn main() -> int {
    var ch = Chan<int>.new(2);                      // capacity 2
    producer(&ch, 20);
    let c = consumer(&ch);
    if (await c) != 1900 { return 1; }

    var jobs = Chan<Job>.new(4);                    // a pool of three workers
    var results = Chan<int>.new(64);
    var wg = WaitGroup.new();
    wg.add(3);
    for (w in 0..3) { worker(&jobs, &results, &wg); }
    for (i in 1..11) { jobs.send(Job { id: i, cost: 3 }); }
    jobs.close();
    wg.wait();
    results.close();
    var total = 0; var r = 0;
    while results.recv(&r) { total += r; }
    return total == 165 ? 0 : 2;
}
```

| Method | Result |
|---|---|
| `Chan<T>.new(cap)` | a channel with room for `cap` values (at least 1) |
| `send(v) -> bool` | waits for room; `false` if the channel was closed |
| `recv(&out) -> bool` | waits for a value; `false` once closed and drained |
| `recv_or(default) -> T` | the value, or `default` when closed and drained |
| `try_send(v) -> int` | `1` sent, `0` closed, `-1` full (never waits) |
| `try_recv(&out) -> int` | `1` received, `0` closed and drained, `-1` empty (never waits) |
| `close()` | no more sends; receivers drain what is left and then see `false` |
| `len()`, `is_closed()` | state |

A `Chan<T>` is a small struct: **async functions take it by pointer** (`*Chan<int>`; async parameters cannot be structs), and you call methods with `ch->send(..)` through the pointer or `ch.send(..)` on the variable.

## Mutex

```kc run
var shared: int;

async fn bump(m: *Mutex, n: int) {
    for (i in 0..n) {
        m->lock();
        let old = shared;
        await yield;               // another task runs while the lock is held; only the mutex keeps this safe
        shared = old + 1;
        m->unlock();
    }
}
fn main() -> int {
    var m = Mutex.new();
    let a = bump(&m, 40); let b = bump(&m, 40); let c = bump(&m, 40);
    join a, b, c;
    return shared == 120 ? 0 : 1;
}
```

`lock()` waits while another task holds the lock; `try_lock() -> bool` does not wait; `unlock()` on a mutex that is not locked stops the program with an assertion. Without `await` inside the critical section no mutex is needed.

## WaitGroup

`add(n)` before starting `n` tasks, each calls `done()`, and `wait()` returns when the count reaches zero. See the worker pool above. A negative count is an assertion failure.

## Ticker

A drift-free periodic timer for loops that must run at a fixed rate even if the body takes time.

```kc run
fn main() -> int {
    var t = Ticker.new(10);             // every 10 ms
    var late = 0;
    for (i in 0..5) {
        late += t.tick();               // waits for the next tick; returns how many periods were missed
    }
    return late == 0 ? 0 : 1;
}
```

`tick()` returns 0 when the loop keeps up, and *n* when the body overran *n* whole periods (those ticks are skipped, not queued).

## UDP and IPv6

Available on Linux and macOS; on Windows the functions return `-38`.

| Function | Meaning |
|---|---|
| `udp_open(port)`, `udp6_open(port)` | a datagram socket bound to `port` (0 = any); `udp6_open` is dual-stack and also talks to IPv4 peers |
| `sock_port(fd)` | the port a socket is bound to |
| `udp_sendto(fd, buf, n, host, port)` | send one datagram |
| `udp_recvfrom(fd, buf, n, &addr)` | wait for a datagram; returns its size; fills a `UdpAddr` |
| `udp_recvfrom_to(fd, buf, n, &addr, ms)` | the same with a timeout in ms (`addr` may be `null`); returns `-110` on timeout |
| `udp_addr_str(&addr)` | the sender as text (IPv4 or IPv6) |
| `udp_addr_of(host, port, &addr)` | parse an address into a `UdpAddr` |
| `sock_listen6(port)` | TCP listener on `[::]` (IPv4 clients too) |
| `sock_connect6(host, port)` | TCP connect to an IPv6 address; `connect "::1", port` and `connect "2001:db8::7", port` work too |
| `sock_ipv6(text, &out16)` | parse an IPv6 literal into 16 bytes |

```kc run
var from: UdpAddr;

async fn echo_server(s: int, n: int) {
    var buf: u8[64];
    for (i in 0..n) {
        let r = udp_recvfrom(s, &buf[0], 64, &from);
        udp_sendto(s, &buf[0], r, udp_addr_str(&from), from.port);
    }
}
async fn ask(port: int) -> int {
    let c = udp_open(0);
    udp_sendto(c, "hello", 5, "127.0.0.1", port);
    var buf: u8[64];
    let r = udp_recvfrom_to(c, &buf[0], 64, null, 2000);
    close c;
    return r;
}
fn main() -> int {
    let s = udp_open(0);
    if s < 0 { return 1; }
    let port = sock_port(s);
    echo_server(s, 1);
    return (await ask(port)) == 5 ? 0 : 2;
}
```

Several tasks may wait on the same descriptor, each with its own poll entry (previously each descriptor allowed one waiter per direction).

## Worker pool: CPU work without blocking the loop

`pool_start(n)` starts `n` worker threads (Linux). `pool_run(fnaddr(f), arg)` runs `f(arg)` on a worker, suspends only the calling task, and returns the result.

```kc run
fn heavy(n: int) -> int {                      // runs on a worker thread: pure computation
    var x = 1;
    for (i in 0..n) { x = (x * 31 + i) % 1000003; }
    return x;
}
async fn crunch(n: int) -> int { return pool_run(fnaddr(heavy), n); }

fn main() -> int {
    let want = heavy(300000);
    let a = crunch(300000); let b = crunch(300000);
    return ((await a) == want && (await b) == want) ? 0 : 1;
}
```

Rules for jobs: the signature is `fn(int) -> int` (pass a pointer as the int for more data); **no allocation, printing or task operations inside** — workers are plain threads that do not own an event-loop context. If `pool_start` was not called, the first `pool_run` starts a pool of 4 workers. On macOS and Windows a job runs inline on the calling thread (correct results, but it does block the loop).

Implementation: real `clone` threads, a job table of 256 slots, one pipe carrying jobs and another carrying completions that the event loop polls. Programs end with `exit_group`, so a worker can never keep the process alive.

## Async file I/O

File operations run as pool jobs, so the loop keeps running while the disk works. Linux and macOS; Windows returns `-38`. Failures are negative errno values (`-2` = no such file).

| Function | Meaning |
|---|---|
| `afile_read(path, buf, cap)` | read a whole file (up to `cap` bytes); returns the byte count |
| `afile_write(path, buf, n, append)` | create/truncate (`append = 0`) or append (`1`) |
| `afile_open(path, mode)` | descriptor; mode `0` read, `1` write (create, truncate), `2` append, `3` read/write without truncation |
| `afile_pread(fd, buf, n, off)`, `afile_pwrite(fd, buf, n, off)` | positioned I/O |
| `afile_close(fd)` | close |

```kc run
async fn save_and_load() -> int {
    var back: u8[32];
    if afile_write("/tmp/kcs_doc_demo.txt", "hello", 5, 0) != 5 { return 1; }
    if afile_write("/tmp/kcs_doc_demo.txt", " world", 6, 1) != 6 { return 2; }       // append
    let n = afile_read("/tmp/kcs_doc_demo.txt", &back[0], 32);
    if n != 11 || back[0] != 'h' || back[10] != 'd' { return 3; }
    if afile_read("/tmp/kcs_doc_missing_file", &back[0], 32) != -2 { return 4; }
    return 0;
}
fn main() -> int { return await save_and_load(); }
```
