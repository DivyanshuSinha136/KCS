# 15. Using KTLS directly

`connect tls` ([chapter 7](07-async-and-networking.md)) covers ordinary clients. For a server, client certificates, tickets, the exporter or your own transport, call KTLS (a TLS 1.3 library written in KingCobra, vendored in `src/tls/`) yourself. Its API is **sans-I/O**: you move bytes between your socket and the library, so it works with blocking sockets, `async` tasks or anything else.

## Calling it from KingCobra (static, "native")

KTLS is ordinary KingCobra source. Import it and the functions are compiled into your program; no `.so`, no FFI.

```
$ kcs install github.com/DivyanshuSinha136/KTLS@2.2.0
```

```kc
import "ktls.kc" as tls;

fn main() -> int {
    var h: u8[32];
    tls.kt_sha256("abc", 3, &h[0]);              // plain hash: ba7816bf...
    let ctx = tls.kt_ctx_new();                   // client context
    let c = tls.kt_conn_new(ctx, 0, "example.com", 11);   // 0 = client; SNI and name check
    tls.kt_conn_start(c);                         // queues the ClientHello
    var out: u8[2048];
    let n = tls.kt_conn_take(c, &out[0], 2048);   // bytes to send to the peer (1409 here: includes the ML-KEM share)
    println("ClientHello bytes:", n);
    return 0;
}
```

(This program was built and run: `kt_sha256("abc")` starts with `ba 78`, and the first byte of the ClientHello is `22`, the TLS handshake record type.) With `import "tls/ktls.kc";` without `as`, the names are global.

## The loop

```kc
// trust roots: PEM text of CA certificates (a file you read, e.g. /etc/ssl/certs/ca-certificates.crt)
tls.kt_ctx_add_trust_pem(ctx, ca_pem, ca_len);

let c = tls.kt_conn_new(ctx, 0, host, host_len);
tls.kt_conn_start(c);
while (tls.kt_conn_handshake_done(c) == 0) {
    // 1. send whatever the library wants to send
    while (tls.kt_conn_pending(c) > 0) {
        let n = tls.kt_conn_take(c, buf, 16384);
        send_all(sock, buf, n);
    }
    // 2. give it what arrived
    let r = recv(sock, buf, 16384);
    if (r <= 0 || tls.kt_conn_feed(c, buf, r) < 0) { /* failed: tls.kt_conn_verify_result(c), tls.kt_conn_error(c) */ break; }
    if (tls.kt_conn_state(c) == 22) { break; }    // 22 = failed
}
// after the handshake:
tls.kt_conn_write(c, request, request_len);       // plaintext in ...
// ... then send what kt_conn_take returns; feed the reply; kt_conn_read(c, out, cap) returns plaintext
tls.kt_conn_close(c);  tls.kt_conn_free(c);
```

`src/http.kc` (the compiler's own HTTPS download) and `lib/async.kc` (`connect tls`) are complete, working examples of exactly this loop, one with blocking and one with task-based I/O.

## Server side

```kc
let sctx = tls.kt_ctx_new();
tls.kt_ctx_set_identity_key(sctx, chain_pem, chain_len, key_pem, key_len);   // Ed25519, ECDSA P-256/P-384 or RSA
tls.kt_ctx_set_tickets(sctx, 1, 3600);                                         // resumption tickets
let s = tls.kt_conn_new(sctx, 1, null, 0);                                     // 1 = server
```

then run the same take/feed loop. `tests/ktls/kc_tls.kc` is a complete client and server talking in memory, for every key-exchange group and key type; it is the best reference. Further functions: `kt_ctx_set_groups`, `kt_ctx_set_suites`, `kt_conn_session_export` / `kt_conn_set_session` (resumption), `kt_conn_export` (RFC 8446 exporter), `kt_conn_keylog` (NSS key log), `kt_conn_group`, `kt_conn_resumed`. [ktls.h](ktls.h) documents every function, flag and error code.

## Calling it from C, Python, or another language (dynamic library)

The KTLS package builds to a shared library that exports 65 `kt_*` functions and nothing else:

```
$ kcs src/ktls.kc -shared -o libktls.so          # the package's `make` does this (also `make win`, `make mac`)
```

In C, include `ktls_dl.h` (a `dlopen` / `LoadLibraryA` loader generated from `ktls.h`) and open it: `ktls_api K; ktls_open(&K, "./libktls.so"); kt_ctx *ctx = K.ctx_new();`. **All integers are 64-bit** (`long long`): from Python `ctypes` pass every integer as `c_longlong`. The upstream KTLS package (`ktls-2.0.0-kcs-package.zip`) contains the Makefile, `ktls.h`, `ktls_dl.h` and C examples for this; the compiler tree vendors only the sources.

## Rules

* The library has its own allocator (`kzalloc`, `kfree`) and is **not thread-safe**: one connection set per thread of control.
* Out-of-memory aborts the process.
* Check `kt_conn_verify_result` (0 = certificate OK) and `kt_conn_error` (TLS alert code) when a handshake fails.
* Names must match: a client connection verifies the certificate against the `host` you pass to `kt_conn_new` (DNS names, and IPv4/IPv6 literals).
