# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Consent cannot be skipped."""
import json

import pytest

from pegasus import consent
from pegasus.checks import CheckStore
from pegasus.cli import build_parser
from pegasus.consent import ITEMS
from pegasus.errors import ConsentRequired
from pegasus.vault import open_json, seal_json
from tests import synth


def test_owner_must_be_present():
    with pytest.raises(ConsentRequired):
        consent.confirm("c1", "ios", ITEMS, owner_present=False)


@pytest.mark.parametrize("missing", ITEMS)
def test_every_item_is_needed(missing):
    with pytest.raises(ConsentRequired) as e:
        consent.confirm("c1", "ios", [i for i in ITEMS if i != missing], owner_present=True)
    assert missing in str(e.value)


def test_record_belongs_to_one_check_and_platform():
    rec = consent.confirm("c1", "ios", ITEMS, True)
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
        store.give_consent(cid, ITEMS[:-1], owner_present=True)
    with pytest.raises(ConsentRequired):
        store.give_consent(cid, ITEMS, owner_present=False)
    with pytest.raises(ConsentRequired):
        store.prepare_workdir(cid)


def test_a_consent_copied_from_another_check_is_refused(layout, vault, lists):
    store = CheckStore(layout, vault, runtime=synth.FakeRuntime([]))
    a, b = store.new_check("ios"), store.new_check("ios")
    store.give_consent(a, ITEMS, True)
    meta_a, key_a = store._read_meta(a)
    meta_b, key_b = store._read_meta(b)
    meta_b["consent"] = meta_a["consent"]              # forged: consent of check A pasted into check B
    store._write_meta(b, key_b, meta_b)
    with pytest.raises(ConsentRequired):
        store.prepare_workdir(b)


def test_consent_for_ios_does_not_cover_android(layout, vault, lists):
    store = CheckStore(layout, vault, runtime=synth.FakeRuntime([]))
    cid = store.new_check("ios")
    store.give_consent(cid, ITEMS, True)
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
    # the one flag that exists says what it is: the owner is here
    assert "--owner-present" in flags
