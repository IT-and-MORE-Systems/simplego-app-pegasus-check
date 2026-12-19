#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Download the Inter font (SIL OFL 1.1) for rendering the screens.
The fonts are not committed; the licence text is kept next to them.

    python tools/fetch_fonts.py
"""
import hashlib
import io
import os
import urllib.request
import zipfile

URL = "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip"
WANT = ["Inter-Regular.ttf", "Inter-Medium.ttf", "Inter-SemiBold.ttf", "Inter-Bold.ttf"]
DEST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "screens", "fonts")


def main():
    os.makedirs(DEST, exist_ok=True)
    data = urllib.request.urlopen(URL, timeout=120).read()
    print("downloaded", len(data), "bytes, sha256", hashlib.sha256(data).hexdigest())
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in WANT:
            open(os.path.join(DEST, n), "wb").write(z.read("extras/ttf/" + n))
        open(os.path.join(DEST, "Inter-LICENSE.txt"), "wb").write(z.read("LICENSE.txt"))
    print("fonts in", DEST)


if __name__ == "__main__":
    main()
