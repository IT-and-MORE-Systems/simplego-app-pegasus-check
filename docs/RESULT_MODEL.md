# Result model and wording

## From MVT's files to one result

MVT writes, into the folder given with `-o`:

| File | Content | What we take |
|---|---|---|
| `info.json` | MVT version, date, indicator files used | the list of files, mapped by SHA-256 to our manifest: name, source, fetch date, newest entry |
| `alerts.json` | every alert: `level`, `module`, `message`, `event_time`, `event`, `matched_indicator` | level, module, message (cut at 600 characters), event time, and for a match the indicator's type, value, list name |
| `<module>.json` | the records of one module | only the number of records, so we can say "12 data sources, 3,824 records" |
| `<module>_detected.json` | the module's alerts | not read (alerts.json has them all) |
| `timeline.csv` | all records in time order | only the number of rows |
| `backup_info.json` and similar | device information (serial, IMEI, UDID, phone number) | **never read into the result** (counted as a module only) |
| `command.log` | MVT's log | not read |

The result (`results.Result`) holds: schema, check id, platform, time, MVT version, sandbox mode, verdict, the indicator lists used (name, sources, hash, fetch date, newest entry date, entries), the modules that ran with their record counts and alert counts, counts per level, the alerts, a timeline of the findings, the number of timeline rows, and whether the lists were stale.

## Verdict rule

MVT's levels are INFORMATIONAL, LOW, MEDIUM, HIGH and CRITICAL. They are **not** all about spyware: for example MVT reports a root tool on a rooted Android phone as HIGH, and an app installed from a browser as MEDIUM. Both are worth a look and neither is a trace of spyware.

| Condition | Verdict | Headline |
|---|---|---|
| at least one alert has `matched_indicator` (a hit on an entry of an indicator list), or MVT reports a CRITICAL alert | `suspicious_trace` | Suspicious trace found |
| anything else | `no_known_traces` | No known traces found |

Alerts without a match stay in the result as **notes** (`Result.notes`) and are shown on the "no known traces" screen as "notes for a second look", never as a verdict.

The rule is deliberately narrow. An alarm screen for every HIGH alert would frighten people who only rooted their phone. A quiet "no known traces" with notes keeps the two apart. This is an open point for the owner of the project (see the report).

## Wording rules

1. Only two headlines exist. They are the keys `result_none.headline` and `result_susp.headline`.
2. The App never says that a phone is clean or safe, and never says "you are infected". The list `wording.FORBIDDEN` (English and German) is checked by the tests against every result text.
3. "No known traces found" always comes with: public lists cannot prove that a phone is free of spyware (`result_none.not_proof`), and with the date of the lists (`result.lists_line`: fetched on, newest entry).
4. "Suspicious trace found" always says what was found (module, type, value, list), that it can be a false alarm, what to do (keep the phone, do not reset it, use another device, contact experts) and names Amnesty International Security Lab, the Access Now Digital Security Helpline and, for journalists, the RSF Digital Security Lab.
5. If the lists are older than 14 days the result says so.
6. The result screen shows which MVT version ran and that it ran without network access.

## Indicator dates

Every manifest entry has `fetched_at` (when we downloaded it over Tor) and `newest_entry` (the newest `modified` date of an indicator in the file). The start screen, the progress screen, the result and the history all show them. A history entry keeps the newest-entry date of the lists that check used, so an old "no known traces" is always read against the lists of its day.
