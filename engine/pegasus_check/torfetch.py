# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""HTTPS over Tor with only the standard library.

A small SOCKS5 client with remote name resolution (the equivalent of
`socks5h`): the host name goes to Tor, nothing is resolved locally. There is
no fallback: if Tor is not reachable, the fetch fails.
"""
import http.client
import json
import socket
import ssl
import struct
import urllib.parse

from .errors import FetchError, TorUnavailable

ALLOWED_HOSTS = frozenset({"raw.githubusercontent.com", "check.torproject.org"})
MAX_BYTES = 64 * 1024 * 1024
UA = "simplego-pegasus-check"


def socks5_connect(proxy, host, port, timeout=60):
    try:
        s = socket.create_connection(proxy, timeout=timeout)
    except OSError as e:
        raise TorUnavailable("Tor is not reachable at %s:%s" % proxy) from e
    try:
        s.sendall(b"\x05\x01\x00")
        if s.recv(2) != b"\x05\x00":
            raise TorUnavailable("the proxy is not a SOCKS5 proxy")
        hb = host.encode("idna")
        s.sendall(b"\x05\x01\x00\x03" + bytes([len(hb)]) + hb + struct.pack(">H", port))
        head = _recvn(s, 4)
        if head[1] != 0:
            raise FetchError("Tor could not connect (code %d)" % head[1])
        atyp = head[3]
        if atyp == 1:
            _recvn(s, 4 + 2)
        elif atyp == 4:
            _recvn(s, 16 + 2)
        elif atyp == 3:
            _recvn(s, _recvn(s, 1)[0] + 2)
        else:
            raise FetchError("unexpected SOCKS5 answer")
        return s
    except Exception:
        s.close()
        raise


def _recvn(s, n):
    buf = b""
    while len(buf) < n:
        chunk = s.recv(n - len(buf))
        if not chunk:
            raise TorUnavailable("Tor closed the connection")
        buf += chunk
    return buf


class _TorHTTPS(http.client.HTTPSConnection):
    def __init__(self, host, proxy, timeout, context):
        super().__init__(host, 443, timeout=timeout, context=context)
        self._proxy = proxy

    def connect(self):
        raw = socks5_connect(self._proxy, self.host, self.port, self.timeout)
        self.sock = self._context.wrap_socket(raw, server_hostname=self.host)


class TorFetcher:
    """fetch(url) -> (body bytes, headers dict)."""

    def __init__(self, socks=("127.0.0.1", 9050), timeout=90, hosts=ALLOWED_HOSTS):
        self.socks = socks
        self.timeout = timeout
        self.hosts = hosts
        self.ctx = ssl.create_default_context()

    def fetch(self, url, _hops=0):
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or u.hostname not in self.hosts:
            raise FetchError("address not allowed: only https to the known indicator hosts")
        conn = _TorHTTPS(u.hostname, self.socks, self.timeout, self.ctx)
        try:
            path = u.path + ("?" + u.query if u.query else "")
            conn.request("GET", path, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
            r = conn.getresponse()
            if r.status in (301, 302, 307, 308) and _hops < 3:
                loc = urllib.parse.urljoin(url, r.getheader("Location", ""))
                r.read()
                return self.fetch(loc, _hops + 1)
            if r.status != 200:
                raise FetchError("server answered %d" % r.status)
            body = r.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise FetchError("the file is too large")
            return body, {k.lower(): v for k, v in r.getheaders()}
        except (OSError, http.client.HTTPException, ssl.SSLError) as e:
            if isinstance(e, TorUnavailable):
                raise
            raise FetchError("the download failed: %s" % type(e).__name__) from e
        finally:
            conn.close()

    def is_tor(self) -> bool:
        body, _ = self.fetch("https://check.torproject.org/api/ip")
        try:
            return bool(json.loads(body).get("IsTor"))
        except ValueError:
            return False
