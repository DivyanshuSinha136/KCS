#!/usr/bin/env python3
"""A throw-away HTTPS (TLS 1.3) + HTTP server for testing kcs's built-in client.
   python3 tests/tls_server.py <dir> [--key ed25519|rsa|p256] [--expired] [--name localhost]
   writes <dir>/ca.pem, <dir>/ports (https port, http port) and serves until it is killed."""
import datetime, hashlib, http.server, ipaddress, os, ssl, sys, threading
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization as S
from cryptography.hazmat.primitives.asymmetric import ed25519, rsa, ec

d = sys.argv[1]; os.makedirs(d, exist_ok=True)
kind = "ed25519"; expired = False; name = "localhost"
a = sys.argv[2:]
while a:
    x = a.pop(0)
    if x == "--key": kind = a.pop(0)
    elif x == "--expired": expired = True
    elif x == "--name": name = a.pop(0)
UTC = datetime.timezone.utc
now = datetime.datetime.now(UTC)
def genkey(k):
    return {"ed25519": lambda: ed25519.Ed25519PrivateKey.generate(), "rsa": lambda: rsa.generate_private_key(65537, 2048), "p256": lambda: ec.generate_private_key(ec.SECP256R1())}[k]()
def sig(key): return None if isinstance(key, ed25519.Ed25519PrivateKey) else hashes.SHA256()
ca_key = genkey("ed25519")
ca_name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "kcs test CA")])
ca = (x509.CertificateBuilder().subject_name(ca_name).issuer_name(ca_name).public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
      .not_valid_before(now - datetime.timedelta(days=2)).not_valid_after(now + datetime.timedelta(days=30))
      .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
      .add_extension(x509.KeyUsage(True, False, False, False, False, True, True, False, False), critical=True).sign(ca_key, None))
key = genkey(kind)
nb, na = (now - datetime.timedelta(days=10), now - datetime.timedelta(days=1)) if expired else (now - datetime.timedelta(days=1), now + datetime.timedelta(days=10))
srv = (x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])).issuer_name(ca_name).public_key(key.public_key())
       .serial_number(x509.random_serial_number()).not_valid_before(nb).not_valid_after(na)
       .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
       .add_extension(x509.SubjectAlternativeName([x509.DNSName(name)]), critical=False).sign(ca_key, None))
open(f"{d}/ca.pem", "wb").write(ca.public_bytes(S.Encoding.PEM))
open(f"{d}/server.pem", "wb").write(srv.public_bytes(S.Encoding.PEM) + ca.public_bytes(S.Encoding.PEM))
open(f"{d}/server.key", "wb").write(key.private_bytes(S.Encoding.PEM, S.PrivateFormat.PKCS8, S.NoEncryption()))

BIG = b"".join(hashlib.sha256(str(i).encode()).digest() for i in range(160000))      # 5 MB, reproducible
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def send_body(self, body, ctype="application/octet-stream", extra=()):
        self.send_response(200); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        for k, v in extra: self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        p = self.path
        if p == "/ok": self.send_body(b"hello kcs\n")
        elif p.startswith("/index/"): self.send_body(open(os.path.join(d, "registry", p[1:]), "rb").read()) if os.path.exists(os.path.join(d, "registry", p[1:])) else self.send_error(404)
        elif p == "/names.txt": self.send_body(open(os.path.join(d, "registry", "names.txt"), "rb").read()) if os.path.exists(os.path.join(d, "registry", "names.txt")) else self.send_error(404)
        elif p == "/chunked":
            self.send_response(200); self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
            for part in (b"hello ", b"chunked ", b"world\n" * 3000):
                self.wfile.write(b"%x;ext=1\r\n" % len(part) + part + b"\r\n")
            self.wfile.write(b"0\r\nX-Trailer: 1\r\n\r\n")
        elif p == "/redir": self.send_response(302); self.send_header("Location", "ok"); self.send_header("Content-Length", "0"); self.end_headers()
        elif p == "/redir-abs": self.send_response(301); self.send_header("Location", f"https://{name}:{self.server.server_port}/ok"); self.send_header("Content-Length", "0"); self.end_headers()
        elif p == "/loop": self.send_response(302); self.send_header("Location", "/loop"); self.send_header("Content-Length", "0"); self.end_headers()
        elif p == "/downgrade": self.send_response(302); self.send_header("Location", f"http://{name}:{HTTP_PORT}/ok"); self.send_header("Content-Length", "0"); self.end_headers()
        elif p == "/nolen":
            self.send_response(200); self.send_header("Connection", "close"); self.end_headers(); self.wfile.write(b"until the end\n"); self.close_connection = True
        elif p == "/big": self.send_body(BIG)
        elif p == "/gz": self.send_body(b"\x1f\x8b junk", extra=[("Content-Encoding", "gzip")])
        elif p == "/short":
            self.send_response(200); self.send_header("Content-Length", "100"); self.end_headers(); self.wfile.write(b"only 10 b"); self.close_connection = True
        else: self.send_error(404)
class T(http.server.ThreadingHTTPServer): daemon_threads = True
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.minimum_version = ssl.TLSVersion.TLSv1_3
ctx.load_cert_chain(f"{d}/server.pem", f"{d}/server.key")
https = T(("127.0.0.1", 0), H); https.socket = ctx.wrap_socket(https.socket, server_side=True)
http_ = T(("127.0.0.1", 0), H); HTTP_PORT = http_.server_port
open(f"{d}/ports", "w").write(f"{https.server_port} {http_.server_port}\n")
threading.Thread(target=http_.serve_forever, daemon=True).start()
https.serve_forever()
