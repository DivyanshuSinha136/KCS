# net_tests.sh -- sourced by run.sh: the built-in HTTPS client (TLS 1.3 from KTLS) and the DNS resolver, against Python's OpenSSL server
# needs: $kcs $kcs_exe $tmp $here ok() bad(); python3 with the `cryptography` package (skipped without)

python3 -c "import cryptography" 2>/dev/null || { echo "  skip  HTTPS client tests (python3 with the cryptography package is needed)"; return 0 2>/dev/null || true; }

nt="$tmp/net"; mkdir -p "$nt"
start_tls() { # dir [server options...]  -> sets SRV_PID, SRV_PORT (https), SRV_HTTP (http)
  d="$1"; shift; rm -rf "$d"; python3 "$here/tls_server.py" "$d" "$@" >"$d.log" 2>&1 & SRV_PID=$!
  n=0; while [ ! -s "$d/ports" ] && [ $n -lt 100 ]; do sleep 0.1; n=$((n+1)); done
  SRV_PORT="$(cut -d' ' -f1 "$d/ports")"; SRV_HTTP="$(cut -d' ' -f2 "$d/ports")"
}
unset SSL_CERT_FILE
want_md5="$(python3 -c "import hashlib;print(hashlib.md5(b'hello chunked '+b'world\n'*3000).hexdigest())")"
want_big="$(python3 -c "import hashlib;print(hashlib.sha256(b''.join(hashlib.sha256(str(i).encode()).digest() for i in range(160000))).hexdigest())")"

start_tls "$nt/s1"; p=$SRV_PORT; export KCS_CA_FILE="$nt/s1/ca.pem"
[ "$("$kcs" get https://localhost:$p/ok 2>&1)" = "hello kcs" ] && ok "kcs get https://: TLS 1.3 handshake with OpenSSL, certificate chain checked against KCS_CA_FILE" || bad "https get"
[ "$("$kcs" get http://localhost:$SRV_HTTP/ok 2>&1)" = "hello kcs" ] && ok "kcs get http:// works too" || bad "http get"
[ "$("$kcs" get https://localhost:$p/chunked 2>/dev/null | md5sum | cut -d' ' -f1)" = "$want_md5" ] && ok "chunked transfer encoding (with extensions and trailers)" || bad "chunked"
[ "$("$kcs" get https://localhost:$p/redir 2>&1)" = "hello kcs" ] && [ "$("$kcs" get https://localhost:$p/redir-abs 2>&1)" = "hello kcs" ] && ok "redirects, relative and absolute" || bad "redirects"
"$kcs" get https://localhost:$p/big -o "$nt/big.bin" -q >/dev/null 2>&1; [ "$(sha256sum "$nt/big.bin" | cut -d' ' -f1)" = "$want_big" ] && ok "a 5 MB download (hundreds of TLS records) is byte-exact" || bad "big download"
"$kcs" get https://localhost:$p/nope 2>&1 | grep -q "HTTP 404" && ok "an HTTP error status is reported" || bad "404"
"$kcs" get https://localhost:$p/gz 2>&1 | grep -q "compressed" && ok "a compressed response is refused (Accept-Encoding: identity is sent)" || bad "gzip"
"$kcs" get https://localhost:$p/short 2>&1 | grep -q "cut off" && ok "a body shorter than its Content-Length is an error" || bad "short body"
"$kcs" get https://localhost:$p/nolen 2>&1 | grep -q "without close_notify" && ok "a body that ends without Content-Length needs a TLS close_notify (truncation attack)" || bad "no close_notify"
"$kcs" get https://localhost:$p/loop 2>&1 | grep -q "too many redirects" && ok "redirect loops stop after 8 hops" || bad "redirect loop"
"$kcs" get https://localhost:$p/downgrade 2>&1 | grep -q "refusing a redirect from https to http" && ok "a redirect from https to http is refused" || bad "downgrade"
"$kcs" get https://127.0.0.1:$p/ok 2>&1 | grep -q "not valid for '127.0.0.1'" && ok "the certificate name is checked (no CN fallback, IP not in the SAN)" || bad "hostname check"
KCS_CA_FILE=/etc/ssl/certs/ca-certificates.crt "$kcs" get https://localhost:$p/ok 2>&1 | grep -q "not trusted" && ok "a certificate that does not chain to the trusted roots is refused" || bad "untrusted"
KCS_CA_FILE="$nt/none.pem" "$kcs" get https://localhost:$p/ok 2>&1 | grep -q "cannot read the CA file" && ok "a missing KCS_CA_FILE is an error, not a silent fallback" || bad "missing CA file"
"$kcs" get http://localhost:$p/ok 2>&1 | grep -q "cannot get" && ok "speaking plain http to an https port fails cleanly" || bad "http to https port"
# the registry over https: a directory registry (made by the dep tests) served by the HTTPS server
if [ -d "$dw/registry" ]; then
  mkdir -p "$nt/s1/registry" && cp -r "$dw/registry/." "$nt/s1/registry/"
  ( export KCS_REGISTRY="https://localhost:$p" KCS_HOME="$nt/home"; "$kcs" search 2>/dev/null | grep -q "^i2c " && mkdir -p "$nt/app" && cd "$nt/app" && "$kcs" init >/dev/null 2>&1 && printf 'import "i2c.kc";\nfn main() -> int { return i2c_id(); }\n' > src/main.kc && "$kcs" add i2c -q >/dev/null 2>&1 && "$kcs" run -q >/dev/null 2>&1; [ $? -eq 41 ] ) && ok "a registry served over https: search, add and build" || bad "registry over https"
fi
kill $SRV_PID 2>/dev/null; wait $SRV_PID 2>/dev/null

for kind in rsa p256; do
  start_tls "$nt/k$kind" --key $kind; KCS_CA_FILE="$nt/k$kind/ca.pem" "$kcs" get https://localhost:$SRV_PORT/ok 2>&1 | grep -q "hello kcs" && ok "server certificate with a $kind key" || bad "server key $kind"
  kill $SRV_PID 2>/dev/null; wait $SRV_PID 2>/dev/null
done
start_tls "$nt/exp" --expired; KCS_CA_FILE="$nt/exp/ca.pem" "$kcs" get https://localhost:$SRV_PORT/ok 2>&1 | grep -q "has expired" && ok "an expired certificate is refused" || bad "expired"
kill $SRV_PID 2>/dev/null; wait $SRV_PID 2>/dev/null
start_tls "$nt/nm" --name example.org; KCS_CA_FILE="$nt/nm/ca.pem" "$kcs" get https://localhost:$SRV_PORT/ok 2>&1 | grep -q "not valid for 'localhost'" && ok "a certificate for another name is refused" || bad "wrong name"

# kcs.exe in the PE loader (Winsock, bcrypt and crypt32 emulated): the same client code, and the Windows root store path
if [ -x "$tmp/h_exe16" ] && [ -f "$kcs_exe" ]; then
  wl3="$tmp/wlay3"; mkdir -p "$wl3/bin"; cp "$kcs_exe" "$wl3/bin/kcs.exe"; cp -r "$here/../lib" "$wl3/lib"; hx="$tmp/h_exe16"; ex="$wl3/bin/kcs.exe"
  gw() { "$hx" "$ex" "$@" 2>&1 | grep -v "^harness:"; }
  kill $SRV_PID 2>/dev/null; wait $SRV_PID 2>/dev/null
  start_tls "$nt/w"; p=$SRV_PORT
  [ "$(KCS_CA_FILE="$nt/w/ca.pem" gw get https://localhost:$p/ok)" = "hello kcs" ] && ok "kcs.exe: HTTPS in the PE loader (KTLS on Windows imports: bcrypt, VirtualAlloc, ws2_32)" || bad "kcs.exe https"
  [ "$(KCS_CA_FILE="$nt/w/ca.pem" gw get https://localhost:$p/chunked | md5sum | cut -d' ' -f1)" = "$want_md5" ] && ok "kcs.exe: chunked download is byte-exact" || bad "kcs.exe chunked"
  [ "$(env -u KCS_CA_FILE KCS_TEST_ROOTS="$nt/w/ca.pem" "$hx" "$ex" get https://localhost:$p/ok 2>&1 | grep -v "^harness:")" = "hello kcs" ] && ok "kcs.exe: with no KCS_CA_FILE it reads the Windows ROOT certificate store (crypt32)" || bad "kcs.exe system store"
  env -u KCS_CA_FILE KCS_TEST_ROOTS=/etc/ssl/certs/ca-certificates.crt "$hx" "$ex" get https://localhost:$p/ok 2>&1 | grep -q "not trusted" && ok "kcs.exe: a certificate not in the Windows store is refused" || bad "kcs.exe untrusted"
  kill $SRV_PID 2>/dev/null; wait $SRV_PID 2>/dev/null
fi
unset KCS_CA_FILE

# ---- the DNS resolver (Linux): a stub nameserver on a high port, a hosts file, no network needed
python3 "$here/dns_stub.py" 15353 & dns_pid=$!; sleep 0.5
printf 'nameserver 127.0.0.1\n' > "$nt/resolv.conf"; printf '127.0.0.1 hosted.test\n' > "$nt/hosts"
mkdir -p "$nt/www" && echo hi > "$nt/www/ok"; ( cd "$nt/www" && python3 -m http.server 18090 --bind 127.0.0.1 >/dev/null 2>&1 ) & web_pid=$!; sleep 0.7
dns() { KCS_RESOLV_CONF="$nt/resolv.conf" KCS_DNS_PORT=15353 KCS_HOSTS="$nt/hosts" "$kcs" get "http://$1:18090/ok" 2>&1 | head -1; }
[ "$(dns hosted.test)" = "hi" ] && [ "$(dns localhost)" = "hi" ] && [ "$(dns 127.0.0.1)" = "hi" ] && ok "names: IPv4 literals, localhost and the hosts file" || bad "hosts lookup"
dns a.test | grep -q "connection refused\|timed out\|unreachable" && dns cname.test | grep -q "connection refused\|timed out\|unreachable" && dns multi.test | grep -q "connection refused\|timed out\|unreachable" && ok "DNS over UDP: A records, a CNAME chain, several answers (the name resolved, the address just has no server)" || bad "dns A records"
dns nx.test | grep -q "no such host" && dns empty.test | grep -q "no IPv4 address" && ok "DNS errors: NXDOMAIN and a name without an A record" || bad "dns errors"
kill $dns_pid $web_pid 2>/dev/null; wait $dns_pid $web_pid 2>/dev/null
