# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
import os
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engine"))
sys.path.insert(0, str(ROOT))

from pegasus_check import indicators                       # noqa: E402
from pegasus_check.checks import CheckStore                 # noqa: E402
from pegasus_check.consent import ITEMS, ROLE_USER                     # noqa: E402
from pegasus_check.paths import Layout                      # noqa: E402
from pegasus_check.vault import Vault                       # noqa: E402
from tests import synth                               # noqa: E402

FAST_KDF = {"name": "scrypt", "n": 2 ** 10, "r": 8, "p": 1}     # tests only


@pytest.fixture
def layout(tmp_path):
    lay = Layout(tmp_path / "home")
    lay.ensure()
    return lay


@pytest.fixture
def vault(layout):
    return Vault.create(layout, "correct horse battery", kdf=FAST_KDF)


@pytest.fixture
def lists(layout):
    """Indicator lists fetched through the fake server (the production code path)."""
    srv = synth.FakeIndicatorServer([("Synthetic list A", ["Synthetic Org"], [synth.PLANTED, "other.example.org"],
                                      "2026-12-02T00:00:00.000Z")])
    return indicators.update(layout, srv, now=None)


@pytest.fixture
def consented(layout, vault, lists):
    def make(platform="ios", alerts=None, runtime=None):
        store = CheckStore(layout, vault, runtime=runtime or synth.FakeRuntime(alerts or []))
        cid = store.new_check(platform)
        store.give_consent(cid, ITEMS, ROLE_USER, True)
        return store, cid
    return make


MVT_VENV = os.environ.get("PEGASUS_CHECK_MVT_VENV")
MVT_ARTIFACTS = os.environ.get("PEGASUS_CHECK_MVT_ARTIFACTS")

needs_mvt = pytest.mark.skipif(not (MVT_VENV and MVT_ARTIFACTS and os.path.isdir(MVT_ARTIFACTS or "")),
                               reason="set PEGASUS_CHECK_MVT_VENV and PEGASUS_CHECK_MVT_ARTIFACTS (see docs/DEVELOPMENT.md)")
