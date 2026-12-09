#!/usr/bin/env python3
"""Usage: dns_query.py <server> <port> <name>. Prints the rcode and answer count of an A query."""
import random
import socket
import struct
import sys

server, port, name = sys.argv[1], int(sys.argv[2]), sys.argv[3]
qid = random.randint(0, 0xFFFF)
query = struct.pack('>HHHHHH', qid, 0x0100, 1, 0, 0, 0)
query += b''.join(bytes([len(p)]) + p.encode() for p in name.rstrip('.').split('.')) + b'\0'
query += struct.pack('>HH', 1, 1)
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
    s.settimeout(5)
    s.sendto(query, (server, port))
    reply = s.recv(4096)
rid, flags, _, ancount = struct.unpack('>HHHH', reply[:8])
if rid != qid:
    sys.exit('reply id mismatch')
print(f'rcode={flags & 0xF} answers={ancount}')
