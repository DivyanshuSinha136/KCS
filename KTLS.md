<p align="center">
  <a href="README.md">README</a> ·
  <a href="CLI.md">CLI</a> ·
  <a href="LANGUAGE.md">Tutorial</a> ·
  <a href="GRAMMAR.md">Grammar</a>
</p>

# KTLS: TLS 1.3 in KingCobra

> `connect tls` and `kcs install https://…` use **KTLS 2.0.0**, embedded in the compiler (`src/tls/`). Its own 143-check test passes at `-O0` and `-O1`. I did **not** re-test it against a public server for this update; to do so run `kcs install https://github.com/DivyanshuSinha136/TarboCharger@1.0.0` yourself.

## From async code

```rust
let c = await connect tls "example.com", 443;
```

See [ASYNC.md](ASYNC.md#dns-tls) for the certificate rules and error codes (`-71`, `-5`, `-38`, `tls_verify_error()`).

## Calling KTLS directly (static, no .so)

KTLS is ordinary KingCobra source. The import path is relative to the compiler's `src/` directory, so **add it with `-I`**; without it `import "tls/ktls.kc"` is not found:

```
$ kcs -I /path/to/kcc/src prog.kc -o prog
```

```rust
import "tls/ktls.kc" as tls;

fn main() -> int {
    var h: u8[32];
    tls.kt_sha256("abc", 3, &h[0]);                       // ba7816bf...
    let ctx = tls.kt_ctx_new();                            // client context
    let c = tls.kt_conn_new(ctx, 0, "example.com", 11);    // 0 = client; SNI and name check
    tls.kt_conn_start(c);                                  // queues the ClientHello
    var out: u8[2048];
    let n = tls.kt_conn_take(c, &out[0], 2048);            // bytes to send to the peer
    println("ClientHello bytes:", n);
    return 0;
}
```

The API is **sans-I/O**: you move bytes between your socket and the library.

```rust
tls.kt_ctx_add_trust_pem(ctx, ca_pem, ca_len);
let c = tls.kt_conn_new(ctx, 0, host, host_len);
tls.kt_conn_start(c);
while (tls.kt_conn_handshake_done(c) == 0) {
    while (tls.kt_conn_pending(c) > 0) { send_all(sock, buf, tls.kt_conn_take(c, buf, 16384)); }
    let r = recv(sock, buf, 16384);
    if (r <= 0 || tls.kt_conn_feed(c, buf, r) < 0) { break; }   // failed: kt_conn_verify_result, kt_conn_error
}
tls.kt_conn_write(c, request, request_len);        // then send what kt_conn_take returns; kt_conn_read gives plaintext
tls.kt_conn_close(c);  tls.kt_conn_free(c);
```

Server side: `kt_ctx_set_identity_key(ctx, chain_pem, n, key_pem, n)` (Ed25519, ECDSA P-256/P-384 or RSA), `kt_ctx_set_tickets(ctx, 1, 3600)`, and `kt_conn_new(ctx, 1, null, 0)`.

## As a shared library

`kcs src/ktls.kc -shared -o libktls.so` exports 65 `kt_*` functions. **All integers are 64-bit** (pass `c_longlong` from Python `ctypes`). The upstream KTLS package has the Makefile, `ktls.h` and C examples; the compiler tree vendors only the sources, and this bundle has no `src/`, so no program on this page is run by `check.sh`.

## Rules

The library has its own allocator and is **not thread-safe**; out-of-memory aborts; a client verifies the certificate against the `host` you pass (DNS names and IP literals); check `kt_conn_verify_result` (0 = OK) and `kt_conn_error` (alert code) on failure.
