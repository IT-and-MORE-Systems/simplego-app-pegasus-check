# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""UI texts, English and German, from data/i18n/<lang>.json."""
import json
import pathlib

DATA = pathlib.Path(__file__).with_name("data")
LANGS = ("en", "de")
_cache = {}


def table(lang: str) -> dict:
    if lang not in LANGS:
        raise ValueError("unsupported language")
    if lang not in _cache:
        _cache[lang] = json.loads((DATA / "i18n" / (lang + ".json")).read_text(encoding="utf-8"))
    return _cache[lang]


def t(lang: str, key: str, **kw) -> str:
    s = table(lang)[key]
    return s.format(**kw) if kw else s
