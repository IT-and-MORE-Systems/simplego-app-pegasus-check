# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""The offline knowledge and help section.

Texts live in shared/help/<id>.<lang>.md (the one data source for the laptop, Android and the
Phone, see shared/help/FORMAT.md) with a small header:

    ---
    id: warning-signs
    title: ...
    short: a short title for tiles and lists
    summary: ...
    updated: 2026-12-19
    sources: S09, S14
    ---

`glossary` and `faq` hold one entry per `## ` heading. Every text carries the
date it was written; the App shows the newest date so the section can be kept
current. The sources are listed in docs/SOURCES.md.
"""
import datetime
import pathlib
import re

import os


def _data_dir():
    env = os.environ.get("PEGASUS_CHECK_HELP_DIR")
    if env:
        return pathlib.Path(env)
    return pathlib.Path(__file__).resolve().parents[2] / "shared" / "help"


DATA = _data_dir()
ORDER = ["what-is-mercenary-spyware", "zero-click", "who-is-targeted", "warning-signs", "protect-yourself",
         "what-the-check-does", "what-it-can-and-cannot-find", "after-a-suspicious-finding", "glossary", "faq"]
LISTS = {"glossary", "faq"}


class Text:
    def __init__(self, id, lang, title, summary, updated, sources, body, short=None):
        self.id, self.lang, self.title, self.summary = id, lang, title, summary
        self.short = short or title
        self.updated, self.sources, self.body = updated, sources, body

    def entries(self):
        """For glossary and faq: [(heading, text)]."""
        out = []
        for part in re.split(r"(?m)^## ", self.body):
            part = part.strip()
            if not part:
                continue
            head, _, rest = part.partition("\n")
            out.append((head.strip(), rest.strip()))
        return out

    def words(self):
        return len(re.findall(r"\w+", self.body))


def parse(path) -> Text:
    raw = pathlib.Path(path).read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)\Z", raw, re.S)
    if not m:
        raise ValueError("%s: no header" % path)
    meta = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(":")
        meta[k.strip()] = v.strip()
    datetime.date.fromisoformat(meta["updated"])
    srcs = [s.strip() for s in meta.get("sources", "").split(",") if s.strip()]
    lang = pathlib.Path(path).name.split(".")[-2]
    return Text(meta["id"], lang, meta["title"], meta.get("summary", ""), meta["updated"], srcs, m.group(2).strip(),
                short=meta.get("short"))


def load(lang) -> dict:
    return {i: parse(DATA / ("%s.%s.md" % (i, lang))) for i in ORDER}


def index(lang):
    return [{"id": t.id, "title": t.title, "short": t.short, "summary": t.summary, "updated": t.updated, "words": t.words()}
            for t in load(lang).values()]


def last_updated(lang="en") -> str:
    return max(t.updated for t in load(lang).values())
