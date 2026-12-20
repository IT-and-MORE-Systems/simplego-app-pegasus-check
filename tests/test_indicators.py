# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
import datetime
import hashlib
import json

import pytest

from pegasus_check import indicators
from pegasus_check.errors import FetchError, TorUnavailable
from pegasus_check.torfetch import TorFetcher
from tests import synth


def test_update_records_source_and_dates(layout):
    srv = synth.FakeIndicatorServer([
        ("List A", ["Org One", "Org Two"], ["a.example.org", "b.example.org"], "2026-11-05T10:00:00.000Z"),
        ("List B", ["Org Three"], ["c.example.org"], "2026-12-02T10:00:00.000Z")])
    now = datetime.datetime(2026, 12, 19, 8, 30, tzinfo=datetime.timezone.utc)
    man = indicators.update(layout, srv, now=now)
    assert man["via"] == "tor" and man["fetched_at"] == "2026-12-19T08:30:00Z"
    a, b = man["items"]
    assert a["name"] == "List A" and a["sources"] == ["Org One", "Org Two"]
    assert a["url"].startswith("https://raw.githubusercontent.com/") and a["entries"] == 2
    assert a["newest_entry"] == "2026-11-05" and b["newest_entry"] == "2026-12-02"
    for i in man["items"]:
        assert hashlib.sha256((layout.indicator_files / (i["sha256"] + ".stix2")).read_bytes()).hexdigest() == i["sha256"]
    s = indicators.summary(man, now=now)
    assert s == {"present": True, "fetched": "2026-12-19", "newest_entry": "2026-12-02", "age_days": 0,
                 "stale": False, "lists": 2, "entries": 3}


def test_the_date_of_the_lists_is_shown_when_they_are_old(layout):
    srv = synth.FakeIndicatorServer([("L", [], ["a.example.org"], "2026-01-01T00:00:00.000Z")])
    man = indicators.update(layout, srv, now=datetime.datetime(2026, 11, 1, tzinfo=datetime.timezone.utc))
    s = indicators.summary(man, now=datetime.datetime(2026, 12, 19, tzinfo=datetime.timezone.utc))
    assert s["stale"] and s["age_days"] == 48 and s["fetched"] == "2026-11-01"


def test_no_tor_no_download_and_old_lists_stay(layout):
    ok = synth.FakeIndicatorServer([("L", [], ["a.example.org"], "2026-01-01T00:00:00.000Z")])
    first = indicators.update(layout, ok)
    off = synth.FakeIndicatorServer([("New", [], ["z.example.org"], "2026-12-01T00:00:00.000Z")], tor=False)
    with pytest.raises(TorUnavailable):
        indicators.update(layout, off)
    assert off.calls == []                                   # not even the index was requested
    assert indicators.load_manifest(layout) == first


def test_a_file_that_is_not_stix_is_refused(layout):
    srv = synth.FakeIndicatorServer([("L", [], ["a.example.org"], "2026-01-01T00:00:00.000Z")])
    url = [u for u in srv.files if u.endswith(".stix2")][0]
    srv.files[url] = b"<html>not a bundle</html>"
    with pytest.raises(FetchError):
        indicators.update(layout, srv)
    srv.files[url] = json.dumps({"type": "something-else"}).encode()
    with pytest.raises(FetchError):
        indicators.update(layout, srv)
    assert indicators.load_manifest(layout) is None


def test_a_changed_stored_file_is_detected(layout, lists):
    f = next(layout.indicator_files.glob("*.stix2"))
    f.write_text(f.read_text().replace(synth.PLANTED, "changed.example.org"))
    with pytest.raises(FetchError):
        indicators.active_files(layout)


def test_fetcher_only_talks_https_to_the_known_hosts():
    f = TorFetcher(socks=("127.0.0.1", 9))
    for bad in ("http://raw.githubusercontent.com/x", "https://evil.example.org/x", "ftp://raw.githubusercontent.com/x"):
        with pytest.raises(FetchError):
            f.fetch(bad)


def test_no_tor_means_failure_not_a_direct_connection():
    # port 9 on localhost: nothing listens, there is no fallback to the open internet
    with pytest.raises(TorUnavailable):
        TorFetcher(socks=("127.0.0.1", 9), timeout=3).fetch("https://raw.githubusercontent.com/x/y/main/z")
