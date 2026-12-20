# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Parsing MVT output into the one result model."""
import json

import pytest

from pegasus_check.errors import ParseError
from pegasus_check.results import Result, VERDICT_NONE, VERDICT_SUSPICIOUS, parse_output
from tests import synth
from tests.synth import alert, match, write_mvt_output


def parse(tmp_path, alerts, **kw):
    out = write_mvt_output(tmp_path / "out", alerts, **kw)
    return parse_output(out, "ios", "c0ffee000001", "2026-12-19T12:00:00Z", "2026-12-19", "netns")


def test_parsing_modules_counts_and_alerts(tmp_path):
    r = parse(tmp_path, [alert("LOW", "datausage", "synthetic note"), alert("INFORMATIONAL", "sms", "info")])
    got = {m.module: m.records for m in r.modules}
    assert {k: got[k] for k in ("sms", "safari_history", "datausage")} == {"sms": 3, "safari_history": 5, "datausage": 2}
    assert {m.module: m.alerts for m in r.modules}["datausage"] == 1
    assert r.counts["LOW"] == 1 and r.counts["INFORMATIONAL"] == 1 and r.counts["CRITICAL"] == 0
    assert r.timeline_rows == 1 and r.mvt_version == "2026-12-19" and r.sandbox == "netns"
    assert "alerts" not in [m.module for m in r.modules] and "info" not in [m.module for m in r.modules]


def test_a_planted_match_is_reported(tmp_path):
    r = parse(tmp_path, [alert("CRITICAL", "sms", "Found a known suspicious domain", matched=match())])
    assert r.verdict == VERDICT_SUSPICIOUS
    (a,) = r.matches
    assert (a.indicator_value, a.indicator_type, a.module, a.level) == (synth.PLANTED, "domains", "sms", "CRITICAL")
    assert r.counts["INDICATOR_MATCHES"] == 1
    assert [t.indicator_match for t in r.timeline] == [True]


def test_no_match_is_no_known_traces(tmp_path):
    r = parse(tmp_path, [])
    assert r.verdict == VERDICT_NONE and r.matches == [] and r.notes == []


def test_heuristic_alerts_stay_notes_even_when_high(tmp_path):
    # MVT reports a rooted phone as HIGH; that is not a hit on a spyware indicator
    r = parse(tmp_path, [alert("HIGH", "root_binaries", 'Found root binary "su"'), alert("MEDIUM", "aqf_packages", "x")])
    assert r.verdict == VERDICT_NONE
    assert len(r.notes) == 2 and r.counts["HIGH"] == 1


def test_a_critical_alert_without_indicator_is_still_suspicious(tmp_path):
    r = parse(tmp_path, [alert("CRITICAL", "tcc", "strong signal without list entry")])
    assert r.verdict == VERDICT_SUSPICIOUS and r.matches == []


def test_device_identifiers_never_enter_the_result(tmp_path):
    r = parse(tmp_path, [alert("LOW", "sms", "note")], with_identifiers=True)
    blob = json.dumps(r.to_dict())
    for secret in ("SYNTH-SERIAL-0001", "000000000000000", "SYNTHUDID", "+000000000"):
        assert secret not in blob


def test_round_trip_through_dict(tmp_path):
    r = parse(tmp_path, [alert("CRITICAL", "sms", "m", matched=match())])
    assert Result.from_dict(json.loads(json.dumps(r.to_dict()))).to_dict() == r.to_dict()


def test_bad_output_is_refused(tmp_path):
    with pytest.raises(ParseError):
        parse_output(tmp_path, "ios", "c", "t", "v", "s")                       # no info.json: did not finish
    out = write_mvt_output(tmp_path / "o2", [alert("WEIRD")])
    with pytest.raises(ParseError):
        parse_output(out, "ios", "c", "t", "v", "s")                            # unknown level
    out = write_mvt_output(tmp_path / "o3", [])
    (out / "alerts.json").write_text('{"not": "a list"}')
    with pytest.raises(ParseError):
        parse_output(out, "ios", "c", "t", "v", "s")


def test_indicator_dates_come_from_the_manifest(tmp_path, layout, lists):
    out = write_mvt_output(tmp_path / "o", [])
    sha = lists["items"][0]["sha256"]
    (out / "info.json").write_text(json.dumps({"mvt_version": "x", "ioc_files": ["/p/" + sha + ".stix2"]}))
    r = parse_output(out, "ios", "c", "t", "v", "s", manifest=lists)
    (use,) = r.indicators
    assert use.name == "Synthetic list A" and use.sources == ["Synthetic Org"]
    assert use.newest_entry == "2026-12-02" and use.fetched_at == lists["fetched_at"]
    assert r.newest_indicator_date == "2026-12-02" and r.indicator_fetch_date == lists["fetched_at"][:10]
