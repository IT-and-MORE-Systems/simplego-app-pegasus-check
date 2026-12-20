#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Render the design proposal screens (laptop, 1440 x 900) to PNG, English and German.

The texts come from the engine's own tables (engine/pegasus_check/data/i18n and
shared/help), so the screens show exactly the words the App will use. The
data in the result screens is a sample, marked as such in the corner.

    python tools/fetch_fonts.py
    python tools/render_screens.py [OUT_DIR] [--chrome PATH]

Needs Google Chrome or Chromium for the headless screenshot.
"""
import html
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

from pegasus_check import knowledge, licences, wording                       # noqa: E402
from pegasus_check.i18n import t                                    # noqa: E402
from pegasus_check.results import (Alert, IndicatorUse, ModuleRun, Result, TimelineEntry,    # noqa: E402
                             VERDICT_NONE, VERDICT_SUSPICIOUS)

E = html.escape

ICON = {
    "phone": '<rect x="7" y="2.5" width="10" height="19" rx="2.4"/><path d="M11 18.4h2"/>',
    "scan": '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l5 5"/><path d="M8.5 11h5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    "book": '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v16H6.5A2.5 2.5 0 0 0 4 21.5z"/><path d="M4 5.5v16"/><path d="M9 8h7"/>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2.4"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "trash": '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
    "usb": '<path d="M12 3v13"/><circle cx="12" cy="19" r="2"/><path d="M12 9l-4 2.5V14M12 7l4 2.5V12"/><rect x="6.5" y="14" width="3" height="3"/><circle cx="16" cy="13" r="1.4"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
    "warn": '<path d="M12 3.5l9.5 17h-19z"/><path d="M12 10v5M12 17.8v.4"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2.4"/><path d="M3.5 7l8.5 6 8.5-6"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
}


def ico(name, cls=""):
    return '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" class="%s">%s</svg>' % (cls, ICON[name])


def stars(seed=7, n=150):
    rnd = random.Random(seed)
    out = []
    for _ in range(n):
        s = rnd.choice([1, 1, 1, 2, 2, 3])
        out.append('<i style="left:%.1fpx;top:%.1fpx;width:%dpx;height:%dpx;opacity:%.2f"></i>' % (
            rnd.uniform(0, 1440), rnd.uniform(0, 900), s, s, rnd.uniform(.12, .55)))
    return '<div class="stars">%s</div>' % "".join(out)


def mark(size=34):
    return ('<svg class="mark" width="%d" height="%d" viewBox="0 0 40 40"><defs><linearGradient id="mg" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0" stop-color="#f1d886"/><stop offset="1" stop-color="#b98f1f"/></linearGradient></defs>'
            '<circle cx="20" cy="20" r="17" fill="none" stroke="url(#mg)" stroke-width="2.4"/>'
            '<circle cx="20" cy="20" r="11" fill="none" stroke="#6b5517" stroke-width="1.2"/>'
            '<path d="M20 5v6M20 29v6M5 20h6M29 20h6" stroke="url(#mg)" stroke-width="2" stroke-linecap="round"/>'
            '<circle cx="20" cy="20" r="2.6" fill="#f1d886"/></svg>') % (size, size)


def scanner(size=300, sweep=None, alert=False, label=None):
    """The glass scanner ring: concentric rings, ticks, a gold sweep arc and a flare."""
    c = size / 2
    col1, col2 = ("#F2A23A", "#F2C88A") if alert else ("#d4af37", "#f1d886")
    ticks = []
    for i in range(72):
        import math
        a = i * 5 * math.pi / 180
        r1, r2 = c - 14, c - (22 if i % 6 == 0 else 18)
        ticks.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-opacity="%.2f" stroke-width="%d"/>' % (
            c + r1 * math.cos(a), c + r1 * math.sin(a), c + r2 * math.cos(a), c + r2 * math.sin(a), col2,
            .8 if i % 6 == 0 else .35, 2 if i % 6 == 0 else 1))
    arc = ""
    if sweep is not None:
        import math
        r = c - 40
        end = -math.pi / 2 + 2 * math.pi * sweep
        x0, y0 = c, c - r
        x1, y1 = c + r * math.cos(end), c + r * math.sin(end)
        arc = ('<path d="M%.1f %.1f A%.1f %.1f 0 %d 1 %.1f %.1f" fill="none" stroke="url(#sg)" stroke-width="7" stroke-linecap="round"/>' % (
            x0, y0, r, r, 1 if sweep > .5 else 0, x1, y1))
    rings = "".join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="%s" stroke-opacity="%.2f" stroke-width="%.1f"/>' % (
        c, c, rr, col2, op, w) for rr, op, w in ((c - 4, .5, 2), (c - 30, .22, 1), (c - 56, .3, 1.4), (c - 80, .18, 1), (c - 104, .26, 1.2)))
    phone = ('<g transform="translate(%.1f %.1f)" stroke="%s" fill="none" stroke-width="2.2" stroke-linecap="round">'
             '<rect x="-20" y="-34" width="40" height="68" rx="8"/><path d="M-6 26h12"/>'
             '<circle cx="0" cy="-8" r="9" stroke-opacity=".7"/><path d="M6.5 -1.5l7 7" stroke-opacity=".7"/></g>') % (c, c, col2)
    flare = ('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="1.6" fill="url(#fl)"/>' % (c, c, c + 40))
    return ('<svg width="%d" height="%d" viewBox="0 0 %d %d"><defs>'
            '<linearGradient id="sg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>'
            '<radialGradient id="gl" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="%s" stop-opacity=".16"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
            '<linearGradient id="fl" x1="0" x2="1"><stop offset="0" stop-color="%s" stop-opacity="0"/><stop offset=".5" stop-color="%s" stop-opacity=".9"/><stop offset="1" stop-color="%s" stop-opacity="0"/></linearGradient>'
            '</defs><circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#gl)"/>%s%s%s%s%s</svg>') % (
        size, size, size, size, col1, col2, col1, col1, col1, col2, col1, c, c, c, rings, "".join(ticks), arc, flare, phone)


def md(body):
    """A very small markdown renderer for our own help texts."""
    def inline(s):
        s = E(s)
        return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    out, blocks = [], re.split(r"\n\s*\n", body.strip())
    for b in blocks:
        lines = b.strip().splitlines()
        if lines[0].startswith("## "):
            out.append("<h3>%s</h3>" % inline(lines[0][3:]))
            lines = lines[1:]
            if not lines:
                continue
        if lines[0].startswith("|"):
            rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines if not re.match(r"^\|[-| ]+\|$", l)]
            head, rest = rows[0], rows[1:]
            out.append("<table><tr>%s</tr>%s</table>" % ("".join("<th>%s</th>" % inline(c) for c in head),
                       "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r) for r in rest)))
        elif re.match(r"^[-*] ", lines[0]):
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % inline(re.sub(r"^[-*] ", "", l)) for l in lines))
        elif re.match(r"^\d+\. ", lines[0]):
            out.append("<ol>%s</ol>" % "".join("<li>%s</li>" % inline(re.sub(r"^\d+\. ", "", l)) for l in lines))
        else:
            out.append("<p>%s</p>" % inline(" ".join(lines)))
    return "".join(out)


# ----------------------------------------------------------------------------
# sample data (marked as a sample on the screens)
# ----------------------------------------------------------------------------
LISTS = [  # real public list names and dates from the indicator update of 2026-12-19 (over Tor)
    ("NSO Group Pegasus Indicators of Compromise", "Amnesty International", "2026-12-19", "2024-01-26", 1549),
    ("Predator Spyware Indicators of Compromise", "Meta, Amnesty International, Citizen Lab, Cisco", "2026-12-19", "2023-09-26", 583),
    ("RCS Lab Spyware Indicators of Compromise", "Google, Lookout", "2026-12-19", "2022-06-23", 40),
    ("Candiru (DevilsTongue) Indicators of Compromise", "Citizen Lab, Microsoft", "2026-12-19", "2025-08-08", 125),
    ("Stalkerware Indicators of Compromise", "ECHAP", "2026-12-19", "2026-10-20", 6086),
    ("Robco Ultramob Indicators of Compromise", "mvt-indicators", "2026-12-19", "2026-12-03", 13),
]


def sample_result(verdict):
    inds = [IndicatorUse(n, [s], "0" * 64, f + "T08:00:00Z", nw, e) for n, s, f, nw, e in LISTS]
    mods = [ModuleRun(m, n, a) for m, n, a in (("sms", 412, 0), ("whatsapp", 3120, 0), ("safari_history", 1840, 0),
                                                ("datausage", 960, 0), ("tcc", 214, 0), ("global_preferences", 16, 0))]
    if verdict == VERDICT_SUSPICIOUS:
        mods[0] = ModuleRun("sms", 412, 1)
        al = [Alert("CRITICAL", "sms", "Found a known suspicious domain", "2026-11-14 09:12:41", True, "domains",
                    "Sample list", "badbadbad.example.org", "sample.stix2")]
        tl = [TimelineEntry("2026-11-14 09:12:41", "sms", "Link to badbadbad.example.org received", True),
              TimelineEntry("2026-11-14 09:12:44", "safari_history", "Page on badbadbad.example.org opened", True)]
    else:
        al, tl = [Alert("LOW", "datausage", "Missing process", "2026-10-02 18:01:00", False),
                  Alert("INFORMATIONAL", "global_preferences", "Lockdown mode enabled", "", False)], []
    return Result(1, "0123456789ab", "ios", "2026-12-19T09:40:00Z", "2026-12.17", "netns", verdict, inds, mods,
                  {"LOW": 1, "INDICATOR_MATCHES": len([a for a in al if a.indicator_match])}, al, tl, 3824, False)


# ----------------------------------------------------------------------------
# page frame
# ----------------------------------------------------------------------------
NAV = [("check", "scan"), ("history", "clock"), ("knowledge", "book"), ("indicators", "list")]


def frame(lang, active, main, overlay="", sample=False):
    # The system bar on top is a mock of the laptop host. The phone Dock (GO, bell, moon) is NOT drawn on
    # any Pegasus screen; if one ever shows it, it must be built from .simplego/briefings/dock-reference.md.
    nav = "".join('<a class="%s">%s<span>%s</span></a>' % ("on" if k == active else "", ico(i), E(t(lang, "nav." + k)))
                  for k, i in NAV)
    return ('<!doctype html><html lang="%s"><head><meta charset="utf-8"><link rel="stylesheet" href="theme.css"></head><body>'
            '%s<div class="screen"><div class="sysbar"><div><b>SimpleGo</b> &nbsp;·&nbsp; %s</div>'
            '<div class="r"><span><span class="dot"></span>Offline</span><span>2026-12-19</span></div></div>'
            '<div class="app"><div class="side"><div class="brand">%s<div><div class="n1">SimpleGo</div><div class="n2">Pegasus Check</div></div></div>'
            '<div class="nav">%s</div><div class="foot"><div class="off"><span class="dot"></span>%s</div>%s</div></div>'
            '<div class="main">%s%s</div></div></div>%s</body></html>') % (
        lang, stars(), E(t(lang, "app.name")), mark(), nav, E(t(lang, "app.offline_note")), E(t(lang, "app.version")),
        main, ('<div class="sample">%s</div>' % ("Sample data" if lang == "en" else "Beispieldaten")) if sample else "", overlay)


def crumbs(lang, items, on):
    return '<div class="crumbs">%s</div>' % ' <span>›</span> '.join(
        '<span class="%s">%s</span>' % ("on" if i == on else "", E(x)) for i, x in enumerate(items))


def stepper(lang, current):
    names = {"en": ["Consent", "Connect", "Check", "Result"], "de": ["Einwilligung", "Verbinden", "Prüfung", "Ergebnis"]}[lang]
    out = []
    for i, n in enumerate(names):
        cls = "on" if i == current else ("done" if i < current else "")
        out.append('<div class="s %s"><b>%s</b>%s</div>' % (cls, "✓" if i < current else i + 1, E(n)))
        if i < len(names) - 1:
            out.append('<div class="bar"></div>')
    return '<div class="stepper">%s</div>' % "".join(out)


# ----------------------------------------------------------------------------
# screens
# ----------------------------------------------------------------------------
def s_start(lang):
    lists = t(lang, "start.lists_line", fetched="2026-12-19", newest="2026-12-03")
    kb = knowledge.load(lang)
    topics = "".join("<li>%s</li>" % E(kb[i].short) for i in ("what-is-mercenary-spyware", "warning-signs", "protect-yourself", "after-a-suspicious-finding"))
    how = "".join('<div class="row" style="align-items:flex-start;gap:12px"><div class="num" style="width:30px;height:30px;border-radius:50%%;border:1px solid var(--goldline);color:var(--gold2);display:flex;align-items:center;justify-content:center;font-weight:600;flex:none">%d</div>'
                  '<div style="font-size:14.5px;color:var(--muted)">%s</div></div>' % (i, E(t(lang, "start.how_%d" % i))) for i in (1, 2, 3, 4))
    main = ('<div class="row" style="align-items:flex-start;gap:44px">'
            '<div style="flex:1"><div class="crumbs"><span class="on">%s</span></div><h1>%s</h1><p class="lead">%s</p>'
            '<div class="grid2" style="margin-top:28px">'
            '<div class="card gold tile"><div class="icobox">%s</div><div><h3>%s</h3><p>%s</p></div></div>'
            '<div class="card gold tile"><div class="icobox">%s</div><div><h3>%s</h3><p>%s</p></div></div></div>'
            '<div style="display:grid;grid-template-columns:1.5fr 1fr 1fr;gap:18px;margin-top:18px">'
            '<div class="card"><div class="row" style="gap:12px"><div class="icobox" style="width:40px;height:40px;border-radius:11px">%s</div><h3>%s</h3></div>'
            '<p style="margin-top:8px;font-size:14px">%s</p><ul style="margin:8px 0 0 20px;color:var(--text);font-size:14.5px">%s</ul></div>'
            '<div class="card"><h3>%s</h3><p>%s</p></div><div class="card"><h3>%s</h3><p>%s</p></div></div></div>'
            '<div style="flex:none;padding-top:6px">%s</div></div>'
            '<div class="rule" style="margin-top:20px"></div><h2 style="margin-top:0">%s</h2><div class="grid3" style="grid-template-columns:repeat(4,1fr);gap:22px">%s</div>'
            '<p style="margin-top:10px;color:var(--dim);font-size:14px;max-width:1000px">%s<br>%s</p>') % (
        E(t(lang, "nav.check")), E(t(lang, "start.title")), E(t(lang, "start.subtitle")),
        ico("phone"), E(t(lang, "start.card_ios")), E(t(lang, "start.card_ios_line")),
        ico("phone"), E(t(lang, "start.card_android")), E(t(lang, "start.card_android_line")),
        ico("book"), E(t(lang, "start.help_title")), E(t(lang, "start.help_line")), topics,
        E(t(lang, "start.history_title")), E(t(lang, "start.history_line", n=4)),
        E(t(lang, "start.lists_title")), E(lists), scanner(330),
        E(t(lang, "start.how_title")), how, E(t(lang, "start.for_whom")), E(t(lang, "app.independence")))
    return frame(lang, "check", main)


def s_consent(lang):
    items = ["data_owner", "what_is_read", "privacy", "where_kept", "how_deleted", "limits", "own_free_choice"]
    rows = "".join('<div class="chk"><div class="box on">%s</div><div><div class="h">%s</div><div class="d">%s</div></div></div>' % (
        ico("check"), E(t(lang, "consent." + k)), E(t(lang, "consent.%s_text" % k))) for k in items)
    who = ('<div class="card" style="margin-top:14px;padding:12px 22px"><div class="row" style="gap:28px"><b style="font-size:15px">%s</b>'
           '<div class="row" style="gap:10px"><span class="radio on"></span><span style="font-size:15px">%s</span></div>'
           '<div class="row" style="gap:10px"><span class="radio"></span><span style="font-size:15px;color:var(--muted)">%s</span></div></div></div>') % (
        E(t(lang, "consent.who_title")), E(t(lang, "consent.who_user")), E(t(lang, "consent.who_owner_only")))
    main = (stepper(lang, 0) + '<h1>%s</h1><p class="lead" style="max-width:1000px;margin-top:6px;font-size:16px">%s</p>'
            '<div class="card cols" style="margin-top:14px;padding:2px 28px">%s</div>%s'
            '<div class="row" style="margin-top:12px"><div class="box on">%s</div><div style="font-size:15.5px">%s</div></div>'
            '<div class="row" style="margin-top:14px"><span class="btn ghost">%s</span><span class="btn gold">%s</span><div class="sp"></div>'
            '<div style="color:var(--dim);font-size:14px;max-width:560px">%s</div></div>') % (
        E(t(lang, "consent.title")), E(t(lang, "consent.intro")), rows, who, ico("check"), E(t(lang, "consent.owner_present")),
        E(t(lang, "common.back")), E(t(lang, "consent.start")), E(t(lang, "consent.license_note")))
    return frame(lang, "check", main)


def _steps(lang, keys, done=0):
    return "".join('<div class="step %s"><div class="num">%s</div><div class="x">%s</div></div>' % (
        "done" if i < done else ("" if i == done else "dim"), "✓" if i < done else i + 1, E(t(lang, k))) for i, k in enumerate(keys))


def s_connect_ios(lang):
    keys = ["connect_ios.step_cable", "connect_ios.step_trust", "connect_ios.step_password", "connect_ios.step_backup"]
    main = (stepper(lang, 1) + '<h1>%s</h1><div class="row" style="align-items:flex-start;gap:40px;margin-top:18px">'
            '<div style="flex:1"><div class="card" style="padding:10px 26px">%s</div>'
            '<div style="margin-top:20px"><div class="label">%s</div><div class="field row"><span>••••••••••••</span><div class="sp"></div><span class="pill">%s</span></div></div>'
            '<div class="row" style="margin-top:22px"><span class="btn ghost">%s</span><span class="btn gold">%s</span></div></div>'
            '<div style="flex:none;width:400px;text-align:center"><div class="card gold" style="padding:26px"><div style="display:flex;justify-content:center;gap:10px;align-items:center">%s%s%s</div>'
            '<div style="margin-top:14px" class="row"><span class="dot" style="margin:0"></span><b>%s</b></div>'
            '<p class="t" style="text-align:left;margin-top:14px;font-size:14px">%s</p></div></div></div>') % (
        E(t(lang, "connect_ios.title")), _steps(lang, keys, 1), E(t(lang, "connect_ios.password_label")),
        "Min. 8" if lang == "en" else "Mind. 8", E(t(lang, "common.back")), E(t(lang, "connect_ios.start_backup")),
        '<div class="icobox" style="width:70px;height:70px">%s</div>' % ico("phone"), '<span style="color:var(--gold)">- - -</span>',
        '<div class="icobox" style="width:70px;height:70px">%s</div>' % ico("usb"),
        E(t(lang, "connect_ios.status_found")), E(t(lang, "connect_ios.note")))
    return frame(lang, "check", main)


def s_connect_android(lang):
    keys = ["connect_android.step_debug", "connect_android.step_cable", "connect_android.step_allow",
            "connect_android.step_backup", "connect_android.step_collect", "connect_android.step_after"]
    opts = "".join('<div class="chk" style="padding:11px 0"><div class="box %s">%s</div><div class="d" style="color:var(--text);font-size:15px;margin-top:0">%s</div></div>' % (
        "on" if on else "", ico("check") if on else "", E(t(lang, k))) for k, on in
        (("connect_android.opt_sms", True), ("connect_android.opt_intrusion", False), ("connect_android.opt_browser", False)))
    main = (stepper(lang, 1) + '<h1>%s</h1><div class="row" style="align-items:flex-start;gap:36px;margin-top:14px">'
            '<div style="flex:1.1"><div class="card" style="padding:4px 26px">%s</div></div>'
            '<div style="flex:1"><div class="card" style="padding:8px 26px">%s</div>'
            '<div class="card gold" style="margin-top:16px;padding:16px 22px"><div class="row"><span class="dot" style="margin:0"></span><b>%s</b></div><p class="t" style="font-size:14px;margin-top:6px">%s</p></div>'
            '<div class="row" style="margin-top:20px"><span class="btn ghost">%s</span><span class="btn gold">%s</span></div></div></div>') % (
        E(t(lang, "connect_android.title")), _steps(lang, keys, 0), opts, E(t(lang, "connect_android.status_found")),
        E(t(lang, "connect_android.note")), E(t(lang, "common.back")), E(t(lang, "connect_android.start_collect")))
    return frame(lang, "check", main)


def s_progress(lang):
    st = [("progress.stage_collect", 2), ("progress.stage_open", 2), ("progress.stage_compare", 1), ("progress.stage_write", 0), ("progress.stage_wipe", 0)]
    rows = ""
    for k, state in st:
        txt = t(lang, k, entries="11,645") if "compare" in k else t(lang, k)
        rows += '<div class="step %s"><div class="num">%s</div><div class="x">%s%s</div></div>' % (
            "done" if state == 2 else ("" if state == 1 else "dim"), "✓" if state == 2 else ("•" if state == 1 else ""), E(txt),
            ' <span class="pill gold" style="margin-left:10px">63 %</span>' if state == 1 else "")
    main = (stepper(lang, 2) + '<div class="row" style="gap:54px;align-items:center"><div style="flex:1"><h1>%s</h1>'
            '<div class="progress" style="margin:24px 0 14px"><i style="width:63%%"></i></div>'
            '<div class="card" style="padding:8px 26px;margin-top:10px">%s</div>'
            '<p class="t" style="margin-top:16px;color:var(--muted)">%s</p>'
            '<p class="t" style="margin-top:6px;color:var(--dim);font-size:14px">%s</p>'
            '<div class="row" style="margin-top:20px"><span class="btn danger">%s</span></div></div>'
            '<div style="flex:none">%s</div></div>') % (
        E(t(lang, "progress.title")), rows, E(t(lang, "progress.offline")),
        E(t(lang, "progress.lists", fetched="2026-12-19", newest="2026-12-03")), E(t(lang, "progress.cancel")),
        scanner(360, sweep=.63))
    return frame(lang, "check", main)


def _lists_table(lang, rows=4):
    body = "".join("<tr><td>%s</td><td class='m'>%s</td><td class='m nw'>%s</td><td class='m nw'>%s</td></tr>" % (
        E(n), E(s), f, nw) for n, s, f, nw, e in LISTS[:rows])
    return "<table><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr>%s</table>" % (
        E(t(lang, "indicators.col_name")), E(t(lang, "indicators.col_source")), E(t(lang, "indicators.col_fetched")),
        E(t(lang, "indicators.col_newest")), body)


def s_result_none(lang):
    r = sample_result(VERDICT_NONE)
    w = wording.render(r, lang)
    chips = "".join('<span class="pill">%s <b style="color:var(--text);margin-left:4px">%s</b></span>' % (
        E(wording.module_label(lang, m.module)), "{:,}".format(m.records)) for m in r.modules)
    main = ('<div class="row" style="gap:40px;align-items:center"><div style="flex:none;width:200px;text-align:center">%s</div>'
            '<div style="flex:1"><div class="pill gold">%s</div><h1 style="margin-top:10px;font-size:42px"><span class="g">%s</span></h1>'
            '<p class="lead" style="font-size:16.5px">%s</p>'
            '<div class="row" style="margin-top:16px"><span class="btn gold">%s</span><span class="btn ghost">%s</span><span class="btn danger">%s</span></div></div></div>'
            '<div class="grid2" style="margin-top:20px;gap:20px">'
            '<div class="card gold" style="padding:18px 22px"><h3>%s</h3><p>%s</p></div>'
            '<div class="card" style="padding:18px 22px"><h3>%s</h3><p>%s</p><p style="margin-top:6px">%s</p><p style="margin-top:6px">%s</p></div></div>'
            '<div class="card" style="margin-top:20px;padding:16px 22px"><div class="row"><h3 style="margin:0">%s</h3><span style="color:var(--dim);font-size:14px">%s</span></div>'
            '<div class="row" style="flex-wrap:wrap;gap:8px;margin:12px 0 4px">%s</div></div>'
            '<div class="card" style="margin-top:16px;padding:14px 22px 6px"><div class="row"><h3>%s</h3><span style="color:var(--dim);font-size:14px">%s</span></div>%s</div>') % (
        scanner(180), E(w["checked_line"]), E(w["headline"]), E(w["lead"]),
        E(t(lang, "result_none.btn_help")), E(t(lang, "result_none.btn_save")), E(t(lang, "result_none.btn_delete")),
        E(t(lang, "result_none.not_proof_title")), E(w["not_proof"]),
        E(t(lang, "result_none.next_title")), E(w["next"][0]), E(w["next"][1]), E(w["next"][2]),
        E(t(lang, "result.checked")), E(w["mvt_line"]), chips,
        E(t(lang, "indicators.title")), E(w["lists_line"]), _lists_table(lang, 2))
    return frame(lang, "check", main, sample=True)


LEVEL = {"en": "CRITICAL", "de": "KRITISCH"}


def s_result_susp(lang):
    r = sample_result(VERDICT_SUSPICIOUS)
    w = wording.render(r, lang)
    found = "".join('<div class="row" style="padding:8px 0"><span class="pill alert">%s</span><div style="font-size:15px">%s</div></div>' % (LEVEL[lang], E(x)) for x in w["found"])
    tl = "".join('<div class="row" style="font-size:14px;color:var(--muted);padding:3px 0"><span style="color:var(--gold2);width:150px">%s</span><span>%s</span></div>' % (
        E(x.time), E(x.message)) for x in r.timeline)
    now = "".join('<div class="step" style="padding:9px 0"><div class="num" style="border-color:var(--alertline);color:#F2C88A">%d</div><div class="x" style="font-size:15px">%s</div></div>' % (i + 1, E(x)) for i, x in enumerate(w["now"]))
    experts = ""
    for k in ("amnesty", "accessnow", "rsf"):
        experts += '<div class="card gold" style="padding:14px 20px"><h3 style="font-size:16px">%s</h3><p style="font-size:14px">%s</p></div>' % (
            E(t(lang, "result_susp.help_" + k)), E(t(lang, "result_susp.help_%s_line" % k)))
    main = ('<div class="row" style="gap:36px;align-items:center"><div style="flex:none;width:170px;text-align:center">%s</div>'
            '<div style="flex:1"><div class="pill alert">%s</div><h1 style="margin-top:8px;font-size:38px;color:#F2C88A">%s</h1><p class="lead" style="font-size:15.5px;margin-top:6px">%s</p></div></div>'
            '<div class="grid2" style="margin-top:16px;gap:18px"><div>'
            '<div class="card alert" style="padding:12px 22px"><h3 style="font-size:16px">%s</h3>%s<div style="margin-top:4px">%s</div></div>'
            '<div class="card" style="margin-top:14px;padding:12px 22px"><h3 style="font-size:16px">%s</h3><p style="font-size:14px">%s</p></div></div>'
            '<div class="card" style="padding:6px 22px"><h3 style="font-size:16px;margin-top:10px">%s</h3>%s</div></div>'
            '<h2 style="margin:16px 0 8px">%s</h2><div class="grid3" style="gap:14px">%s</div>'
            '<p class="t" style="font-size:14px;margin-top:8px;color:var(--dim)">%s</p>') % (
        scanner(170, alert=True), E(w["checked_line"]), E(w["headline"]), E(w["lead"]),
        E(t(lang, "result_susp.found_title")), found, tl,
        E(t(lang, "result_susp.meaning_title")), E(w["meaning"]),
        E(t(lang, "result_susp.now_title")), now, E(t(lang, "result_susp.help_title")), experts, E(t(lang, "result_susp.help_note")))
    return frame(lang, "check", main, sample=True)


def s_history(lang, overlay=""):
    data = [("2026-12-19  09:40", "ios", VERDICT_NONE, "2026-12-03"), ("2026-12-11  17:05", "android", VERDICT_NONE, "2026-12-03"),
            ("2026-11-14  21:18", "ios", VERDICT_SUSPICIOUS, "2026-10-20"), ("2026-09-02  08:22", "android", VERDICT_NONE, "2026-08-08")]
    rows = ""
    for d, p, v, nw in data:
        pill = ('<span class="pill alert">%s</span>' % E(t(lang, "history.res_susp"))) if v == VERDICT_SUSPICIOUS else ('<span class="pill gold">%s</span>' % E(t(lang, "history.res_none")))
        rows += "<tr><td>%s</td><td>%s</td><td>%s</td><td class='m'>%s</td><td style='text-align:right'><span class='btn ghost' style='padding:7px 18px;font-size:14px'>%s</span> <span class='btn ghost' style='padding:7px 14px'>%s</span></td></tr>" % (
            d, E(t(lang, "common." + ("iphone" if p == "ios" else "android"))), pill, E(t(lang, "history.lists_cell", newest=nw)),
            E(t(lang, "common.open")), ico("trash").replace("<svg", '<svg width="16" height="16" stroke="#E8857B"'))
    main = ('<div class="crumbs"><span class="on">%s</span></div><h1>%s</h1><p class="lead">%s</p>'
            '<div class="card" style="margin-top:26px;padding:12px 18px"><table><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th><th></th></tr>%s</table></div>'
            '<div class="row" style="margin-top:20px"><span class="pill">%s %s</span><div class="sp"></div><span class="btn danger">%s</span></div>') % (
        E(t(lang, "nav.history")), E(t(lang, "history.title")), E(t(lang, "history.local_note")), E(t(lang, "history.col_date")),
        E(t(lang, "history.col_phone")), E(t(lang, "history.col_result")), E(t(lang, "history.col_lists")), rows,
        ico("lock").replace("<svg", '<svg width="15" height="15" stroke="currentColor"'), E(t(lang, "app.offline_note")),
        E(t(lang, "history.btn_delete_all")))
    return frame(lang, "history", main, overlay=overlay, sample=True)


def s_delete(lang):
    items = "".join('<div class="row" style="padding:6px 0"><span style="color:var(--red)">%s</span><span style="font-size:16px">%s</span></div>' % (
        ico("trash").replace("<svg", '<svg width="18" height="18" stroke="currentColor"'), E(t(lang, k)))
        for k in ("delete.item_result", "delete.item_key", "delete.item_data", "delete.item_history"))
    ov = ('<div class="scrim"></div><div class="dialog"><div class="row"><div class="icobox" style="border-color:var(--redline);background:var(--redbg)">%s</div>'
          '<div><h1 style="font-size:28px">%s</h1><p class="t" style="color:var(--muted)">%s</p></div></div>'
          '<div style="margin:18px 0 8px">%s</div><p class="t" style="font-size:14px;color:var(--muted)">%s</p>'
          '<p class="t" style="font-size:14px;color:var(--dim);margin-top:8px">%s</p>'
          '<div style="margin-top:18px"><div class="label">%s</div><div class="field"><span>%s</span></div></div>'
          '<div class="row" style="margin-top:22px"><span class="btn ghost">%s</span><div class="sp"></div><span class="btn danger">%s</span></div></div>') % (
        ico("trash").replace("<svg", '<svg style="stroke:#E8857B"'), E(t(lang, "delete.title")), E(t(lang, "delete.lead")), items,
        E(t(lang, "delete.not_deleted")), E(t(lang, "delete.ssd_note")), E(t(lang, "delete.confirm_label")),
        E(t(lang, "delete.confirm_word")), E(t(lang, "common.cancel")), E(t(lang, "delete.btn_delete")))
    return s_history(lang, overlay=ov)


# sample rows for the lists page: real list names, publishers and hosts of MVT's index (checked 2026-12-20), sample dates
LIST_PAGE = [("NSO Group Pegasus Indicators of Compromise", "2026-12-19", "2024-01-26", 1549),
             ("Predator Spyware Indicators of Compromise", "2026-12-19", "2023-09-26", 583),
             ("RCS Lab Spyware Indicators of Compromise", "2026-12-19", "2022-06-23", 40),
             ("Stalkerware Indicators of Compromise", "2026-12-19", "2026-10-20", 6086)]


def list_items():
    """Manifest-like items for the sample rows, built from the index we checked."""
    idx = {i["name"]: i for i in licences.table()["index_checked"]}
    out = []
    for name, fetched, newest, entries in LIST_PAGE:
        i = idx[name]
        out.append({"name": name, "sources": i["sources"], "url": "https://raw.githubusercontent.com/%s/main/%s" % (i["host"], i["path"]),
                    "fetched": fetched, "newest": newest, "entries": entries})
    return out


def excluded_sample():
    i = next(x for x in licences.table()["index_checked"] if "Zimperium" in x["sources"])
    return i["name"], "Zimperium"


def new_list_sample():
    """A list that was added to MVT's index after our table was made: its publisher and host are not in the table."""
    return {"name": "New Spyware Indicators of Compromise (example)", "sources": ["Some New Lab"],
            "url": "https://raw.githubusercontent.com/example-lab/new-iocs/main/new.stix2", "fetched": "2026-12-19", "newest": "2026-12-15", "entries": 87}


def unchecked_notice_html(lang):
    return ('<div class="card alert" style="margin-top:14px;padding:12px 20px"><div style="font-size:15px;color:#F2C88A">%s</div></div>'
            % E(t(lang, "licence.unchecked_notice")))


def s_indicators(lang, unknown=False):
    items = list_items()
    if unknown:
        items = items[:2] + [new_list_sample()]
    notice = unchecked_notice_html(lang) if licences.has_unchecked(items) else ""
    rows = ""
    for it in items:
        d = licences.describe(it, lang)
        pubs = "".join("<div>%s</div>" % E(x) for x in d["publishers"])
        rows += ("<tr><td><div>%s</div><div style='color:var(--dim);font-size:14px;margin-top:3px'>%s %s &nbsp;·&nbsp; %s %s</div></td>"
                 "<td class='m'>%s</td><td class='m'>%s</td><td class='m' style='text-align:right'>%s</td></tr>") % (
            E(it["name"]), E(t(lang, "indicators.col_fetched")), it["fetched"], E(t(lang, "indicators.col_newest")), it["newest"], pubs,
            E(d["hosted_under"]), "{:,}".format(it["entries"]))
    ex_name, ex_pub = excluded_sample()
    ex = ('<div class="card" style="margin-top:14px;padding:12px 20px"><div class="row"><b style="font-size:15px">%s</b></div>'
          '<div style="margin-top:4px;font-size:14px;color:var(--muted)">%s</div></div>') % (
        E(t(lang, "licence.excluded_title")), E(t(lang, "licence.excluded_line", name=ex_name, publisher=ex_pub, reason=t(lang, "licence.reason_no_licence"))))
    main = ('<div class="crumbs"><span class="on">%s</span></div><div class="row"><div><h1>%s</h1><p class="lead" style="margin-top:6px;font-size:16px">%s</p></div><div class="sp"></div>'
            '<div style="text-align:right"><span class="pill gold"><span class="dot" style="margin-right:6px"></span>%s</span><div style="height:10px"></div><span class="btn gold">%s</span></div></div>'
            '%s<div class="card" style="margin-top:14px;padding:8px 18px"><table><tr><th>%s</th><th>%s</th><th>%s</th><th style="text-align:right">%s</th></tr>%s</table></div>%s'
            '<p class="t" style="margin-top:10px;color:var(--dim);font-size:14px;max-width:1000px">%s</p>') % (
        E(t(lang, "nav.indicators")), E(t(lang, "indicators.title")), E(t(lang, "indicators.subtitle")), E(t(lang, "indicators.tor_ok")),
        E(t(lang, "indicators.update")), notice, E(t(lang, "indicators.col_name")), E(t(lang, "licence.col_publishers")), E(t(lang, "licence.hosted_under")),
        E(t(lang, "indicators.col_entries")), rows, ex, E(t(lang, "indicators.limits")))
    return frame(lang, "indicators", main, sample=True)


KB_ICONS = {"what-is-mercenary-spyware": "shield", "zero-click": "phone", "who-is-targeted": "scan", "warning-signs": "warn",
            "protect-yourself": "lock", "what-the-check-does": "list", "what-it-can-and-cannot-find": "info",
            "after-a-suspicious-finding": "mail", "glossary": "book", "faq": "info"}


def s_kb_home(lang):
    texts = knowledge.load(lang)
    tiles = "".join('<div class="card %s" style="padding:14px 16px"><div class="icobox" style="width:40px;height:40px;border-radius:12px">%s</div>'
                    '<h3 style="font-size:16.5px;line-height:1.25;margin-top:8px">%s</h3><p style="font-size:14px;margin-top:10px">%s</p>'
                    '<div style="margin-top:10px;font-size:12px;color:var(--dim)">%s</div></div>' % (
        "gold" if i in ("after-a-suspicious-finding", "what-it-can-and-cannot-find") else "", ico(KB_ICONS[i]),
        E(x.short), E(x.summary), E(t(lang, "common.updated", date=x.updated))) for i, x in texts.items())
    main = ('<div class="crumbs"><span class="on">%s</span></div><div class="row"><div><h1>%s</h1><p class="lead">%s</p></div><div class="sp"></div>'
            '<span class="pill gold">%s</span></div><div class="grid5" style="margin-top:22px;grid-template-columns:repeat(5,1fr);gap:14px">%s</div>'
            '<p class="t" style="margin-top:14px;color:var(--dim);font-size:14px">%s &nbsp;·&nbsp; docs/SOURCES.md</p>') % (
        E(t(lang, "nav.knowledge")), E(t(lang, "kb.title")), E(t(lang, "kb.subtitle")),
        E(t(lang, "kb.last_updated", date=knowledge.last_updated(lang))), tiles, E(t(lang, "kb.not_advice")))
    return frame(lang, "knowledge", main)


def _kb_shell(lang, active_id, content):
    texts = knowledge.load(lang)
    toc = "".join('<a class="%s">%s</a>' % ("on" if i == active_id else "", E(x.short)) for i, x in texts.items())
    return ('<div class="crumbs"><span>%s</span><span>›</span><span class="on">%s</span></div>'
            '<div class="row" style="align-items:flex-start;gap:40px;flex:1;min-height:0"><div class="toc" style="flex:none;width:300px;padding-top:6px">%s</div>'
            '<div style="flex:1;min-width:0;position:relative;overflow:hidden;height:690px">%s<div class="fade"></div></div></div>') % (
        E(t(lang, "nav.knowledge")), E(texts[active_id].short), toc, content)


def s_kb_article(lang, tid, shorten=None):
    x = knowledge.load(lang)[tid]
    srcs = ", ".join(x.sources)
    content = ('<h1 style="font-size:30px">%s</h1><div class="meta"><span class="pill gold">%s</span><span class="pill">%s: %s</span></div>'
               '<div class="art">%s</div>') % (E(x.title), E(t(lang, "common.updated", date=x.updated)), E(t(lang, "common.sources")), E(srcs), md(x.body))
    return frame(lang, "knowledge", _kb_shell(lang, tid, content))


def s_kb_glossary(lang):
    x = knowledge.load(lang)["glossary"]
    ents = x.entries()
    half = (len(ents) + 1) // 2

    def col(es):
        return "<dl class='gl'>%s</dl>" % "".join("<dt>%s</dt><dd>%s</dd>" % (E(h), E(b)) for h, b in es)
    content = ('<h1 style="font-size:30px">%s</h1><div class="meta"><span class="pill gold">%s</span></div>'
               '<div class="grid2" style="gap:36px"><div>%s</div><div>%s</div></div>') % (
        E(x.title), E(t(lang, "common.updated", date=x.updated)), col(ents[:half]), col(ents[half:]))
    return frame(lang, "knowledge", _kb_shell(lang, "glossary", content))


def s_kb_faq(lang):
    x = knowledge.load(lang)["faq"]
    qa = "".join('<div class="card" style="padding:14px 20px;margin-bottom:10px"><h3 style="font-size:16px;color:var(--gold2)">%s</h3><p style="font-size:14.5px;color:#cfcfd4">%s</p></div>' % (
        E(h), E(b)) for h, b in x.entries()[:5])
    content = ('<h1 style="font-size:30px">%s</h1><div class="meta"><span class="pill gold">%s</span></div>%s') % (
        E(x.title), E(t(lang, "common.updated", date=x.updated)), qa)
    return frame(lang, "knowledge", _kb_shell(lang, "faq", content))


SCREENS = [
    ("01-start", s_start), ("02-consent", s_consent), ("03-connect-iphone", s_connect_ios),
    ("04-connect-android", s_connect_android), ("05-progress", s_progress),
    ("06-result-no-known-traces", s_result_none), ("07-result-suspicious-trace", s_result_susp),
    ("08-history", s_history), ("09-delete", s_delete), ("10-indicator-lists", s_indicators), ("10b-indicator-lists-update-notice", lambda l: s_indicators(l, unknown=True)),
    ("11-help-home", s_kb_home),
    ("12-help-what-is-mercenary-spyware", lambda l: s_kb_article(l, "what-is-mercenary-spyware")),
    ("13-help-protect-yourself", lambda l: s_kb_article(l, "protect-yourself")),
    ("14-help-what-it-can-and-cannot-find", lambda l: s_kb_article(l, "what-it-can-and-cannot-find")),
    ("15-help-after-a-suspicious-finding", lambda l: s_kb_article(l, "after-a-suspicious-finding")),
    ("16-help-glossary", s_kb_glossary), ("17-help-faq", s_kb_faq),
]


CHECK_JS = """<script>window.addEventListener('load',function(){
var m=document.querySelector('.main'),o=m?m.scrollHeight-m.clientHeight:0,tiny=[],mid={};
document.querySelectorAll('body *').forEach(function(e){var t=[].filter.call(e.childNodes,function(n){return n.nodeType==3&&n.textContent.trim()}).map(function(n){return n.textContent.trim()}).join(' ');
if(!t)return;var f=parseFloat(getComputedStyle(e).fontSize);if(f<12)tiny.push(f+':'+t.slice(0,30));else if(f<14){var k=f+' '+(e.className||e.tagName);mid[k]=(mid[k]||0)+1}});
document.body.setAttribute('data-check',JSON.stringify({overflow:o,tiny:tiny,mid:mid}))});</script>"""


def run_check(chrome, page):
    """Overflow of the main area and font sizes below the limits (12 px small print, 14 px body)."""
    import json as _json
    html_text = page.read_text(encoding="utf-8").replace("</body>", CHECK_JS + "</body>")
    chk = page.with_suffix(".check.html")
    chk.write_text(html_text, encoding="utf-8")
    out = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--window-size=1440,900", "--virtual-time-budget=2500",
                          "--dump-dom", "file:///" + str(chk).replace("\\", "/")], capture_output=True, text=True, timeout=120).stdout
    m = re.search(r"data-check='([^']*)'|data-check=\"([^\"]*)\"", out)
    raw = html.unescape(m.group(1) or m.group(2)) if m else "{}"
    return _json.loads(raw)


def find_chrome(arg=None):
    cands = [arg, os.environ.get("CHROME"), shutil.which("google-chrome"), shutil.which("chromium"),
             os.path.join(os.environ.get("ProgramFiles", ""), "Google", "Chrome", "Application", "chrome.exe"),
             os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Google", "Chrome", "Application", "chrome.exe")]
    for c in cands:
        if c and os.path.exists(c):
            return c
    raise SystemExit("Chrome or Chromium not found (use --chrome PATH)")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    chrome = find_chrome(sys.argv[sys.argv.index("--chrome") + 1] if "--chrome" in sys.argv else None)
    if "--chrome" in sys.argv:
        args = [a for a in args if a != chrome]
    out = (pathlib.Path(args[0]).resolve() if args else ROOT / "docs" / "screens")
    out.mkdir(parents=True, exist_ok=True)
    work = pathlib.Path(tempfile.mkdtemp(prefix="pegasus-check-screens-"))
    shutil.copy(ROOT / "screens" / "theme.css", work / "theme.css")
    shutil.copytree(ROOT / "screens" / "fonts", work / "fonts")
    only = [a for a in sys.argv if a.startswith("--only=")]
    for name, fn in SCREENS:
        if only and only[0][7:] not in name:
            continue
        for lang in ("en", "de"):
            page = work / ("%s.%s.html" % (name, lang))
            page.write_text(fn(lang), encoding="utf-8")
            if "--check" in sys.argv:
                res = run_check(chrome, page)
                bad = res.get("tiny") or (res.get("overflow", 0) > 0 and not name[:2] in ("11", "12", "13", "14", "15", "16", "17"))
                print(("CHECK-FAIL " if bad else "check ok  ") + page.name, "overflow=%s" % res.get("overflow"), "tiny=%s" % res.get("tiny"),
                      "12-14px: %s" % ", ".join(sorted(res.get("mid", {}))))
                continue
            png = out / ("%s.%s.png" % (name, lang))
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                            "--window-size=1440,900", "--virtual-time-budget=2500", "--screenshot=" + str(png),
                            "file:///" + str(page).replace("\\", "/")], check=True, capture_output=True, timeout=120)
            print("wrote", png.name)
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
