# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Attribution on the indicator-lists page, and the lists that are left out by default."""
import json
import pathlib

import pytest

from pegasus_check import i18n, indicators, licences
from tests import synth

ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_every_publisher_and_host_of_the_checked_index_is_in_the_table():
    t = licences.table()
    names = {s for i in t["index_checked"] for s in i["sources"]}
    assert len(t["index_checked"]) == 20 and names <= set(t["publishers"])
    assert {i["host"] for i in t["index_checked"]} <= set(t["hosts"])
    sources_md = (ROOT / "docs" / "SOURCES.md").read_text(encoding="utf-8")
    for key, p in t["publishers"].items():
        assert p["display"] in sources_md or key in sources_md, key         # every publisher is in the written record
        assert p["url"].startswith("https://")
    for h in t["hosts"]:
        assert h in sources_md


@pytest.mark.parametrize("lang", ["en", "de"])
def test_the_page_shows_publisher_and_licence_and_says_when_there_is_none(lang):
    none = i18n.t(lang, "licence.none")
    assert licences.publisher_label("Amnesty International", lang) == "Amnesty International, CC BY 2.0"
    assert licences.publisher_label("Cisco", lang) == "Cisco Talos, CC0"
    assert licences.publisher_label("ECHAP", lang) == "ECHAP, CC BY 4.0"
    assert licences.publisher_label("Meta", lang) == "Meta, " + none
    assert licences.publisher_label("Zimperium", lang) == "Zimperium, " + none
    assert none in ("no licence stated", "keine Lizenz angegeben")
    # a publisher the table does not know is never shown as licensed
    assert licences.publisher_label("Some New Lab", lang) == "Some New Lab, " + i18n.t(lang, "licence.unchecked")


def test_every_list_of_the_checked_index_can_be_described():
    for i in licences.table()["index_checked"]:
        url = "https://raw.githubusercontent.com/%s/main/%s" % (i["host"], i["path"])
        d = licences.describe({"name": i["name"], "sources": i["sources"], "url": url}, "en")
        assert len(d["publishers"]) == len(i["sources"]) and all(", " in x for x in d["publishers"])
        assert d["hosted_under"].split(", ")[1] in ("MIT", "CC BY 2.0", "CC BY 4.0")


def _server(zimperium_list=True):
    lists = [("Normal list", ["Some Org"], ["a.example.org"], "2026-12-01T00:00:00.000Z")]
    srv = synth.FakeIndicatorServer(lists)
    # add a second entry that names Zimperium as a source
    import yaml
    idx = yaml.safe_load(srv.files[indicators.INDEX_URL])
    idx["indicators"].append({"type": "github", "name": "BTMOB like list", "sources": ["ESET", "Cyble Research", "Zimperium"], "references": [],
                              "github": {"owner": "example-org", "repo": "example-repo", "branch": "main", "path": "lists/btmob.stix2"}})
    srv.files[indicators.INDEX_URL] = yaml.safe_dump(idx).encode()
    srv.files["https://raw.githubusercontent.com/example-org/example-repo/main/lists/btmob.stix2"] = json.dumps(synth.stix_bundle(["b.example.org"])).encode()
    return srv


def test_a_list_naming_a_publisher_without_licence_is_not_in_the_default_set(layout):
    srv = _server()
    man = indicators.update(layout, srv)
    assert [i["name"] for i in man["items"]] == ["Normal list"]
    (ex,) = man["excluded"]
    assert ex["name"] == "BTMOB like list" and ex["publisher"] == "Zimperium" and "no licence" in ex["reason"]
    assert not any(u.endswith("btmob.stix2") for u in srv.calls), "an excluded list is not even downloaded"
    assert len(list(layout.indicator_files.glob("*.stix2"))) == 1


def test_a_user_can_still_take_an_excluded_list_by_name(layout):
    man = indicators.update(layout, _server(), include=["BTMOB like list"])
    assert {i["name"] for i in man["items"]} == {"Normal list", "BTMOB like list"} and man["excluded"] == []


def test_the_exclusion_is_written_down():
    sources = (ROOT / "docs" / "SOURCES.md").read_text(encoding="utf-8")
    assert "Zimperium" in sources and "not included by default" in sources.lower()
    t = licences.table()
    assert [r["publisher"] for r in t["excluded_by_default"]] == ["Zimperium"]
    assert t["publishers"]["Zimperium"]["licence"] is None


def test_the_texts_for_the_page_exist_in_both_languages():
    for lang in ("en", "de"):
        for k in ("licence.none", "licence.unchecked", "licence.hosted_under", "licence.excluded_title", "licence.excluded_line", "licence.col_publishers"):
            assert i18n.table(lang)[k].strip()


# --- the amber notice when any list shows "not checked yet"

def _item(name, sources, host="mvt-project/mvt-indicators"):
    return {"name": name, "sources": sources, "url": "https://raw.githubusercontent.com/%s/main/x.stix2" % host}


def test_no_notice_when_every_list_is_in_the_table():
    items = [_item(i["name"], i["sources"], i["host"]) for i in licences.table()["index_checked"]]
    assert not licences.has_unchecked(items) and licences.unchecked_items(items) == []


def test_a_new_publisher_or_a_new_host_makes_the_notice_appear():
    ok = _item("Known", ["Meta"])
    new_pub = _item("New", ["Some New Lab"])
    new_host = _item("Elsewhere", ["Meta"], host="example-lab/new-iocs")
    assert licences.has_unchecked([ok, new_pub]) and licences.unchecked_items([ok, new_pub, new_host]) == [new_pub, new_host]
    assert not licences.has_unchecked([ok])


def _tools():
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import render_mobile
    import render_screens
    return render_screens, render_mobile


@pytest.mark.parametrize("lang", ["en", "de"])
def test_the_lists_page_shows_the_amber_update_notice_only_when_needed(lang):
    rs, rm = _tools()
    text = i18n.t(lang, "licence.unchecked_notice")
    assert "App" in text and text.strip()
    for page_default, page_new in ((rs.s_indicators(lang), rs.s_indicators(lang, unknown=True)), (rm.m_lists(lang), rm.m_lists(lang, unknown=True))):
        assert text not in page_default.replace("&#x27;", "'") and "not checked yet" not in page_default and i18n.t(lang, "licence.unchecked") not in page_default
        assert text in page_new
        assert i18n.t(lang, "licence.unchecked") in page_new                   # the list itself shows "not checked yet"
        assert "#F2C88A" in page_new.split(text)[0][-400:] or "#F2C88A" in page_new  # amber text
        assert ("card alert" in page_new) or ("card amber" in page_new)


def test_the_amber_is_the_warning_amber_of_simplego():
    css = (ROOT / "screens" / "theme.css").read_text(encoding="utf-8")
    assert "#F2A23A" in css and "#F2C88A" in css
    rs, rm = _tools()
    assert "#F2A23A" in rm.CSS or "rgba(242,162,58" in rm.CSS
