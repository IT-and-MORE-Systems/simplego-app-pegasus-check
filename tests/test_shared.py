# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""The data shared by the laptop, the Android quick check and (later) the Phone: one source, no drifting copy."""
import json
import pathlib

from pegasus import helpindex, knowledge, wording

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHARED = ROOT / "shared"


def test_the_help_index_is_current():
    """shared/help/index.json is generated; a change to a text or to docs/SOURCES.md needs tools/build_help_index.py."""
    on_disk = json.loads((SHARED / "help" / "index.json").read_text(encoding="utf-8"))
    assert on_disk == helpindex.build(), "run: python tools/build_help_index.py"


def test_the_laptop_reads_the_shared_folder_and_no_second_copy_exists():
    assert knowledge.DATA == SHARED / "help"
    copies = [p for p in ROOT.rglob("*.en.md") if "shared" not in p.parts and not any(x.startswith(".") or x.endswith("venv") or x in ("build", "node_modules") for x in p.relative_to(ROOT).parts)]
    assert copies == []
    assert not (ROOT / "engine" / "pegasus" / "data" / "knowledge").exists()


def test_index_covers_all_topics_with_hashes_dates_sources():
    idx = helpindex.build()
    assert idx["format"] == 1 and idx["languages"] == ["en", "de"] and len(idx["topics"]) == 10
    assert len(idx["sources"]) == 27 and {s["status"] for s in idx["sources"]} == {"fetched", "excerpt only"}
    for t in idx["topics"]:
        for f in t["files"].values():
            assert len(f["sha256"]) == 64 and f["updated"] >= "2026-12-19"


def test_mobile_texts_exist_in_both_languages_with_the_same_keys():
    en = json.loads((SHARED / "ui" / "mobile.en.json").read_text(encoding="utf-8"))
    de = json.loads((SHARED / "ui" / "mobile.de.json").read_text(encoding="utf-8"))
    assert set(en) == set(de) and all(v.strip() for v in list(en.values()) + list(de.values()))
    ce = json.loads((SHARED / "ui" / "common.en.json").read_text(encoding="utf-8"))
    cd = json.loads((SHARED / "ui" / "common.de.json").read_text(encoding="utf-8"))
    assert set(ce) == set(cd) and not (set(ce) & set(en))


def test_mobile_result_texts_follow_the_wording_rules_and_carry_the_limit():
    for lang in ("en", "de"):
        t = json.loads((SHARED / "ui" / ("mobile.%s.json" % lang)).read_text(encoding="utf-8"))
        for k, v in t.items():
            if k.startswith(("m.res", "m.consent", "m.start", "m.run")):
                assert wording.forbidden_hits(v, lang) == [], (lang, k, v)
        assert t["m.res_none.headline"].startswith({"en": "Quick check:", "de": "Schnellprüfung:"}[lang])
        assert t["m.res_susp.headline"].startswith({"en": "Quick check:", "de": "Schnellprüfung:"}[lang])
    en = json.loads((SHARED / "ui" / "mobile.en.json").read_text(encoding="utf-8"))
    assert en["m.res_none.headline"] == "Quick check: nothing suspicious found"
    assert en["m.res_susp.headline"] == "Quick check: suspicious entry found"
    assert "laptop" in en["m.res.limit"] and "hide from an app on this phone" in en["m.res.limit"]


def test_the_forbidden_words_live_in_one_file():
    rules = json.loads((SHARED / "ui" / "wording-rules.json").read_text(encoding="utf-8"))["forbidden"]
    assert wording.FORBIDDEN == rules and "clean" in rules["en"] and "sauber" in rules["de"]
