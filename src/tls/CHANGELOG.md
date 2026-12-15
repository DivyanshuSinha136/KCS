# KTLS changelog

## 2.0.0

A large upgrade of the TLS engine, written entirely in KingCobra and checked against OpenSSL 3.0 **and 3.5** (which ships
the post-quantum hybrid) in both directions.

### New
* **Post-quantum key exchange: `X25519MLKEM768`** (group 0x11ec), a hybrid of ML-KEM-768 (FIPS 203) and X25519. Offered by
  default by the client; negotiated with OpenSSL 3.5 both ways. ML-KEM-768 itself (`mlkem.kc`, SHA-3/SHAKE in `keccak.kc`) is
  byte-identical to the `kyber-py` reference for keygen, encapsulation, decapsulation and implicit rejection.
* **ECDHE with secp256r1 / secp384r1** (the key-exchange side of the NIST curves), so peers that do not speak X25519 work.
* **HelloRetryRequest on the client** (it was server-only): the client can now be redirected to another group.
* **RSA and ECDSA identities**: servers and clients can sign with RSA-PSS (2048–8192 bit), ECDSA P-256 and P-384, not only
  Ed25519. `kt_ctx_set_identity_key` loads PKCS#8, SEC1 and PKCS#1 PEM keys and checks that the key matches the certificate.
* **Session resumption** (RFC 8446 PSK, `psk_dhe_ke`): stateless encrypted tickets (ChaCha20-Poly1305, rotating ticket keys,
  shareable between processes), `kt_conn_session_export` / `kt_conn_set_session` on the client, resumption across a
  HelloRetryRequest, expiry / ALPN / server-name binding, safe fallback to a full handshake on any problem.
* **Exporter** (`kt_conn_export`, RFC 8446 §7.5) and **NSS key log** (`kt_conn_keylog`, flag `KT_KEYLOG`) for Wireshark.
* **IPv6 SAN matching** (all RFC 4291 text forms, bracketed literals) and no SNI for IP literals.
* Public ML-KEM-768 and SHA-3/SHAKE functions, `kt_alert_text`, `kt_conn_group`, `kt_conn_sigscheme`, `kt_conn_resumed`,
  `kt_ctx_set_groups`, `kt_ctx_set_tickets`, `kt_ctx_set_ticket_key`, `kt_ctx_rotate_ticket_key` (65 exports, was 44).
* Client authentication picks a signature scheme from the server's CertificateRequest and answers with an empty
  Certificate when it has nothing suitable (it used to ignore the request's schemes).
* Rate limit on received KeyUpdates.
* KingCobra-native tests (`tests/kc_tls.kc`) and a KingCobra example (`examples/kc/tls_demo.kc`).

### Security notes
* All new secret-handling code is constant time by construction: masked field arithmetic and complete projective formulas
  for P-256/P-384, fixed-window scalar multiplication with masked table scans, RFC 6979 deterministic ECDSA nonces,
  masked Montgomery contexts for the secret RSA primes, fixed-window masked RSA exponentiation + CRT, verify-before-release
  of every RSA signature, branch-free ML-KEM with an exact multiply-and-shift for `mod q` and a masked implicit-rejection select.
  (Constant-time behaviour of the *compiled machine code* has not been measured.)
* AES still uses a table S-box (cache-timing leak). ChaCha20-Poly1305 remains the preferred suite.
* Resumption is disabled when the server requests client certificates (a ticket would skip that authentication). No 0-RTT.

### Fixed / changed
* **`import "ktls.kc"` no longer shadows the language's built-in `alloc`.** The library's private zeroing allocator was also called `alloc`, so a KingCobra program importing KTLS silently got the library's `alloc` but the built-in `free` ("free of a pointer that alloc did not return"). It is now `kzalloc`; it was the only one of the 388 internal names that collided with a built-in.
* `tests/t_interop.py` raised under Python ≥ 3.12 (closed stdin) and silently reported five server-side failures.
* The macOS export checker now expects every export; the dyld export-order rule (longer name first) is still required with kcs 2.10.

## 1.2.0
First public version: TLS 1.3 client/server, X25519, Ed25519 signing, RSA/ECDSA verification, X.509, Windows and macOS builds.
