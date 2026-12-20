#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Render the mobile screens (SimpleGo template release 1 for Android: 480 u wide, header bar, black and gold,
the Dock exactly as in .simplego/briefings/dock-reference.md) to PNG, English first, German as the translation set.

Texts come from shared/ui/mobile.<lang>.json and shared/ui/common.<lang>.json (the same files the Android quick
check reads) and from shared/help (the same help data as on the laptop).

    python tools/fetch_fonts.py
    python tools/render_mobile.py [OUT_DIR] [--check]     # OUT_DIR/en/*.png, OUT_DIR/de/*.png, overview

1 u = 1 dp; the PNGs are rendered at 2x (960 x 2080).
"""
import html
import json
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
sys.path.insert(0, str(ROOT / "tools"))

from pegasus_check import knowledge, licences                            # noqa: E402
import render_screens as rs                               # noqa: E402

E = html.escape
W, H = 480, 1040
DOCK_H = 92


def texts(lang):
    t = {}
    for name in ("mobile", "common"):
        t.update(json.loads((ROOT / "shared" / "ui" / ("%s.%s.json" % (name, lang))).read_text(encoding="utf-8")))
    return t


def fmt(s, **kw):
    for k, v in kw.items():
        s = s.replace("{%s}" % k, str(v))
    return s


# ---------------------------------------------------------------------------
# the Dock, built from dock-reference.md (92 u, starry sky, GO 66 u, chevrons, side handles, one centre line at 46 u)
# ---------------------------------------------------------------------------
def sky(width, height, seed=3):
    rnd = random.Random(seed)
    n = round(32 * width * height / (480 * 104))
    out = []
    for _ in range(n):
        r = rnd.random()
        size = rnd.uniform(.7, 1.3) if r < .75 else (rnd.uniform(1.4, 2.2) if r < .93 else rnd.uniform(2.4, 3.2))
        c = rnd.random()
        col = "#FFFFFF" if c < .5 else ("#D6E2FF" if c < .8 else ("#BED2FF" if c < .9 else "#FFECC8"))
        a = rnd.uniform(.45, .98)
        glow = ("box-shadow:0 0 %.1fpx %.1fpx rgba(214,226,255,.35);" % (size * 2, size * .4)) if size >= 2.4 else ""
        out.append('<i style="left:%.1fpx;top:%.1fpx;width:%.2fpx;height:%.2fpx;background:%s;opacity:%.2f;%s"></i>' % (
            rnd.uniform(0, width), rnd.uniform(0, height), size, size, col, a, glow))
    return "".join(out)


ICO_P = {  # paths from the Dock prototype (24 x 24, stroke 2)
    "bell": '<path d="M6 16.5V11a6 6 0 0112 0v5.5l1.5 2h-15z"/><path d="M10 20.5a2 2 0 004 0"/>',
    "moon": '<path d="M19.5 14.5A8 8 0 019.5 4.5a8 8 0 1010 10z"/>',
}


def dock_icon(name):
    return ('<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#FFF3C4" stroke-width="2" stroke-linecap="round" '
            'stroke-linejoin="round" style="filter:drop-shadow(0 0 4px rgba(234,203,107,.85))">%s</svg>') % ICO_P[name]


def chev(path, op):
    return ('<svg width="10" height="18" viewBox="0 0 10 18" fill="none" stroke="#FFF3C4" stroke-width="2.2" stroke-linecap="round" '
            'stroke-linejoin="round" style="opacity:%s"><path d="%s"/></svg>') % (op, path)


def dock():
    left = "M8 2L2 9l6 7"
    right = "M2 2l6 7-6 7"
    return ('<div class="dock"><div class="dsky">%s</div>'
            '<div class="chev" style="left:157px">%s%s%s</div>'
            '<div class="go">GO</div>'
            '<div class="chev" style="left:289px">%s%s%s</div>'
            '<div class="handle" style="left:-26px"><span class="hic" style="left:%spx">%s</span></div>'
            '<div class="handle" style="left:438px"><span class="hic" style="left:%spx">%s</span></div></div>') % (
        sky(W, DOCK_H), chev(left, .2), chev(left, .45), chev(left, .8), chev(right, .8), chev(right, .45), chev(right, .2),
        26 + 17 - 12, dock_icon("bell"),      # left handle: inner edge at 42 u, icon centre 25 u from it (x = 17)
        25 - 12, dock_icon("moon"))           # right handle: inner edge is the box's left side, icon centre at +25


CSS = """
@font-face{font-family:Inter;font-weight:400;src:url("fonts/Inter-Regular.ttf")}
@font-face{font-family:Inter;font-weight:500;src:url("fonts/Inter-Medium.ttf")}
@font-face{font-family:Inter;font-weight:600;src:url("fonts/Inter-SemiBold.ttf")}
@font-face{font-family:Inter;font-weight:700;src:url("fonts/Inter-Bold.ttf")}
@font-face{font-family:'Space Grotesk';font-weight:300 700;src:url("fonts/SpaceGrotesk-Variable.ttf")}
:root{--gold:#D4AF37;--light:#FFF3C4;--amber:#F2A23A;--amber-text:#F2C88A;--red:#E8857B;--muted:#9C9CA3;--dim:#6E6E76}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:480px;height:1040px;background:#0A0A0B;color:#F2F2F2;font-family:Inter,sans-serif;font-size:15px;line-height:20px;overflow:hidden;-webkit-font-smoothing:antialiased}
.sg{font-family:'Space Grotesk',Inter,sans-serif}
.screen{position:relative;width:480px;height:1040px}
/* header bar, 72 u */
.hdr{position:absolute;left:0;right:0;top:0;height:72px;background:#0A0A0B;padding:0 24px;display:flex;align-items:center;justify-content:space-between}
.hdr:after{content:"";position:absolute;left:24px;right:24px;bottom:0;height:1px;background:linear-gradient(90deg,transparent,#26262A 20%,#26262A 80%,transparent)}
.hdr .l{display:flex;align-items:center;gap:8px}
.hdr .t{font-family:'Space Grotesk',sans-serif;font-weight:600;font-size:24px;line-height:30px;color:#F2F2F2;white-space:nowrap}
.hdr .r{text-align:right}
.hdr .r1{font-size:12px;line-height:16px;color:#C9C9CE;display:flex;align-items:center;justify-content:flex-end;gap:6px}
.hdr .r1 i{display:inline-block;width:7px;height:7px;border-radius:50%;background:#C9A5DF;box-shadow:0 0 6px rgba(125,70,152,.9),0 0 2px #7D4698}
.hdr .r2{font-size:12px;line-height:14px;color:#9C9CA3}
.body{position:absolute;left:0;right:0;top:72px;bottom:92px;padding:18px 24px 0;overflow:hidden}
.sample{position:absolute;right:24px;bottom:100px;font-size:12px;color:#6E6E76;letter-spacing:.06em;text-transform:uppercase}
h1{font-family:'Space Grotesk',sans-serif;font-weight:600;font-size:28px;line-height:34px}
.lead{color:#B4B4BB;font-size:15px;line-height:21px;margin-top:8px}
.card{border:1px solid #26262A;border-radius:16px;background:#101012;padding:14px 16px}
.card.gold{border-color:rgba(212,175,55,.45);background:linear-gradient(180deg,rgba(212,175,55,.08),rgba(212,175,55,.02))}
.card.amber{border-color:rgba(242,162,58,.5);background:linear-gradient(180deg,rgba(242,162,58,.09),rgba(242,162,58,.02))}
.card h3{font-size:15px;line-height:20px;font-weight:600;margin-bottom:2px}
.card p,.card .t{font-size:14px;line-height:20px;color:#9C9CA3}
.btn{display:flex;align-items:center;justify-content:center;gap:8px;height:52px;border-radius:26px;font-weight:600;font-size:16px;border:1px solid #34343A;color:#E8E2CC;background:#151517}
.btn.gold{background:linear-gradient(180deg,#EACB6B,#D4AF37 55%,#B8952A);color:#1A160C;border-color:#EACB6B}
.btn.red{background:rgba(232,133,123,.10);border-color:rgba(232,133,123,.5);color:#E8857B}
.btn.s{height:44px;font-size:15px}
.ring{width:40px;height:40px;border-radius:50%;border:2px solid #D4AF37;background:#14120C;box-shadow:0 0 12px rgba(212,175,55,.28);display:flex;align-items:center;justify-content:center;flex:none}
.ring svg{width:20px;height:20px;stroke:#FFF3C4;filter:drop-shadow(0 0 4px rgba(212,175,55,.8))}
.ring.amber{border-color:#F2A23A;box-shadow:0 0 12px rgba(242,162,58,.28)}
.row{display:flex;align-items:center;gap:12px}
.pill{display:inline-flex;align-items:center;padding:3px 10px;border-radius:999px;font-size:12px;line-height:16px;border:1px solid #34343A;color:#9C9CA3}
.pill.gold{border-color:rgba(212,175,55,.45);color:#EACB6B}.pill.amber{border-color:rgba(242,162,58,.5);color:#F2C88A}
.chk{display:flex;gap:12px;padding:9px 0}
.box{width:22px;height:22px;border-radius:7px;border:1.5px solid rgba(212,175,55,.55);flex:none;margin-top:1px;display:flex;align-items:center;justify-content:center}
.box.on{background:#D4AF37;border-color:#D4AF37}.box.on svg{width:14px;height:14px;stroke:#1A160C;stroke-width:3}
.chk .h{font-weight:600;font-size:15px;line-height:20px}.chk .d{font-size:14px;line-height:19px;color:#9C9CA3;margin-top:1px}
.step{display:flex;gap:12px;align-items:center;padding:9px 0;font-size:15px}
.step .n{width:26px;height:26px;border-radius:50%;border:1px solid rgba(212,175,55,.45);color:#EACB6B;display:flex;align-items:center;justify-content:center;font-weight:600;font-size:14px;flex:none}
.step.done .n{background:#D4AF37;color:#1A160C;border-color:#D4AF37}.step.dim{color:#6E6E76}
.radio{width:16px;height:16px;border-radius:50%;border:1.5px solid rgba(212,175,55,.55);display:inline-block;flex:none}.radio.on{border-color:#D4AF37;background:radial-gradient(circle,#D4AF37 0 4px,transparent 5px)}
.scrl{position:absolute;left:24px;right:24px;top:14px;bottom:190px;overflow:hidden}.pin{position:absolute;left:24px;right:24px;bottom:6px}
.soft{height:1px;background:linear-gradient(90deg,transparent,#26262A 20%,#26262A 80%,transparent)}
.hrow{display:flex;align-items:center;gap:12px;height:64px;position:relative}
.hrow:after{content:"";position:absolute;left:0;right:0;bottom:-4px;height:1px;background:linear-gradient(90deg,transparent,#26262A 20%,#26262A 80%,transparent)}
.hrow .n{font-weight:600;font-size:16px;line-height:22px}.hrow .s{font-size:14px;line-height:19px;color:#9C9CA3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:330px}
.art{font-size:15px;line-height:22px;color:#D6D6DA}.art p{margin:0 0 12px}.art h3{font-family:'Space Grotesk',sans-serif;font-size:18px;line-height:24px;color:#EACB6B;margin:16px 0 6px;font-weight:600}
.art ul{margin:0 0 12px 20px}.art li{margin-bottom:5px}.art strong{color:#fff;font-weight:600}
.fade{position:absolute;left:0;right:0;bottom:0;height:80px;background:linear-gradient(180deg,rgba(10,10,11,0),#0A0A0B 90%)}
/* the Dock (dock-reference.md): 92 u, starry sky #06070A, hairline #1E1E21, one centre line at 46 u */
.dock{position:absolute;left:0;right:0;bottom:0;height:92px;background:#06070A;border-top:1px solid #1E1E21;overflow:hidden}
.dsky{position:absolute;inset:0}.dsky i{position:absolute;border-radius:50%}
.go{position:absolute;left:207px;top:12px;width:66px;height:66px;border-radius:50%;border:2.5px solid #D4AF37;background:radial-gradient(120% 140% at 50% 0%,#2A2416,#0F0F11 70%);box-shadow:0 0 8px rgba(212,175,55,.22);display:flex;align-items:center;justify-content:center;font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:20px;letter-spacing:3px;padding-left:3px;color:#FFF3C4;text-shadow:0 0 6px rgba(212,175,55,.45)}
.chev{position:absolute;top:36px;height:18px;display:flex;gap:2px}
.handle{position:absolute;top:23px;width:68px;height:44px;border-radius:22px;border:2px solid #D4AF37;background:linear-gradient(180deg,#2A2416,#14120C);box-shadow:0 0 14px rgba(212,175,55,.28)}
.hic{position:absolute;top:8px;width:24px;height:24px}
"""


def frame(lang, title, body, sample=False, sub=None, back=False):
    t = texts(lang)
    chevron = ('<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#D4AF37" stroke-width="2.2" stroke-linecap="round" '
               'stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg>')
    return ('<!doctype html><html lang="%s"><head><meta charset="utf-8"><style>%s</style></head><body><div class="screen">'
            '<div class="hdr"><div class="l">%s<span class="t">%s</span></div><div class="r"><div class="r1"><i></i>%s</div><div class="r2">%s</div></div></div>'
            '<div class="body">%s</div>%s%s</div></body></html>') % (
        lang, CSS, chevron, E(title), E(t["m.hdr_2"]), E(t["m.hdr_1"]), body,
        ('<div class="sample">%s</div>' % ("Sample data" if lang == "en" else "Beispieldaten")) if sample else "", dock())


def scanner(size, **kw):
    return rs.scanner(size, **kw)


def check_icon():
    return '<svg viewBox="0 0 24 24" fill="none" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'


# ---------------------------------------------------------------------------
# sample data (marked as such on the screens): real public list names and dates of the 2026-12-19 update
# ---------------------------------------------------------------------------
LISTS = "2026-12-19", "2026-12-03"
COUNTS = dict(apps=143, admins=2, accessibility=3, vpn=1, ca=0)
APKS = 37


def m_start(lang):
    t = texts(lang)
    body = ('<div style="text-align:center;margin-top:-6px">%s</div><h1 style="margin-top:-6px">%s</h1><p class="lead">%s</p>'
            '<div class="card gold" style="margin-top:14px"><div class="t" style="color:#E8E2CC">%s</div></div>'
            '<div class="card" style="margin-top:12px"><h3>%s</h3><p>%s</p></div>'
            '<div class="btn gold" style="margin-top:16px">%s</div><div class="btn" style="margin-top:10px">%s</div>'
            '<div style="margin-top:16px;font-size:14px;line-height:20px;color:#9C9CA3">%s</div>'
            '<div class="row" style="margin-top:12px;gap:10px"><span class="pill gold">%s</span><span style="font-size:14px;color:#9C9CA3">%s</span></div>'
            '<div style="margin-top:12px;font-size:14px;line-height:20px;color:#6E6E76">%s</div>'
            '<div style="margin-top:8px;font-size:12px;line-height:16px;color:#6E6E76">%s</div>') % (
        scanner(130), E(t["m.start.title"]), E(t["m.start.lead"]), E(t["m.start.honest"]),
        E(t["m.consent.what_is_read"]), E(t["m.consent.what_is_read_text"]), E(t["m.start.btn_check"]), E(t["m.start.btn_help"]),
        E(fmt(t["m.start.lists"], fetched=LISTS[0], newest=LISTS[1])), E(t["m.start.update"]), E(t["m.start.orbot"]), E(t["m.start.laptop"]), E(t["m.independence"]))
    return frame(lang, t["m.app"], body, sample=True)


def m_consent(lang):
    t = texts(lang)
    items = "".join('<div class="chk"><div class="box on">%s</div><div><div class="h">%s</div><div class="d">%s</div></div></div>' % (
        check_icon(), E(t["m.consent." + k]), E(t["m.consent.%s_text" % k])) for k in
        ("data_owner", "what_is_read", "privacy", "where_kept", "how_deleted", "limits", "own_free_choice"))
    who = ('<div class="card" style="padding:8px 14px"><div style="font-weight:600;font-size:15px">%s</div>'
           '<div class="row" style="gap:10px;margin-top:4px"><span class="radio on"></span><span style="font-size:14px">%s</span></div>'
           '<div class="row" style="gap:10px;margin-top:2px"><span class="radio"></span><span style="font-size:14px;color:#9C9CA3">%s</span></div></div>') % (
        E(t["m.consent.who_title"]), E(t["m.consent.who_user"]), E(t["m.consent.who_owner_only"]))
    body = ('<div class="scrl"><p class="lead" style="margin-top:0;font-size:14px;line-height:19px">%s</p><div style="margin-top:2px">%s</div><div class="fade"></div></div>'
            '<div class="pin">%s<div class="chk" style="padding:8px 0 4px"><div class="box on">%s</div><div class="h" style="font-weight:500;font-size:14px">%s</div></div>'
            '<div class="btn gold">%s</div></div>') % (E(t["m.consent.intro"]), items, who, check_icon(), E(t["m.consent.owner_present"]), E(t["m.consent.start"]))
    return frame(lang, t["m.consent.title"], body)


def m_running(lang):
    t = texts(lang)
    st = [("m.run.apps", 2), ("m.run.admins", 2), ("m.run.accessibility", 2), ("m.run.vpn", 2), ("m.run.ca", 2), ("m.run.apks", 2), ("m.run.compare", 1), ("m.run.save", 0)]
    rows = "".join('<div class="step %s"><div class="n">%s</div><div>%s</div></div>' % (
        "done" if s == 2 else ("" if s == 1 else "dim"), "✓" if s == 2 else ("•" if s == 1 else ""),
        E(fmt(t[k], entries="11,645"))) for k, s in st)
    body = ('<div style="text-align:center">%s</div><div class="card" style="margin-top:6px;padding:6px 16px">%s</div>'
            '<p style="margin-top:14px;color:#B4B4BB;font-size:15px">%s</p><div class="btn red s" style="margin-top:16px">%s</div>') % (
        scanner(170, sweep=.8), rows, E(t["m.run.note"]), E(t["m.run.cancel"]))
    return frame(lang, t["m.run.title"], body)


def _limit(t, gold=True):
    return '<div class="card %s" style="margin-top:12px"><div class="t" style="color:#E8E2CC">%s</div></div>' % ("gold" if gold else "amber", E(t["m.res.limit"]))


def m_result_none(lang):
    t = texts(lang)
    body = ('<div class="row" style="gap:14px"><div class="ring" style="width:48px;height:48px">%s</div><div><span class="pill gold">%s</span></div></div>'
            '<h1 style="margin-top:6px;font-size:26px;line-height:32px;color:#EACB6B">%s</h1><p class="lead">%s</p>%s'
            '<div class="card" style="margin-top:12px"><h3>%s</h3><p>%s</p><p style="margin-top:8px">%s</p></div>'
            '<div class="btn gold s" style="margin-top:14px">%s</div><div class="btn red s" style="margin-top:10px">%s</div>') % (
        rs.ico("scan"), E(t["m.hdr_1"]), E(t["m.res_none.headline"]), E(t["m.res_none.lead"]), _limit(t),
        E(t["m.res.checked_title"]), E(fmt(t["m.res.checked"], **COUNTS) + " " + fmt(t["m.res.checked_apk"], n=APKS)), E(fmt(t["m.res.lists"], fetched=LISTS[0], newest=LISTS[1])),
        E(t["m.res.btn_laptop"]), E(t["m.res.btn_delete"]))
    return frame(lang, t["m.start.title"], body, sample=True)


def m_result_susp(lang):
    t = texts(lang)
    cat = t["m.cat.apk"]
    found = fmt(fmt(fmt(t["m.res_susp.found_line"], category=cat), value="9f2c4a71…e41a"), list="Sample list")
    now = "".join('<div class="step" style="padding:6px 0;align-items:flex-start"><div class="n" style="border-color:rgba(242,162,58,.5);color:#F2C88A">%d</div><div style="font-size:14px;line-height:19px">%s</div></div>' % (i, E(t["m.res_susp.now_%d" % i])) for i in (1, 2, 3, 4))
    experts = "".join('<div class="card gold" style="padding:9px 14px"><h3 style="font-size:14px;line-height:18px">%s</h3><p style="font-size:12px;line-height:16px">%s</p></div>' % (
        E(t["result_susp.help_" + k]), E(t["result_susp.help_%s_line" % k])) for k in ("amnesty", "accessnow", "rsf"))
    body = ('<div class="row" style="gap:12px"><div class="ring amber" style="width:48px;height:48px">%s</div><h1 style="font-size:24px;line-height:29px;color:#F2C88A">%s</h1></div>'
            '<p class="lead" style="font-size:14px;line-height:19px;margin-top:6px">%s</p>'
            '<div class="card amber" style="margin-top:10px;padding:10px 14px"><h3 style="font-size:14px">%s</h3><div style="font-size:14px;line-height:19px;color:#F2F2F2">%s</div></div>%s'
            '<div style="margin-top:6px">%s</div><div style="display:grid;gap:6px;margin-top:6px">%s</div>') % (
        rs.ico("warn").replace("<svg", '<svg style="stroke:#F2C88A;filter:drop-shadow(0 0 4px rgba(242,162,58,.8))"'), E(t["m.res_susp.headline"]), E(fmt(t["m.res_susp.lead"], n=1)),
        E(t["m.res_susp.found_title"]), E(found), _limit(t, gold=False).replace("margin-top:12px", "margin-top:8px;padding:10px 14px"), now, experts)
    return frame(lang, t["m.start.title"], body, sample=True)


KB_ICON = {"what-is-mercenary-spyware": "shield", "zero-click": "phone", "who-is-targeted": "scan", "warning-signs": "warn", "protect-yourself": "lock",
           "what-the-check-does": "list", "what-it-can-and-cannot-find": "info", "after-a-suspicious-finding": "mail", "glossary": "book", "faq": "info"}


def m_help_home(lang):
    t = texts(lang)
    kb = knowledge.load(lang)
    rows = "".join('<div class="hrow"><div class="ring">%s</div><div style="min-width:0"><div class="n">%s</div><div class="s">%s</div></div></div>' % (
        rs.ico(KB_ICON[i]), E(x.short), E(x.summary)) for i, x in kb.items())
    body = ('<div class="row" style="justify-content:space-between;align-items:flex-start"><div><p class="lead" style="margin-top:0;font-size:15px">%s</p></div></div>'
            '<div style="margin-top:6px">%s</div><div style="margin-top:2px;font-size:12px;line-height:16px;color:#6E6E76">%s</div>') % (
        E(t["m.help.subtitle"]), rows, E(fmt(t["m.help.updated"], date=knowledge.last_updated(lang))))
    return frame(lang, t["m.help.title"], body)


def m_help_article(lang, tid="what-is-mercenary-spyware"):
    t = texts(lang)
    x = knowledge.load(lang)[tid]
    body = ('<h1 style="font-size:24px;line-height:30px">%s</h1><div class="row" style="margin:8px 0 12px;gap:8px;flex-wrap:wrap"><span class="pill gold">%s</span>'
            '<span class="pill">%s: %s</span></div><div class="art" style="position:relative">%s</div><div class="fade"></div>') % (
        E(x.title), E(fmt(t["m.help.article_updated"], date=x.updated)), E(t["m.help.sources"]), E(", ".join(x.sources)), rs.md(x.body))
    return frame(lang, t["m.help.title"], body)


def m_lists(lang, unknown=False):
    t = texts(lang)
    items = rs.list_items()
    if unknown:
        items = items[:2] + [rs.new_list_sample()]
    notice = ('<div class="card amber" style="margin-top:8px;padding:10px 14px"><div style="font-size:14px;line-height:19px;color:#F2C88A">%s</div></div>'
              % E(licences_text(lang, "licence.unchecked_notice"))) if licences.has_unchecked(items) else ""
    ct = lambda k, **kw: licences_text(lang, k, **kw)
    cards = ""
    for it in items:
        d = licences.describe(it, lang)
        pubs = "".join('<div style="font-size:14px;line-height:19px;color:#E8E2CC">%s</div>' % E(x) for x in d["publishers"])
        cards += ('<div class="card" style="padding:10px 14px;margin-bottom:8px"><div style="font-weight:600;font-size:15px;line-height:20px">%s</div>%s'
                  '<div style="font-size:14px;line-height:19px;color:#9C9CA3;margin-top:4px">%s: %s</div>'
                  '<div style="font-size:14px;line-height:19px;color:#6E6E76">%s %s · %s %s</div></div>') % (
            E(it["name"]), pubs, E(t["m.lists.hosted"]), E(d["hosted_under"]), E(t["m.lists.fetched"]), it["fetched"], E(t["m.lists.newest"]), it["newest"])
    exn, exp = rs.excluded_sample()
    ex = ('<div class="card amber" style="padding:10px 14px"><h3 style="font-size:15px">%s</h3><div style="font-size:14px;line-height:19px;color:#F2F2F2">%s</div></div>') % (
        E(ct("licence.excluded_title")), E(ct("licence.excluded_line", name=exn, publisher=exp, reason=ct("licence.reason_no_licence"))))
    body = ('<div class="scrl" style="bottom:0;top:12px"><p class="lead" style="margin-top:0;font-size:14px;line-height:19px">%s</p>%s<div style="margin-top:8px">%s</div>%s<div class="fade"></div></div>') % (
        E(t["m.lists.subtitle"]), notice, cards, ex)
    return frame(lang, t["m.lists.title"], body, sample=True)


def licences_text(lang, key, **kw):
    from pegasus_check.i18n import t as tt
    return tt(lang, key, **kw)


SCREENS = [("01-start", m_start), ("02-consent", m_consent), ("03-quick-check-running", m_running),
           ("04-result-nothing-suspicious", m_result_none), ("05-result-suspicious-entry", m_result_susp),
           ("06-help-home", m_help_home), ("07-help-article", m_help_article), ("08-indicator-lists", m_lists), ("08b-indicator-lists-update-notice", lambda l: m_lists(l, unknown=True))]

CHECK_JS = """<script>window.addEventListener('load',function(){
var b=document.querySelector('.body'),o=b.scrollHeight-b.clientHeight,tiny=[],mid={};
document.querySelectorAll('body *').forEach(function(e){var t=[].filter.call(e.childNodes,function(n){return n.nodeType==3&&n.textContent.trim()}).map(function(n){return n.textContent.trim()}).join(' ');
if(!t||e.closest('.dock'))return;var f=parseFloat(getComputedStyle(e).fontSize);if(f<12)tiny.push(f+':'+t.slice(0,30));else if(f<14){var k=f+' '+(e.className||e.tagName);mid[k]=(mid[k]||0)+1}});
document.body.setAttribute('data-check',JSON.stringify({overflow:o,tiny:tiny,mid:mid}))});</script>"""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    check = "--check" in sys.argv
    out = pathlib.Path(args[0]).resolve() if args else ROOT / "docs" / "screens" / "mobile"
    chrome = rs.find_chrome()
    work = pathlib.Path(tempfile.mkdtemp(prefix="pegasus-check-mobile-"))
    shutil.copytree(ROOT / "screens" / "fonts", work / "fonts")
    for lang in ("en", "de"):
        (out / lang).mkdir(parents=True, exist_ok=True)
        for name, fn in SCREENS:
            page = work / ("%s.%s.html" % (name, lang))
            page.write_text(fn(lang), encoding="utf-8")
            if check:
                chk = page.with_suffix(".check.html")
                chk.write_text(page.read_text(encoding="utf-8").replace("</body>", CHECK_JS + "</body>"), encoding="utf-8")
                dom = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--window-size=480,1040", "--virtual-time-budget=2500", "--dump-dom",
                                      "file:///" + str(chk).replace("\\", "/")], capture_output=True, text=True, timeout=120).stdout
                m = re.search(r"data-check='([^']*)'|data-check=\"([^\"]*)\"", dom)
                res = json.loads(html.unescape(m.group(1) or m.group(2))) if m else {}
                intended = name.startswith(("07", "02", "08"))          # the article and the consent list scroll, and fade out on purpose
                bad = res.get("tiny") or (res.get("overflow", 0) > 0 and not intended)
                print(("CHECK-FAIL " if bad else "check ok  ") + page.name, "overflow=%s" % res.get("overflow"), "tiny=%s" % res.get("tiny"),
                      "12-14px: %s" % ", ".join(sorted(res.get("mid", {}))))
                continue
            png = out / lang / ("%s.png" % name)
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2", "--window-size=480,1040",
                            "--virtual-time-budget=2500", "--screenshot=" + str(png), "file:///" + str(page).replace("\\", "/")],
                           check=True, capture_output=True, timeout=120)
            print("wrote", png.relative_to(out))
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
