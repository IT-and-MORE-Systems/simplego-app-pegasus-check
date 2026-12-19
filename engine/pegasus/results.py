# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2026 IT and More Systems (SimpleGo)
"""One result model for iPhone and Android, built from MVT's JSON output.

MVT writes (into the folder given with -o): `info.json`, `alerts.json` (every
alert with level, module, message, event time and, for a hit on an indicator
list, `matched_indicator`), one `<module>.json` per module that ran, and
`<module>_detected.json` with that module's alerts. We read those and nothing
else. Device identifiers (backup_info.json, UDIDs, serial numbers, phone
numbers) are never copied into the result.

Verdict rule (deliberately narrow, see docs/RESULT_MODEL.md):
  suspicious_trace  at least one alert matched an entry of an indicator list,
                    or MVT reports a CRITICAL alert
  no_known_traces   everything else. Heuristic alerts (LOW, MEDIUM, HIGH
                    without an indicator, for example "root binary found")
                    stay visible as `notes`, never as a verdict.
"""
import csv
import dataclasses
import json
import pathlib
from dataclasses import dataclass, field

from .errors import ParseError

SCHEMA = 1
LEVELS = ("INFORMATIONAL", "LOW", "MEDIUM", "HIGH", "CRITICAL")
VERDICT_SUSPICIOUS = "suspicious_trace"
VERDICT_NONE = "no_known_traces"
_NOT_MODULES = {"alerts", "info", "urls", "command", "timeline", "alerts_timeline"}
_MAX_MSG = 600


@dataclass
class IndicatorUse:
    name: str
    sources: list
    sha256: str
    fetched_at: str
    newest_entry: str
    entries: int
    url: str = ""


@dataclass
class ModuleRun:
    module: str
    records: int
    alerts: int


@dataclass
class Alert:
    level: str
    module: str
    message: str
    event_time: str
    indicator_match: bool
    indicator_type: str = ""
    indicator_name: str = ""
    indicator_value: str = ""
    indicator_list: str = ""     # file name of the list that matched


@dataclass
class TimelineEntry:
    time: str
    module: str
    message: str
    indicator_match: bool


@dataclass
class Result:
    schema: int
    check_id: str
    platform: str
    created_at: str
    mvt_version: str
    sandbox: str
    verdict: str
    indicators: list = field(default_factory=list)
    modules: list = field(default_factory=list)
    counts: dict = field(default_factory=dict)
    alerts: list = field(default_factory=list)
    timeline: list = field(default_factory=list)
    timeline_rows: int = 0
    lists_stale: bool = False

    def to_dict(self):
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d):
        if d.get("schema") != SCHEMA:
            raise ParseError("unknown result schema")
        r = cls(**{k: v for k, v in d.items() if k in {f.name for f in dataclasses.fields(cls)}})
        r.indicators = [IndicatorUse(**i) for i in d["indicators"]]
        r.modules = [ModuleRun(**m) for m in d["modules"]]
        r.alerts = [Alert(**a) for a in d["alerts"]]
        r.timeline = [TimelineEntry(**t) for t in d["timeline"]]
        return r

    # -- derived views used by the screens --------------------------------
    @property
    def matches(self):
        return [a for a in self.alerts if a.indicator_match]

    @property
    def notes(self):
        return [a for a in self.alerts if not a.indicator_match and a.level != "CRITICAL"]

    @property
    def newest_indicator_date(self):
        return max((i.newest_entry for i in self.indicators), default="")

    @property
    def indicator_fetch_date(self):
        return max((i.fetched_at[:10] for i in self.indicators), default="")


def _load(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ParseError("cannot read %s" % pathlib.Path(path).name) from e


def _indicator_uses(info, manifest):
    by_sha = {i["sha256"]: i for i in (manifest or {}).get("items", [])}
    uses = []
    for f in info.get("ioc_files", []):
        stem = pathlib.Path(f).name.rsplit(".", 1)[0]
        m = by_sha.get(stem)
        if m:
            uses.append(IndicatorUse(m["name"], m["sources"], m["sha256"], m["fetched_at"],
                                     m["newest_entry"], m["entries"], m["url"]))
        else:
            uses.append(IndicatorUse(pathlib.Path(f).name, [], "", "", "", 0, ""))
    return uses


def parse_output(out_dir, platform, check_id, created_at, mvt_version, sandbox, manifest=None,
                 lists_stale=False) -> Result:
    out = pathlib.Path(out_dir)
    if not (out / "info.json").is_file():
        raise ParseError("MVT wrote no info.json: the check did not complete")
    info = _load(out / "info.json")
    raw_alerts = _load(out / "alerts.json") if (out / "alerts.json").is_file() else []
    if not isinstance(raw_alerts, list):
        raise ParseError("alerts.json has an unexpected shape")
    alerts = []
    for a in raw_alerts:
        level = str(a.get("level", "")).upper()
        if level not in LEVELS:
            raise ParseError("unknown alert level")
        mi = a.get("matched_indicator")
        msg = str(a.get("message", ""))[:_MAX_MSG]
        alerts.append(Alert(
            level=level, module=str(a.get("module", "")), message=msg,
            event_time=str(a.get("event_time") or ""), indicator_match=bool(mi),
            indicator_type=str((mi or {}).get("type", "")), indicator_name=str((mi or {}).get("name", "")),
            indicator_value=str((mi or {}).get("value", ""))[:200],
            indicator_list=str((mi or {}).get("stix2_file_name", ""))))
    per_module = {}
    for a in alerts:
        per_module[a.module] = per_module.get(a.module, 0) + 1
    modules = []
    for p in sorted(out.glob("*.json")):
        stem = p.stem
        if stem.endswith("_detected") or stem in _NOT_MODULES:
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        n = len(data) if isinstance(data, (list, dict)) else 1
        modules.append(ModuleRun(stem, n, per_module.get(stem, 0)))
    counts = {lv: sum(1 for a in alerts if a.level == lv) for lv in LEVELS}
    counts["INDICATOR_MATCHES"] = sum(1 for a in alerts if a.indicator_match)
    suspicious = any(a.indicator_match or a.level == "CRITICAL" for a in alerts)
    timeline = sorted(
        (TimelineEntry(a.event_time, a.module, a.message, a.indicator_match)
         for a in alerts if a.indicator_match or a.level in ("HIGH", "CRITICAL")),
        key=lambda t: (t.time == "", t.time))
    rows = 0
    tl = out / "timeline.csv"
    if tl.is_file():
        with open(tl, newline="", encoding="utf-8") as f:
            rows = max(sum(1 for _ in csv.reader(f)) - 1, 0)
    return Result(schema=SCHEMA, check_id=check_id, platform=platform, created_at=created_at,
                  mvt_version=mvt_version, sandbox=sandbox,
                  verdict=VERDICT_SUSPICIOUS if suspicious else VERDICT_NONE,
                  indicators=_indicator_uses(info, manifest), modules=modules, counts=counts,
                  alerts=alerts, timeline=timeline, timeline_rows=rows, lists_stale=lists_stale)
