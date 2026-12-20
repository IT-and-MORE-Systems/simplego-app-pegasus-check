# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Who published a list and under which licence: for the indicator-lists page (laptop and mobile).

The facts are in shared/lists/licences.json, recorded in docs/SOURCES.md. A publisher with no stated licence is shown
as "no licence stated"; a publisher that is not in the table at all (a list added to MVT's index after 2026-12-20) is
shown as "not checked yet", never as licensed. Lists that name a publisher whose repository explicitly states no
licence are left out of the default set (`excluded_by_default`); a user can still ask for one by name."""
import json
import pathlib
import re

from .i18n import t

_FILE = pathlib.Path(__file__).resolve().parents[2] / "shared" / "lists" / "licences.json"
_cache = {}


def table() -> dict:
    if "t" not in _cache:
        _cache["t"] = json.loads(_FILE.read_text(encoding="utf-8"))
    return _cache["t"]


def host_of(url: str) -> str:
    m = re.match(r"https://raw\.githubusercontent\.com/([^/]+)/([^/]+)/", url)
    return "%s/%s" % (m.group(1), m.group(2)) if m else ""


def publisher_label(name: str, lang: str) -> str:
    """"Amnesty International, CC BY 2.0" / "Meta, no licence stated" / "X, not checked yet"."""
    p = table()["publishers"].get(name)
    if p is None:
        return "%s, %s" % (name, t(lang, "licence.unchecked"))
    return "%s, %s" % (p["display"], p["licence"] or t(lang, "licence.none"))


def hosted_under(url: str, lang: str) -> str:
    host = host_of(url)
    h = table()["hosts"].get(host)
    return "%s, %s" % (host or "?", h["licence"] if h else t(lang, "licence.unchecked"))


def describe(item: dict, lang: str) -> dict:
    """For one manifest item: its publishers with licences and where the file is hosted."""
    return {"name": item["name"], "publishers": [publisher_label(s, lang) for s in item.get("sources") or []],
            "hosted_under": hosted_under(item.get("url", ""), lang)}


def unchecked_items(items) -> list:
    """The manifest items whose publisher or host is not in the table: the page shows them as "not checked yet"."""
    t = table()
    return [i for i in items if any(s not in t["publishers"] for s in i.get("sources") or []) or host_of(i.get("url", "")) not in t["hosts"]]


def has_unchecked(items) -> bool:
    """True when any list shows "not checked yet": the page then asks the user to update the App."""
    return bool(unchecked_items(items))


def exclusion_for(sources) -> dict | None:
    """The rule that keeps a list out of the default set, if one applies."""
    for rule in table().get("excluded_by_default", []):
        if rule["publisher"] in (sources or []):
            return rule
    return None
