# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""The real, pinned MVT as a separate process, on MVT's public test artifacts
and our synthetic indicator list. Run in WSL or Linux:

    PEGASUS_CHECK_MVT_VENV=/path/to/mvt-venv PEGASUS_CHECK_MVT_ARTIFACTS=/path/to/mvt/tests/artifacts pytest tests/test_mvt_integration.py

No phone is involved. The public artifacts are downloaded by
tools/fetch_mvt_test_artifacts.sh into a cache outside this repository.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys

import pytest

from pegasus_check import agekeys, indicators
from pegasus_check.checks import CheckStore
from pegasus_check.consent import ITEMS, ROLE_USER
from pegasus_check.mvtrun import MvtRuntime, sandbox_available
from pegasus_check.results import VERDICT_NONE, VERDICT_SUSPICIOUS
from tests import synth
from tests.conftest import MVT_ARTIFACTS, MVT_VENV, needs_mvt

pytestmark = needs_mvt


@pytest.fixture(scope="module")
def runtime():
    return MvtRuntime(MVT_VENV)


def _store(layout, vault, runtime, domains, modified="2026-12-02T00:00:00.000Z"):
    srv = synth.FakeIndicatorServer([("Synthetic planted list", ["Synthetic Org"], domains, modified)])
    man = indicators.update(layout, srv)
    return CheckStore(layout, vault, runtime=runtime), man


def _copy_backup(layout, cid):
    dst = layout.work_dir(cid) / "acquired" / "ios_backup"
    shutil.copytree(pathlib.Path(MVT_ARTIFACTS) / "ios_backup", dst)
    return dst


def test_the_pinned_mvt_is_installed_exactly_as_locked(runtime):
    info = runtime.verify()
    assert info["mvt_version"] == "2026.12.17" and info["packages"] > 20


def test_mvt_runs_without_any_network():
    if not sandbox_available():
        pytest.skip("no network namespace here")
    code = "import socket,sys\ntry:\n socket.create_connection(('1.1.1.1',53),timeout=3)\n print('CONNECTED')\nexcept OSError:\n print('no network')\n"
    r = subprocess.run(["unshare", "-rn", sys.executable, "-c", code], capture_output=True, text=True, timeout=30)
    assert r.stdout.strip() == "no network"


def test_a_planted_match_in_public_ios_data_is_reported(layout, vault, runtime):
    store, man = _store(layout, vault, runtime, [synth.PLANTED])
    cid = store.new_check("ios")
    store.give_consent(cid, ITEMS, ROLE_USER, True)
    store.prepare_workdir(cid)
    res = store.analyze(cid, _copy_backup(layout, cid))
    assert res.verdict == VERDICT_SUSPICIOUS
    (m,) = res.matches
    assert (m.indicator_value, m.module, m.indicator_type) == (synth.PLANTED, "sms", "domains")
    assert res.sandbox == ("netns" if sandbox_available() else "env") and res.mvt_version == "2026.12.17"
    assert res.indicators[0].name == "Synthetic planted list" and res.indicator_fetch_date == man["fetched_at"][:10]
    assert len(res.modules) >= 10 and res.timeline[0].indicator_match
    for p in layout.root.rglob("*"):                       # the matched text is nowhere in plain text on disk
        if p.is_file() and layout.indicators not in p.parents:        # (the public lists themselves are plain)
            assert synth.PLANTED.encode() not in p.read_bytes(), p


def test_the_same_data_with_another_list_gives_no_known_traces(layout, vault, runtime):
    store, _ = _store(layout, vault, runtime, ["unrelated.example.org"])
    cid = store.new_check("ios")
    store.give_consent(cid, ITEMS, ROLE_USER, True)
    store.prepare_workdir(cid)
    res = store.analyze(cid, _copy_backup(layout, cid))
    assert res.verdict == VERDICT_NONE and res.matches == []
    assert res.counts["INFORMATIONAL"] >= 1                  # MVT noted the Lockdown Mode setting; not a verdict


def test_android_through_an_age_encrypted_acquisition(layout, vault, runtime, tmp_path):
    store, _ = _store(layout, vault, runtime, ["unrelated.example.org"])
    cid = store.new_check("android")
    store.give_consent(cid, ITEMS, ROLE_USER, True)
    recipient = store.android_age_recipient(cid)
    enc = tmp_path / "acq.zip.age"
    flat = shutil.make_archive(str(tmp_path / "acq"), "zip", pathlib.Path(MVT_ARTIFACTS) / "androidqf")
    agekeys.encrypt_file(recipient, flat, enc)             # stands in for AndroidQF's encrypted archive
    store.prepare_workdir(cid)
    res = store.analyze(cid, enc)
    assert res.platform == "android" and res.verdict == VERDICT_NONE
    mods = {m.module for m in res.modules}
    assert {"aqf_packages", "root_binaries"} <= mods
    assert res.counts["HIGH"] >= 1 and len(res.notes) >= 5     # rooted test phone: HIGH notes, no verdict
    assert not layout.work_dir(cid).exists()


def test_delete_after_a_real_check_removes_everything(layout, vault, runtime):
    store, _ = _store(layout, vault, runtime, [synth.PLANTED])
    cid = store.new_check("ios")
    store.give_consent(cid, ITEMS, ROLE_USER, True)
    store.prepare_workdir(cid)
    store.analyze(cid, _copy_backup(layout, cid), keep_data=True)
    assert (layout.check_dir(cid) / "data.sealed").stat().st_size > 1000
    rep = store.delete_check(cid)
    assert rep.complete
    assert not layout.check_dir(cid).exists() and not layout.work_dir(cid).exists()
    assert store.list_history() == []


def test_mvt_cannot_start_without_the_pinned_lock(tmp_path):
    from pegasus_check.errors import RuntimeProblem
    rt = MvtRuntime(tmp_path / "empty")
    with pytest.raises(RuntimeProblem):
        rt.verify()
