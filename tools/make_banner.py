#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""The README banner (1280 x 320), same style as the other SimpleGo App banners.

    python tools/fetch_fonts.py && python tools/make_banner.py
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import render_screens as rs                                   # noqa: E402

ROOT = rs.ROOT
HTML = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:Inter;font-weight:500;src:url("fonts/Inter-Medium.ttf")}
@font-face{font-family:Inter;font-weight:600;src:url("fonts/Inter-SemiBold.ttf")}
@font-face{font-family:Inter;font-weight:700;src:url("fonts/Inter-Bold.ttf")}
html,body{margin:0;width:1280px;height:320px;background:#0a0a0b;overflow:hidden;font-family:Inter,sans-serif;position:relative}
.stars{position:absolute;inset:0}.stars i{position:absolute;border-radius:50%;background:#fff}
.t{position:absolute;left:70px;top:30px}
.l{color:#d4af37;font-weight:600;font-size:21px;letter-spacing:.02em}
.a{color:#f2f2f2;font-weight:700;font-size:70px;line-height:1.05;margin-top:8px}.b{color:#eacb6b;font-weight:700;font-size:70px;line-height:1.05}
.c{color:#9c9ca3;font-weight:500;font-size:28px;margin-top:14px}
.s{position:absolute;right:60px;top:-4px}
</style></head><body>@@STARS@@<div class="t"><div class="l">APP FOR SIMPLEGO</div><div class="a">SimpleGo</div><div class="b">Pegasus Check</div>
<div class="c">A careful look at your phone. An honest answer.</div></div><div class="s">@@SCAN@@</div></body></html>"""


def main():
    chrome = rs.find_chrome()
    work = pathlib.Path(tempfile.mkdtemp(prefix="pegasus-check-banner-"))
    shutil.copytree(ROOT / "screens" / "fonts", work / "fonts")
    (work / "b.html").write_text(HTML.replace("@@STARS@@", rs.stars(seed=5, n=60)).replace("@@SCAN@@", rs.scanner(330)), encoding="utf-8")
    out = ROOT / ".github" / "assets" / "simplego_pegasus-check_banner.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--window-size=1280,320",
                    "--virtual-time-budget=2000", "--screenshot=" + str(out), "file:///" + str(work / "b.html").replace("\\", "/")],
                   check=True, capture_output=True, timeout=120)
    shutil.rmtree(work, ignore_errors=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
