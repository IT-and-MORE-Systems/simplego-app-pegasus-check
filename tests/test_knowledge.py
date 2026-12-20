# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""The knowledge and help section: complete, dated, sourced, honest."""
import datetime
import pathlib
import re

import pytest

from pegasus_check import knowledge

ROOT = pathlib.Path(__file__).resolve().parent.parent
SOURCES = (ROOT / "docs" / "SOURCES.md").read_text(encoding="utf-8")
DEFINED = set(re.findall(r"^\| (S\d\d) \|", SOURCES, re.M))


@pytest.mark.parametrize("lang", ["en", "de"])
def test_every_topic_exists_dated_and_has_content(lang):
    texts = knowledge.load(lang)
    assert list(texts) == knowledge.ORDER and len(texts) == 10
    for t in texts.values():
        datetime.date.fromisoformat(t.updated)
        assert t.title and t.summary and t.words() >= 150, t.id
        assert t.lang == lang


def test_the_app_can_show_one_date():
    for lang in ("en", "de"):
        assert knowledge.last_updated(lang) == "2026-12-20"


def test_german_and_english_cover_the_same_ground():
    en, de = knowledge.load("en"), knowledge.load("de")
    for i in knowledge.ORDER:
        assert en[i].sources == de[i].sources, i
        assert en[i].updated == de[i].updated, i
    assert len(en["glossary"].entries()) == len(de["glossary"].entries()) >= 20
    assert len(en["faq"].entries()) == len(de["faq"].entries()) >= 12


@pytest.mark.parametrize("lang", ["en", "de"])
def test_every_source_is_defined(lang):
    for t in knowledge.load(lang).values():
        assert t.sources, t.id
        for s in t.sources:
            assert s in DEFINED, (t.id, s)


def test_the_required_topics_are_covered():
    en = knowledge.load("en")
    text = {i: t.body.lower() for i, t in en.items()}
    assert "pegasus" in text["what-is-mercenary-spyware"] and "predator" in text["what-is-mercenary-spyware"]
    assert "zero-click" in text["zero-click"] and "forcedentry" in text["zero-click"]
    assert "journalists" in text["who-is-targeted"]
    assert "no reliable visible sign" in text["warning-signs"]
    for word in ("lockdown mode", "advanced protection", "grapheneos", "restart", "updates", "separate phone"):
        assert word in text["protect-yourself"], word
    assert "not proof" in en["what-it-can-and-cannot-find"].title.lower() or "not proof" in text["what-it-can-and-cannot-find"] or "no known traces" in text["what-it-can-and-cannot-find"]
    after = text["after-a-suspicious-finding"]
    for word in ("do not reset", "amnesty", "access now", "separate device"):
        assert word in after, word
    terms = {h.lower() for h, _ in en["glossary"].entries()}
    for need in ("indicator, ioc (indicator of compromise)", "zero-click attack", "backup", "adb (android debug bridge)"):
        assert need in terms, need


FORBIDDEN_CLAIMS = [r"\byour phone is (clean|safe)\b", r"\bis (now )?(clean|safe)\b", r"\byou are infected\b",
                    r"\b(guarantees?|guaranteed) (that )?you are (safe|protected)\b", r"\b(phone|device) is (now )?immune\b"]


def test_no_text_claims_a_phone_is_clean_or_safe():
    for lang in ("en", "de"):
        for t in knowledge.load(lang).values():
            body = t.body.lower()
            for pat in FORBIDDEN_CLAIMS:
                assert not re.search(pat, body), (t.id, lang, pat)
            for pat in (r"\bist (jetzt )?(sauber|sicher)\b", r"\bsie sind infiziert\b"):
                assert not re.search(pat, body), (t.id, lang, pat)


def test_help_texts_name_the_two_expert_organisations_in_both_languages():
    for lang in ("en", "de"):
        after = knowledge.load(lang)["after-a-suspicious-finding"].body
        assert "Amnesty International Security Lab" in after and "Access Now" in after


def test_sources_file_is_dated_and_marks_what_was_not_fetched():
    assert "2026-12-19" in SOURCES
    assert "excerpt only" in SOURCES.lower()


RESTART_WORDS = re.compile(r"restart|reboot|neustart|persist|surviv|überleb|neu starten|nicht mehr gehalten", re.I)
DATE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}\.\d{4}")
ORGS = re.compile(r"Citizen Lab|Amnesty|Reporters Without Borders|Reporter ohne Grenzen|RSF|CPJ|Committee to Protect", re.I)


def test_every_statement_about_surviving_a_restart_names_source_and_date():
    """Rule from the project owner (2026-12-20): in the text itself, not only in the sources file."""
    checked = 0
    for lang in ("en", "de"):
        for t in knowledge.load(lang).values():
            for line in t.body.splitlines():
                if line.startswith("#") or not RESTART_WORDS.search(line):
                    continue
                checked += 1
                assert DATE.search(line) and ORGS.search(line), (t.id, lang, line[:100])
    assert checked >= 6
