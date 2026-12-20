# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""The data shared by the laptop, the Android quick check and (later) the Phone: one source, no drifting copy."""
import json
import pathlib

from pegasus_check import helpindex, knowledge, wording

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
    assert not (ROOT / "engine" / "pegasus_check" / "data" / "knowledge").exists()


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


# --- rules about names and about MVT that the project owner decided on 2026-12-20

def test_the_product_name_is_simplego_pegasus_check_everywhere():
    import re
    old = re.compile(r"SimpleGo Pegasus(?! Check)|simplego-app-pegasus(?!-check)|(?<![\w.])simplego\.pegasus(?!-check)(?=\W)")
    skip_dirs = {".git", "build", ".gradle", "node_modules", "screens", "fonts"}
    bad = []
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix in (".png", ".gif", ".jar", ".ttf") or any(x in skip_dirs or x.endswith("venv") or x.startswith(".venv") for x in p.relative_to(ROOT).parts) or p.name == "LICENSE" or p.as_posix().endswith(("docs/TRADEMARK.md", "tests/test_shared.py")):    # the name check there, and this test, name the earlier name on purpose
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if old.search(text):
            bad.append(str(p.relative_to(ROOT)))
    assert bad == [], bad


def test_the_independence_line_is_in_the_app_and_the_docs():
    from pegasus_check import i18n
    for lang, needle in (("en", "not affiliated with or endorsed by Amnesty International"), ("de", "Amnesty International")):
        assert needle in i18n.t(lang, "app.independence")
    for f in ("README.md", "docs/TRADEMARK.md", "docs/LEGAL.md"):
        assert "not affiliated with or endorsed by Amnesty International" in (ROOT / f).read_text(encoding="utf-8"), f
    for lang in ("en", "de"):
        assert json.loads((SHARED / "ui" / ("mobile.%s.json" % lang)).read_text(encoding="utf-8"))["m.independence"].strip()


def test_mvt_is_never_part_of_the_package():
    import re
    skip = {".git", "build", ".gradle", "node_modules"}
    files = [p for p in ROOT.rglob("*") if p.is_file() and not any(x in skip or x.endswith("venv") or x.startswith(".venv") for x in p.relative_to(ROOT).parts)]
    # no MVT package folder, no MVT licence header, no import of MVT in our own code
    assert not [p for p in files if "mvt" in p.relative_to(ROOT).parts and p.suffix == ".py"]
    for p in files:
        if p.suffix not in (".py", ".kt", ".kts"):
            continue
        text = p.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(from|import)\s+mvt(\.|\s|$)", text, re.M), p
        if p.name != "test_shared.py":
            assert "governed by the MVT License" not in text, p
    # MVT is not a dependency of the engine's own environment; it has its own hash-locked file
    for lock in ("engine/requirements.lock", "engine/requirements-dev.lock"):
        assert not re.search(r"^mvt==", (ROOT / lock).read_text(encoding="utf-8"), re.M), lock
    pins = json.loads((ROOT / "engine" / "pegasus_check" / "data" / "pins.json").read_text(encoding="utf-8"))["mvt"]
    lock = (ROOT / "engine" / "pegasus_check" / "data" / pins["lock_file"]).read_text(encoding="utf-8")
    assert "mvt==" + pins["version"] in lock and "--hash=sha256:" + pins["wheel_sha256"] in lock
    legal = (ROOT / "docs" / "LEGAL.md").read_text(encoding="utf-8")
    for needle in ("MVT is never part of our package", "MVT License 1.1", "https://github.com/mvt-project/mvt", "PyPI"):
        assert needle in legal


def test_internal_names_use_pegasus_check():
    """Decision of 2026-12-20: Python package pegasus_check, Kotlin package dev.simplego.pegasuscheck, PEGASUS_CHECK_* variables."""
    import re
    assert (ROOT / "engine" / "pegasus_check").is_dir() and not (ROOT / "engine" / "pegasus").exists()
    assert (ROOT / "android" / "quickcheck" / "src" / "main" / "kotlin" / "dev" / "simplego" / "pegasuscheck").is_dir()
    assert not (ROOT / "android" / "quickcheck" / "src" / "main" / "kotlin" / "dev" / "simplego" / "pegasus").exists()
    old = re.compile(r"\b(from|import) pegasus\b(?!_)|-m pegasus\b(?!_)|engine/pegasus(?!_check)|PEGASUS_(?!CHECK_)|dev\.simplego\.pegasus(?!check)|simplego-pegasus(?!-check)")
    skip_dirs = {".git", "build", ".gradle", "node_modules", "screens", "fonts"}
    bad = []
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix in (".png", ".gif", ".jar", ".ttf") or p.name == "LICENSE" or p.name.endswith(".lock") or p.as_posix().endswith("tests/test_shared.py") or any(x in skip_dirs or x.endswith("venv") or x.startswith(".venv") for x in p.relative_to(ROOT).parts):
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if old.search(text):
            bad.append(str(p.relative_to(ROOT)))
    assert bad == [], bad
