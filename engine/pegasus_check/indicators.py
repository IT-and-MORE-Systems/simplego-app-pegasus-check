# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Public indicator lists (STIX2): fetched over Tor, stored with date and source.

The index is MVT's public list of sources (mvt-project/mvt-indicators,
indicators.yaml). We fetch the files it names ourselves, over Tor, so MVT
never needs the network. Every file is kept under its SHA-256 together with
where it came from, when it was fetched and the date of its newest entry.
"""
import datetime
import hashlib
import json
import os
import pathlib

import yaml

from . import licences

from .errors import FetchError, TorUnavailable

INDEX_URL = "https://raw.githubusercontent.com/mvt-project/mvt-indicators/main/indicators.yaml"
RAW = "https://raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}"
STALE_AFTER_DAYS = 14


def _utc(now=None):
    if now is None:
        now = datetime.datetime.now(datetime.timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%SZ")


def inspect_stix(data: bytes) -> dict:
    """Check that a file is a STIX2 bundle and describe it. Raises FetchError."""
    try:
        doc = json.loads(data)
    except ValueError as e:
        raise FetchError("an indicator file is not valid JSON") from e
    if not isinstance(doc, dict) or doc.get("type") != "bundle" or not isinstance(doc.get("objects"), list):
        raise FetchError("an indicator file is not a STIX2 bundle")
    n = 0
    newest = ""
    for o in doc["objects"]:
        if isinstance(o, dict) and o.get("type") == "indicator":
            n += 1
            m = o.get("modified") or o.get("created") or ""
            if m > newest:
                newest = m
    return {"entries": n, "newest_entry": newest[:10]}


def update(layout, fetcher, now=None, require_tor=True, include=()) -> dict:
    """Fetch the index and every listed file. Returns the new manifest.
    Lists that name a publisher whose repository states no licence (shared/lists/licences.json) are left out of the
    default set and recorded in manifest["excluded"]; `include` names lists (by name) to take anyway.
    Raises TorUnavailable / FetchError; the old manifest stays untouched then."""
    layout.ensure()
    if require_tor and not fetcher.is_tor():
        raise TorUnavailable("the connection does not go through Tor")
    fetched_at = _utc(now)
    idx_bytes, _ = fetcher.fetch(INDEX_URL)
    try:
        index = yaml.safe_load(idx_bytes)
        entries = index["indicators"]
    except (yaml.YAMLError, KeyError, TypeError) as e:
        raise FetchError("the indicator index has an unexpected shape") from e
    items, skipped, excluded = [], [], []
    new_files = {}
    for e in entries:
        gh = (e or {}).get("github") if isinstance(e, dict) else None
        if not gh or e.get("type") != "github":
            skipped.append(str((e or {}).get("name", "?")) if isinstance(e, dict) else "?")
            continue
        rule = licences.exclusion_for(e.get("sources"))
        if rule and e.get("name") not in set(include):
            excluded.append({"name": e.get("name", ""), "publisher": rule["publisher"], "reason": rule["reason"], "reason_key": rule["reason_key"]})
            continue
        url = RAW.format(owner=gh["owner"], repo=gh["repo"], branch=gh["branch"], path=gh["path"])
        body, hdrs = fetcher.fetch(url)
        info = inspect_stix(body)
        sha = hashlib.sha256(body).hexdigest()
        new_files[sha] = body
        items.append({
            "name": e.get("name", ""), "sources": list(e.get("sources") or []),
            "references": list(e.get("references") or []),
            "url": url, "sha256": sha, "bytes": len(body),
            "entries": info["entries"], "newest_entry": info["newest_entry"],
            "fetched_at": fetched_at,
        })
    if not items:
        raise FetchError("no indicator file could be fetched")
    for sha, body in new_files.items():
        p = layout.indicator_files / (sha + ".stix2")
        if not p.exists():
            tmp = p.with_suffix(".tmp")
            tmp.write_bytes(body)
            os.replace(tmp, p)
    manifest = {"v": 1, "fetched_at": fetched_at, "index_url": INDEX_URL,
                "index_sha256": hashlib.sha256(idx_bytes).hexdigest(),
                "via": "tor", "items": items, "skipped": skipped, "excluded": excluded}
    tmp = layout.manifest.with_suffix(".tmp")
    tmp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    os.replace(tmp, layout.manifest)
    # keep only files the manifest still names
    keep = {i["sha256"] + ".stix2" for i in items}
    for p in layout.indicator_files.glob("*.stix2"):
        if p.name not in keep:
            p.unlink()
    return manifest


def load_manifest(layout):
    try:
        return json.loads(layout.manifest.read_text())
    except (OSError, ValueError):
        return None


def active_files(layout, manifest=None):
    """Paths of the stored STIX2 files, after checking their SHA-256."""
    manifest = manifest or load_manifest(layout)
    if not manifest:
        return []
    out = []
    for i in manifest["items"]:
        p = layout.indicator_files / (i["sha256"] + ".stix2")
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != i["sha256"]:
            raise FetchError("a stored indicator file was changed or is missing: update the lists")
        out.append(p)
    return out


def summary(manifest, now=None) -> dict:
    """What the screens show about the lists: the dates and how old they are."""
    if not manifest:
        return {"present": False}
    fetched = manifest["fetched_at"][:10]
    today = (now or datetime.datetime.now(datetime.timezone.utc)).date()
    age = (today - datetime.date.fromisoformat(fetched)).days
    newest = max((i["newest_entry"] for i in manifest["items"]), default="")
    return {"present": True, "fetched": fetched, "newest_entry": newest, "age_days": age,
            "stale": age > STALE_AFTER_DAYS, "lists": len(manifest["items"]),
            "entries": sum(i["entries"] for i in manifest["items"])}
