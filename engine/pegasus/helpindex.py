# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""shared/help/index.json: the manifest every reader of the help data uses (laptop,
Android, SimpleGo Phone). It is generated from the texts and docs/SOURCES.md and a
test fails when it is out of date, so there is one source and no drifting copy."""
import hashlib
import json
import pathlib
import re

from . import knowledge

FORMAT = 1
ROOT = pathlib.Path(__file__).resolve().parents[2]


def _sources(path):
    rows = []
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (S\d\d) \| (.+?) \| (.+?) \| (.+?) \| (.+?) \| (.+?) \|$", line)
        if not m:
            continue
        sid, src, pub, date, status, used = m.groups()
        links = re.findall(r"\[([^\]]+)\]\((https?://[^)]+)\)", src)
        title, url = (links[0] if links else (re.sub(r"\s*\(.*", "", src), ""))
        rows.append({"id": sid, "title": title, "url": url, "publisher": pub, "date": date,
                     "status": "excerpt only" if "excerpt only" in status else "fetched", "used_for": used})
    return rows


def build(help_dir=None, sources_md=None) -> dict:
    help_dir = pathlib.Path(help_dir or knowledge.DATA)
    sources_md = sources_md or ROOT / "docs" / "SOURCES.md"
    topics = []
    for order, tid in enumerate(knowledge.ORDER):
        files = {}
        for lang in ("en", "de"):
            p = help_dir / ("%s.%s.md" % (tid, lang))
            t = knowledge.parse(p)
            files[lang] = {"path": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "title": t.title,
                           "short": t.short, "summary": t.summary, "updated": t.updated, "sources": t.sources,
                           "words": t.words()}
        topics.append({"id": tid, "order": order, "kind": tid if tid in knowledge.LISTS else "article", "files": files})
    newest = max(f["updated"] for t in topics for f in t["files"].values())
    return {"format": FORMAT, "updated": newest, "languages": ["en", "de"], "topics": topics, "sources": _sources(sources_md)}


def write(help_dir=None):
    help_dir = pathlib.Path(help_dir or knowledge.DATA)
    (help_dir / "index.json").write_text(json.dumps(build(help_dir), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
