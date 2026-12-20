# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Honest wording, in both languages."""
import json

import pytest

from pegasus_check import i18n, wording
from pegasus_check.results import VERDICT_NONE, VERDICT_SUSPICIOUS, parse_output
from tests import synth
from tests.synth import alert, match, write_mvt_output


def result(tmp_path, alerts, manifest=None, stale=False, sha=None):
    out = write_mvt_output(tmp_path / "o", alerts)
    if sha:
        (out / "info.json").write_text(json.dumps({"mvt_version": "x", "ioc_files": [sha + ".stix2"]}))
    return parse_output(out, "ios", "c1", "2026-12-19T12:00:00Z", "2026-12-17", "netns", manifest=manifest, lists_stale=stale)


@pytest.mark.parametrize("lang", ["en", "de"])
def test_no_match_gives_the_honest_wording(tmp_path, lang):
    r = result(tmp_path, [])
    out = wording.render(r, lang)
    assert out["headline"] == i18n.t(lang, "result_none.headline")
    assert out["headline"] == {"en": "No known traces found", "de": "Keine bekannten Spuren gefunden"}[lang]
    assert out["not_proof"] == i18n.t(lang, "result_none.not_proof")
    assert "found" not in out                                  # nothing is listed as suspicious
    assert wording.forbidden_hits("\n".join(wording.all_strings(out)), lang) == []


@pytest.mark.parametrize("lang", ["en", "de"])
def test_a_match_says_suspicious_trace_and_points_to_experts(tmp_path, lang):
    r = result(tmp_path, [alert("CRITICAL", "sms", "m", matched=match())])
    out = wording.render(r, lang)
    assert out["headline"] == {"en": "Suspicious trace found", "de": "Verdächtige Spur gefunden"}[lang]
    assert any(synth.PLANTED in line for line in out["found"])                # what was found, in words
    assert any("Amnesty" in e for e in out["experts"]) and any("Access Now" in e for e in out["experts"])
    text = "\n".join(wording.all_strings(out))
    assert wording.forbidden_hits(text, lang) == []
    assert "infected" not in text.lower() and "infiziert" not in text.lower()
    assert any("reset" in n.lower() or "zurück" in n.lower() for n in out["now"])      # do not reset the phone


@pytest.mark.parametrize("lang", ["en", "de"])
def test_the_indicator_date_is_shown(tmp_path, layout, lists, lang):
    r = result(tmp_path, [], manifest=lists, sha=lists["items"][0]["sha256"])
    out = wording.render(r, lang)
    assert lists["fetched_at"][:10] in out["lists_line"] and "2026-12-02" in out["lists_line"]


def test_stale_lists_are_called_out(tmp_path, lists):
    r = result(tmp_path, [], manifest=lists, stale=True, sha=lists["items"][0]["sha256"])
    out = wording.render(r, "en", indicator_age_days=40)
    assert "40" in out["lists_stale"]


@pytest.mark.parametrize("lang", ["en", "de"])
def test_no_result_text_in_the_ui_table_uses_a_forbidden_word(lang):
    for key, text in i18n.table(lang).items():
        if key.startswith(("result_none.", "result_susp.", "result.", "history.res_")):
            assert wording.forbidden_hits(text, lang) == [], (key, text)


def test_both_languages_have_the_same_keys():
    assert set(i18n.table("en")) == set(i18n.table("de"))
    for lang in ("en", "de"):
        assert all(v.strip() for v in i18n.table(lang).values())


def test_the_forbidden_list_actually_catches_things():
    assert wording.forbidden_hits("Your phone is clean.", "en") == ["clean"]
    assert wording.forbidden_hits("The phone is safe", "en") == ["safe"]
    assert wording.forbidden_hits("Ihr Telefon ist sauber", "de") == ["sauber"]
    assert wording.forbidden_hits("You are infected", "en") == ["infected"]
    assert wording.forbidden_hits("No known traces found", "en") == []
    assert wording.forbidden_hits("Keine bekannten Spuren gefunden", "de") == []
