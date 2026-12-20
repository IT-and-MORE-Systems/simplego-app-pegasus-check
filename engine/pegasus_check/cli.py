# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Command line: the engine's interface for the screens and for scripts.
Every command prints one JSON document on stdout.

There is deliberately no flag that skips, pre-answers or hides the consent
step, and no silent or remote option anywhere."""
import argparse
import getpass
import json
import os
import sys

from . import __version__, indicators, knowledge, licences, wording
from .acquire import detect_tools
from .checks import CheckStore
from .consent import ITEMS
from .errors import PegasusError
from .mvtrun import MvtRuntime, pins
from .paths import Layout, home
from .torfetch import TorFetcher
from .vault import Vault


def _passphrase():
    p = os.environ.get("PEGASUS_CHECK_PASSPHRASE")
    return p if p else getpass.getpass("Vault passphrase: ")


def _store(args):
    layout = Layout(home())
    layout.ensure()
    if Vault.exists(layout):
        vault = Vault.unlock(layout, _passphrase())
    else:
        vault = Vault.create(layout, _passphrase())
    rt = MvtRuntime(args.mvt_venv) if args.mvt_venv else None
    return layout, CheckStore(layout, vault, runtime=rt)


def _out(obj):
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def build_parser():
    ap = argparse.ArgumentParser(prog="pegasus_check", description="SimpleGo Pegasus Check engine (alpha)")
    ap.add_argument("--version", action="version", version=__version__)
    ap.add_argument("--mvt-venv", default=os.environ.get("PEGASUS_CHECK_MVT_VENV"),
                    help="folder of the pinned MVT environment")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status", help="pins, tools, indicator lists")
    k = sub.add_parser("knowledge", help="the offline knowledge section")
    k.add_argument("what", choices=["list", "show"])
    k.add_argument("id", nargs="?")
    k.add_argument("--lang", default="en", choices=["en", "de"])
    i = sub.add_parser("indicators", help="public indicator lists")
    i.add_argument("what", choices=["update", "list"])
    i.add_argument("--socks", default="127.0.0.1:9050", help="Tor SOCKS5 address")
    i.add_argument("--include-list", action="append", default=[], metavar="NAME",
                   help="take a list that is left out of the default set (its publisher states no licence), by name")
    i.add_argument("--lang", default="en", choices=["en", "de"])
    c = sub.add_parser("check", help="one check")
    cs = c.add_subparsers(dest="step", required=True)
    n = cs.add_parser("new")
    n.add_argument("--platform", choices=["ios", "android"], required=True)
    n.add_argument("--lang", default="en", choices=["en", "de"])
    co = cs.add_parser("consent", help="the person who uses the phone confirms, item by item")
    co.add_argument("id")
    co.add_argument("--accept", required=True, help="comma list of: " + ",".join(ITEMS))
    co.add_argument("--confirmed-by", required=True, choices=["user", "device-owner-only"],
                    help="who confirms: the person who uses the phone, or someone who only owns or manages it "
                         "(the second is refused: the user must agree)")
    co.add_argument("--present", action="store_true",
                    help="the person who uses the phone is here and confirms this personally")
    an = cs.add_parser("analyze")
    an.add_argument("id")
    an.add_argument("--input", required=True)
    an.add_argument("--keep-data", action="store_true", help="keep the output sealed for an expert")
    sh = cs.add_parser("show")
    sh.add_argument("id")
    sh.add_argument("--lang", default="en", choices=["en", "de"])
    sub.add_parser("history")
    d = sub.add_parser("delete", help="delete everything from a check")
    d.add_argument("id", nargs="?")
    d.add_argument("--all", action="store_true")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "status":
            layout = Layout(home())
            man = indicators.load_manifest(layout)
            _out({"version": __version__, "pins": {k: pins()[k].get("version") for k in ("mvt", "pymobiledevice3", "androidqf")},
                  "tools": detect_tools(), "indicators": indicators.summary(man),
                  "knowledge_updated": knowledge.last_updated("en")})
        elif args.cmd == "knowledge":
            if args.what == "list":
                _out(knowledge.index(args.lang))
            else:
                t = knowledge.load(args.lang)[args.id]
                _out({"id": t.id, "title": t.title, "updated": t.updated, "sources": t.sources, "body": t.body})
        elif args.cmd == "indicators":
            layout = Layout(home())
            if args.what == "update":
                host, _, port = args.socks.partition(":")
                man = indicators.update(layout, TorFetcher((host, int(port))), include=args.include_list)
                _out(indicators.summary(man))
            else:
                man = indicators.load_manifest(layout)
                if man:
                    man = dict(man, items=[dict(i, **licences.describe(i, args.lang)) for i in man["items"]])
                _out(man)
        elif args.cmd == "check":
            layout, store = _store(args)
            if args.step == "new":
                _out({"id": store.new_check(args.platform, args.lang)})
            elif args.step == "consent":
                store.give_consent(args.id, [x for x in args.accept.split(",") if x], args.confirmed_by.replace("-", "_"), args.present)
                _out({"id": args.id, "consent": "recorded"})
            elif args.step == "analyze":
                res = store.analyze(args.id, args.input, backup_password=os.environ.get("PEGASUS_CHECK_BACKUP_PASSWORD"),
                                    keep_data=args.keep_data)
                _out({"id": args.id, "verdict": res.verdict, "headline": wording.headline(res.verdict, "en")})
            elif args.step == "show":
                res = store.open_result(args.id)
                _out(wording.render(res, args.lang))
        elif args.cmd == "history":
            layout, store = _store(args)
            _out(store.list_history())
        elif args.cmd == "delete":
            layout, store = _store(args)
            reps = store.delete_all() if args.all else [store.delete_check(args.id)]
            _out([{"id": r.check_id, "files": r.files, "complete": r.complete} for r in reps])
    except PegasusError as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        return 2
    return 0
