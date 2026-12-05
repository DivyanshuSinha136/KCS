#!/usr/bin/env python3
"""A tiny DNS server for testing kcs's resolver: python3 tests/dns_stub.py <port>
   a.test -> 10.1.2.3 (a compressed name pointer in the answer); cname.test -> CNAME a.test + its A record; multi.test -> two A records; nx.test -> NXDOMAIN; empty.test -> no A record."""
import socket, struct, sys
def name_end(b, p):
    while b[p]: p += 1 + b[p]
    return p + 1
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("127.0.0.1", int(sys.argv[1])))
while True:
    q, addr = s.recvfrom(512)
    qe = name_end(q, 12); qname = b".".join(q[13:qe-1].split(b"\x01")[0:0]) or None
    labels = []; p = 12
    while q[p]: labels.append(q[p+1:p+1+q[p]].decode()); p += 1 + q[p]
    name = ".".join(labels); question = q[12:qe+4]
    def rr(typ, rdata, nameptr=b"\xc0\x0c"): return nameptr + struct.pack(">HHIH", typ, 1, 60, len(rdata)) + rdata
    ans = []; rcode = 0
    if name == "a.test": ans = [rr(1, bytes([10, 1, 2, 3]))]
    elif name == "cname.test":
        cn = b"\x01a\x04test\x00"; ans = [rr(5, cn), rr(1, bytes([10, 1, 2, 3]), nameptr=b"\xc0" + bytes([qe + 4 - 0 - 0]) if False else cn)]
    elif name == "multi.test": ans = [rr(1, bytes([10, 9, 9, 9])), rr(1, bytes([10, 9, 9, 8]))]
    elif name == "empty.test": ans = []
    else: rcode = 3
    hdr = q[:2] + struct.pack(">HHHHH", 0x8180 | rcode, 1, len(ans), 0, 0)
    s.sendto(hdr + question + b"".join(ans), addr)
