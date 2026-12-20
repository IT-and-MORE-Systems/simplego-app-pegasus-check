# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""A check from start to delete, with a fake MVT. Delete removes everything."""
import os
import pathlib

import pytest

from pegasus_check import indicators
from pegasus_check.checks import CheckStore
from pegasus_check.errors import FetchError, VaultError
from pegasus_check.results import VERDICT_NONE, VERDICT_SUSPICIOUS
from pegasus_check.vault import Vault
from tests import synth
from tests.conftest import FAST_KDF
from tests.synth import alert, match


def _phone_input(layout, cid):
    """Phone data lands in the work folder, as it does in a real check."""
    d = layout.work_dir(cid) / "acquired" / "backup"
    d.mkdir(parents=True)
    (d / "Manifest.db").write_text(synth.MARKER)
    return d


def _tree_bytes(root):
    for p in pathlib.Path(root).rglob("*"):
        if p.is_file():
            yield p, p.read_bytes()


def test_whole_lifecycle_with_a_planted_match(layout, consented):
    store, cid = consented("ios", [alert("CRITICAL", "sms", "known domain", matched=match())])
    store.prepare_workdir(cid)
    res = store.analyze(cid, _phone_input(layout, cid))
    assert res.verdict == VERDICT_SUSPICIOUS and res.matches[0].indicator_value == synth.PLANTED
    (item,) = store.list_history()
    assert item["verdict"] == VERDICT_SUSPICIOUS and item["indicator_newest"] == "2026-12-02" and item["state"] == "done"
    assert store.open_result(cid).to_dict() == res.to_dict()


def test_a_clean_run_gives_no_known_traces(layout, consented):
    store, cid = consented("android", [])
    res = store.analyze(cid, layout.work_dir(cid))
    assert res.verdict == VERDICT_NONE and store.list_history()[0]["verdict"] == VERDICT_NONE


def test_the_lists_given_to_mvt_are_the_stored_ones(layout, consented, lists):
    rt = synth.FakeRuntime([])
    store, cid = consented("ios", runtime=rt)
    store.analyze(cid, _phone_input(layout, cid))
    assert [pathlib.Path(p).name for p in rt.seen_stix] == [i["sha256"] + ".stix2" for i in lists["items"]]


def test_no_lists_no_check(layout, vault):
    from pegasus_check.consent import ITEMS, ROLE_USER
    store = CheckStore(layout, vault, runtime=synth.FakeRuntime([]))
    cid = store.new_check("ios")
    store.give_consent(cid, ITEMS, ROLE_USER, True)
    with pytest.raises(FetchError):
        store.analyze(cid, layout.work_dir(cid))


def test_phone_content_is_never_on_disk_in_plain_text_after_a_check(layout, consented):
    store, cid = consented("ios", [alert("LOW", "sms", "note " + synth.MARKER)])
    store.analyze(cid, _phone_input(layout, cid), keep_data=True)
    for p, data in _tree_bytes(layout.root):
        assert synth.MARKER.encode() not in data, p            # not in the result, key, meta or kept data
        assert b"SYNTH-SERIAL" not in data, p
    assert not layout.work_dir(cid).exists()                    # work folder with the copied data is gone


def test_kept_data_opens_with_the_key_only(layout, consented, tmp_path):
    store, cid = consented("ios", [])
    store.analyze(cid, _phone_input(layout, cid), keep_data=True)
    store.open_kept_data(cid, tmp_path / "opened")
    assert synth.MARKER in (tmp_path / "opened" / "sms.json").read_text()


def test_a_failed_check_still_wipes_the_phone_data(layout, consented):
    store, cid = consented("ios", runtime=synth.FakeRuntime([], fail=True))
    inp = _phone_input(layout, cid)
    with pytest.raises(RuntimeError):
        store.analyze(cid, inp)
    assert not layout.work_dir(cid).exists() and not inp.exists()
    assert store.list_history()[0]["state"] == "failed"


def test_delete_removes_everything_of_that_check(layout, consented):
    store, cid = consented("ios", [alert("CRITICAL", "sms", "m", matched=match())])
    store.analyze(cid, _phone_input(layout, cid), keep_data=True)
    other_store, other = consented("android", [])
    other_store.analyze(other, layout.work_dir(other))
    rep = store.delete_check(cid)
    assert rep.complete and rep.key_destroyed and rep.files >= 4
    assert not layout.check_dir(cid).exists() and not layout.work_dir(cid).exists()
    with pytest.raises(VaultError):
        store.open_result(cid)                                  # the key is gone
    assert [i["id"] for i in store.list_history()] == [other]   # the other check is untouched
    assert store.open_result(other)


def test_delete_all_leaves_only_vault_and_public_lists(layout, consented):
    store, a = consented("ios", [])
    store.analyze(a, _phone_input(layout, a), keep_data=True)
    b = store.new_check("android")                              # half-made check, never consented
    layout.work_dir("deadbeef0000").mkdir(parents=True)         # stray work folder
    (layout.work_dir("deadbeef0000") / "leftover").write_text(synth.MARKER)
    reps = store.delete_all()
    assert all(r.complete for r in reps)
    assert list(layout.checks.iterdir()) == [] and list(layout.work.iterdir()) == []
    left = sorted(str(p.relative_to(layout.root)).replace(os.sep, "/") for p in layout.root.rglob("*") if p.is_file())
    assert left[0] == "indicators/files/" + left[0].split("/")[-1] and "vault.json" in left
    assert all(x == "vault.json" or x.startswith("indicators/") for x in left)


def test_delete_report_counts_files_and_survives_double_delete(layout, consented):
    store, cid = consented("ios", [])
    store.analyze(cid, _phone_input(layout, cid))
    assert store.delete_check(cid).files > 0
    again = store.delete_check(cid)
    assert again.complete and again.files == 0


def test_history_needs_the_passphrase(layout, consented):
    store, cid = consented("ios", [])
    store.analyze(cid, _phone_input(layout, cid))
    with pytest.raises(VaultError):
        Vault.unlock(layout, "not the passphrase")
    assert CheckStore(layout, Vault.unlock(layout, "correct horse battery")).list_history()[0]["id"] == cid
