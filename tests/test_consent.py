# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Consent cannot be skipped."""
import json

import pytest

from pegasus_check import consent
from pegasus_check.checks import CheckStore
from pegasus_check.cli import build_parser
from pegasus_check.consent import ITEMS, ROLE_DEVICE_OWNER_ONLY, ROLE_USER
from pegasus_check.errors import ConsentRequired
from pegasus_check.vault import open_json, seal_json
from tests import synth


def test_the_person_who_uses_the_phone_must_be_present():
    with pytest.raises(ConsentRequired):
        consent.confirm("c1", "ios", ITEMS, ROLE_USER, present=False)


@pytest.mark.parametrize("missing", ITEMS)
def test_every_item_is_needed(missing):
    with pytest.raises(ConsentRequired) as e:
        consent.confirm("c1", "ios", [i for i in ITEMS if i != missing], ROLE_USER, present=True)
    assert missing in str(e.value)


def test_record_belongs_to_one_check_and_platform():
    rec = consent.confirm("c1", "ios", ITEMS, ROLE_USER, True)
    assert rec.is_valid_for("c1", "ios")
    assert not rec.is_valid_for("c2", "ios")
    assert not rec.is_valid_for("c1", "android")
    rec.version = "0"
    assert not rec.is_valid_for("c1", "ios")


def test_nothing_touches_the_phone_data_before_consent(layout, vault, lists):
    rt = synth.FakeRuntime([])
    store = CheckStore(layout, vault, runtime=rt)
    cid = store.new_check("ios")
    with pytest.raises(ConsentRequired):
        store.prepare_workdir(cid)
    with pytest.raises(ConsentRequired):
        store.analyze(cid, "/nonexistent")
    with pytest.raises(ConsentRequired):
        store.android_age_recipient(cid)
    assert not layout.work_dir(cid).exists()          # no folder for phone data was even made
    assert rt.touched_input is None                    # MVT never started


def test_partial_consent_does_not_unlock(layout, vault, lists):
    store = CheckStore(layout, vault, runtime=synth.FakeRuntime([]))
    cid = store.new_check("android")
    with pytest.raises(ConsentRequired):
        store.give_consent(cid, ITEMS[:-1], ROLE_USER, True)
    with pytest.raises(ConsentRequired):
        store.give_consent(cid, ITEMS, ROLE_USER, False)
    with pytest.raises(ConsentRequired):
        store.prepare_workdir(cid)


def test_a_consent_copied_from_another_check_is_refused(layout, vault, lists):
    store = CheckStore(layout, vault, runtime=synth.FakeRuntime([]))
    a, b = store.new_check("ios"), store.new_check("ios")
    store.give_consent(a, ITEMS, ROLE_USER, True)
    meta_a, key_a = store._read_meta(a)
    meta_b, key_b = store._read_meta(b)
    meta_b["consent"] = meta_a["consent"]              # forged: consent of check A pasted into check B
    store._write_meta(b, key_b, meta_b)
    with pytest.raises(ConsentRequired):
        store.prepare_workdir(b)


def test_consent_for_ios_does_not_cover_android(layout, vault, lists):
    store = CheckStore(layout, vault, runtime=synth.FakeRuntime([]))
    cid = store.new_check("ios")
    store.give_consent(cid, ITEMS, ROLE_USER, True)
    meta, key = store._read_meta(cid)
    meta["platform"] = "android"
    store._write_meta(cid, key, meta)
    with pytest.raises(ConsentRequired):
        store.prepare_workdir(cid)


def test_there_is_no_way_around_it_on_the_command_line():
    ap = build_parser()
    flags = set()

    def walk(p):
        for a in p._actions:
            flags.update(a.option_strings)
            sub = getattr(a, "choices", None)
            if isinstance(sub, dict):
                for sp in sub.values():
                    walk(sp)
    walk(ap)
    banned = {"--yes", "-y", "--skip-consent", "--no-consent", "--silent", "--hidden", "--remote", "--force",
              "--quiet", "--stealth", "--assume-consent"}
    assert not (flags & banned), flags & banned
    # the flags that exist say what they are: who confirms, and that this person is here
    assert "--present" in flags and "--confirmed-by" in flags


# --- who must agree: the Data Owner (MVT License 1.1, 1.17) is the person who uses the phone, not only its owner

def test_a_company_cannot_consent_for_the_employee_who_uses_the_phone():
    with pytest.raises(ConsentRequired) as e:
        consent.confirm("c1", "android", ITEMS, ROLE_DEVICE_OWNER_ONLY, present=True)
    assert "uses the phone" in str(e.value)


def test_a_company_phone_cannot_be_checked_on_the_companys_word(layout, vault, lists):
    rt = synth.FakeRuntime([])
    store = CheckStore(layout, vault, runtime=rt)
    cid = store.new_check("android")
    with pytest.raises(ConsentRequired):
        store.give_consent(cid, ITEMS, ROLE_DEVICE_OWNER_ONLY, True)      # the employer says yes
    with pytest.raises(ConsentRequired):
        store.prepare_workdir(cid)                                         # nothing may touch the phone's data
    with pytest.raises(ConsentRequired):
        store.analyze(cid, "/nonexistent")
    assert rt.touched_input is None and not layout.work_dir(cid).exists()
    store.give_consent(cid, ITEMS, ROLE_USER, True)                        # the employee who uses it agrees
    store.prepare_workdir(cid)


def test_the_data_owner_is_one_of_the_items_and_the_texts_say_who(layout):
    assert "data_owner" in ITEMS
    from pegasus_check import i18n
    for lang in ("en", "de"):
        for key in ("consent.data_owner", "consent.data_owner_text", "consent.who_user", "consent.who_owner_only", "consent.who_owner_only_note"):
            assert i18n.table(lang)[key].strip()
    assert "employee" in i18n.t("en", "consent.data_owner_text") and "Mitarbeiter" in i18n.t("de", "consent.data_owner_text")


def test_a_record_of_the_earlier_version_or_of_the_device_owner_is_not_valid(layout, vault, lists):
    rec = consent.confirm("c1", "ios", ITEMS, ROLE_USER, True)
    assert rec.is_valid_for("c1", "ios")
    rec.version = "1"                                                      # the version before the Data Owner rule
    assert not rec.is_valid_for("c1", "ios")
    rec.version = consent.CONSENT_VERSION
    rec.confirmed_by = ROLE_DEVICE_OWNER_ONLY
    assert not rec.is_valid_for("c1", "ios")
    old = consent.ConsentRecord.from_dict({"check_id": "c1", "platform": "ios", "items": ["what_is_read"], "version": "1",
                                           "accepted_at": "2026-12-19T00:00:00Z"})    # a stored v1 record: no role, old items
    assert not old.is_valid_for("c1", "ios")


def test_the_command_line_refuses_an_owner_only_confirmation():
    from pegasus_check.cli import build_parser
    ap = build_parser()
    args = ap.parse_args(["check", "consent", "abc", "--accept", ",".join(ITEMS), "--confirmed-by", "device-owner-only", "--present"])
    assert args.confirmed_by == "device-owner-only"
    with pytest.raises(SystemExit):
        ap.parse_args(["check", "consent", "abc", "--accept", ",".join(ITEMS), "--present"])        # who confirms must be said
