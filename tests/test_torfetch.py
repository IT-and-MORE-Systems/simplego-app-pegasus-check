# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""The SOCKS5 client sends the host NAME to the proxy (remote resolution)."""
import socket
import threading

import pytest

from pegasus_check.errors import FetchError
from pegasus_check.torfetch import socks5_connect


def test_socks5_sends_the_name_not_an_address():
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    seen = {}

    def serve():
        c, _ = srv.accept()
        seen["greeting"] = c.recv(3)
        c.sendall(b"\x05\x00")
        req = c.recv(256)
        seen["req"] = req
        c.sendall(b"\x05\x05\x00\x01\x00\x00\x00\x00\x00\x00")     # refused
        c.close()

    t = threading.Thread(target=serve)
    t.start()
    with pytest.raises(FetchError):
        socks5_connect(srv.getsockname(), "raw.githubusercontent.com", 443, timeout=5)
    t.join()
    assert seen["greeting"] == b"\x05\x01\x00"
    assert seen["req"][:4] == b"\x05\x01\x00\x03"                  # ATYP 3 = domain name
    assert seen["req"][5:5 + seen["req"][4]] == b"raw.githubusercontent.com"
    srv.close()
