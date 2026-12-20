# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""Synthetic test data, all made here. Nothing in it comes from a phone.

- STIX2 bundles with clearly fake indicators (example.org and similar).
- A folder shaped like MVT's JSON output (our own reconstruction of the
  documented file names and fields), for the parser and lifecycle tests.
- A fake indicator server and a fake runtime, so the tests do not need MVT
  or a network. The real-MVT tests live in test_mvt_integration.py and use
  MVT's public test artifacts plus the synthetic STIX file from here.
"""
import json
import pathlib

import yaml

from pegasus_check.mvtrun import RunInfo

MARKER = "MARKER-7f3a9c-private-text"      # stands for private phone content
PLANTED = "badbadbad.example.org"           # the planted indicator (fake domain)


def stix_bundle(domains, name="SYNTHETIC TEST LIST (not real malware)", modified="2026-12-02T00:00:00.000Z"):
    mal = "malware--11111111-1111-4111-8111-111111111111"
    objs = [{"type": "malware", "spec_version": "2.1", "id": mal, "created": modified, "modified": modified,
             "name": name, "is_family": False}]
    for i, d in enumerate(domains):
        iid = "indicator--22222222-2222-4222-8222-%012d" % i
        objs.append({"type": "indicator", "spec_version": "2.1", "id": iid, "created": modified,
                     "modified": modified, "indicator_types": ["malicious-activity"],
                     "pattern": "[domain-name:value='%s']" % d, "pattern_type": "stix",
                     "pattern_version": "2.1", "valid_from": modified})
        objs.append({"type": "relationship", "spec_version": "2.1",
                     "id": "relationship--33333333-3333-4333-8333-%012d" % i, "created": modified,
                     "modified": modified, "relationship_type": "indicates", "source_ref": iid, "target_ref": mal})
    return {"type": "bundle", "id": "bundle--44444444-4444-4444-8444-444444444444", "objects": objs}


def write_stix(path, domains, **kw):
    pathlib.Path(path).write_text(json.dumps(stix_bundle(domains, **kw), indent=2))
    return path


class FakeIndicatorServer:
    """Stands in for TorFetcher: serves an index and the files it names."""

    def __init__(self, lists, tor=True):
        # lists: [(name, sources, domains, modified)]
        self.tor = tor
        self.files = {}
        entries = []
        for n, (name, sources, domains, modified) in enumerate(lists):
            path = "lists/list%d.stix2" % n
            self.files["https://raw.githubusercontent.com/example-org/example-repo/main/" + path] = json.dumps(
                stix_bundle(domains, name=name, modified=modified)).encode()
            entries.append({"type": "github", "name": name, "sources": sources, "references": ["https://example.org/ref"],
                            "github": {"owner": "example-org", "repo": "example-repo", "branch": "main", "path": path}})
        from pegasus_check.indicators import INDEX_URL
        self.files[INDEX_URL] = yaml.safe_dump({"indicators": entries}).encode()
        self.calls = []

    def is_tor(self):
        return self.tor

    def fetch(self, url):
        self.calls.append(url)
        return self.files[url], {}


def write_mvt_output(out, alerts, modules=None, with_identifiers=True):
    """A folder shaped like MVT's output. `alerts` are dicts as in alerts.json."""
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "info.json").write_text(json.dumps({"target_path": "/synthetic", "mvt_version": "2026.12.17",
                                               "date": "2026-12-19 12:00:00.000000", "ioc_files": [], "hashes": []}))
    (out / "alerts.json").write_text(json.dumps(alerts))
    for mod, n in (modules or {"sms": 3, "safari_history": 5, "datausage": 2}).items():
        (out / (mod + ".json")).write_text(json.dumps([{"i": i, "text": MARKER} for i in range(n)]))
        det = [a for a in alerts if a["module"] == mod]
        if det:
            (out / (mod + "_detected.json")).write_text(json.dumps(det))
    (out / "timeline.csv").write_text('"Event Time","Module","Message","Event"\n"2026-12-01","sms","%s","{}"\n' % MARKER)
    (out / "command.log").write_text("log " + MARKER)
    if with_identifiers:
        (out / "backup_info.json").write_text(json.dumps({"Serial Number": "SYNTH-SERIAL-0001", "IMEI": "000000000000000",
                                                          "Phone Number": "+000000000", "Unique Identifier": "SYNTHUDID"}))
    return out


def alert(level="LOW", module="sms", message="synthetic note", matched=None, event_time="2026-12-01 10:00:00"):
    return {"level": level, "module": module, "message": message, "event_time": event_time, "event": {},
            "matched_indicator": matched}


def match(value=PLANTED, typ="domains", name="SYNTHETIC TEST LIST (not real malware)", stix="list.stix2"):
    return {"value": value, "type": typ, "name": name, "stix2_file_name": stix}


class FakeRuntime:
    """Stands in for MvtRuntime: writes a prepared MVT-shaped output."""

    sandbox = "netns"

    def __init__(self, alerts, fail=False):
        self.alerts = alerts
        self.fail = fail
        self.seen_stix = []
        self.touched_input = None

    def ios_is_encrypted(self, d):
        return False

    def _run(self, out, stix, work):
        self.seen_stix = [str(s) for s in stix]
        if self.fail:
            raise RuntimeError("synthetic failure after phone data was copied")
        write_mvt_output(out, self.alerts)
        (pathlib.Path(out) / "info.json").write_text(json.dumps({
            "target_path": "x", "mvt_version": "2026.12.17", "date": "d", "hashes": [],
            "ioc_files": [pathlib.Path(s).name for s in stix]}))
        return RunInfo(0, 0.1, "netns", "2026.12.17")

    def ios_check_backup(self, backup_dir, out_dir, stix_files, work_dir):
        self.touched_input = str(backup_dir)
        return self._run(out_dir, stix_files, work_dir)

    def android_check_androidqf(self, path, out_dir, stix_files, work_dir):
        self.touched_input = str(path)
        return self._run(out_dir, stix_files, work_dir)
