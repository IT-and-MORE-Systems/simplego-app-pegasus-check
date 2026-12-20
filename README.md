<p align="center"><img src=".github/assets/simplego_pegasus-check_banner.png" alt="SimpleGo Pegasus Check" width="100%"></p>

<h1 align="center">SimpleGo Pegasus Check</h1>

<p align="center"><strong>A friendly, offline front end for checking a phone for known traces of mercenary spyware.</strong></p>
<p align="center">For journalists, agencies and people at risk: iPhone and Android, consent first, honest results, everything stays on the laptop.</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-AGPL--3.0-blue" alt="License AGPL-3.0">
  <img src="https://img.shields.io/badge/version-0.1.0--alpha-orange" alt="Version 0.1.0-alpha">
  <img src="https://img.shields.io/badge/platform-PC%20(Linux%2C%20WSL)%20%7C%20SimpleGo%20OS%20(planned)-lightgrey" alt="Platform">
</p>

## State

**Engine and screens on the PC, not yet in SimpleGo OS.** The engine (Python), the Android quick check engine (Kotlin) and the design screens run and are tested on a PC, in Linux or WSL (Python) and on the JVM (Kotlin). Nothing here has been tried on a real phone: no phone was scanned while building it, and the tests use only public test data and synthetic data. The App's host side in SimpleGo OS does not exist yet.

> **Not yet reviewed by a person.** The help texts (English and German) and the contact addresses of the expert organisations (Access Now, Amnesty International Security Lab, RSF Digital Security Lab) have **not been read and checked by a person yet**. They were written from sources that were opened on 2026-12-19 (see [docs/SOURCES.md](docs/SOURCES.md)); some pages could not be opened and are marked "excerpt only". Facts about companies, products, settings and help organisations change quickly. Check a contact address on the organisation's own website before you rely on it. The German texts in particular need a native review.

## What it is

`simplego.pegasus-check` is an App for SimpleGo OS (Linux) that checks iPhones and Android phones for known traces of mercenary spyware such as Pegasus and Predator. It does not do the checking itself. At setup it installs a pinned version of the [Mobile Verification Toolkit (MVT)](https://github.com/mvt-project/mvt) from PyPI, hash-checked, into its own environment (MVT is never part of this repository or of our package), starts it as a separate program, reads the JSON it writes and explains the result in plain English and German.

**SimpleGo Pegasus Check is independent. It is not affiliated with or endorsed by Amnesty International** (or by the MVT project). MVT and Amnesty International are named here only factually: MVT is the program we run, and Amnesty International's Security Lab publishes some of the public indicator lists we compare with and is one of the places to get expert help. No logos of third parties are used.

| Part | What it does |
|---|---|
| Consent | Before every check the person who uses the phone (the "Data Owner" of MVT's licence: for a company phone the employee, not only the company) confirms, in person, what is read, what it means for privacy, where the results stay and how they are deleted. No check without it. There is no hidden or remote mode. |
| Indicator lists | Public lists of known traces, fetched over Tor and stored with their source and date. The date is shown on every result. |
| iPhone | An encrypted backup over USB (pymobiledevice3, as MVT now recommends), then `mvt-ios`. |
| Android | A collection with AndroidQF (MVT's replacement for the removed `check-adb`), encrypted with age while it is written, then `mvt-android`. |
| Result | One model for both: what was checked, which lists with which date, matches with severity and explanation, a timeline. Two headlines only: "No known traces found" and "Suspicious trace found". |
| Delete | One action removes a check for good: the result, its key and every file. |
| Knowledge and help | An offline section in English and German: what mercenary spyware is, zero-click attacks, who is targeted, warning signs, protection, what the check can and cannot find, what to do after a suspicious finding, a glossary and a FAQ. Every text is dated and its sources are listed in [docs/SOURCES.md](docs/SOURCES.md). |

## What it does not do

- It never says that a phone is "clean" or "safe". Public indicator lists cannot prove that. The wording is "no known traces found", with that note.
- It never says "you are infected". A match is a "suspicious trace" and points to experts: Amnesty International Security Lab and the Access Now Digital Security Helpline.
- It does not remove spyware, does not jailbreak, and does not send anything anywhere. The only network use is the Tor download of the public lists.

## Mobile version (2026-12-20)

SimpleGo Pegasus Check also comes in a mobile version. **The thorough check stays on the laptop.** The mobile version holds the whole help section (the same texts as on the laptop, from one shared data source in `shared/`) and, on Android, a **quick check** of the phone itself: installed apps and their signing certificates, device admin apps, enabled accessibility services, VPN apps and user-installed CA certificates, compared with the public lists (fetched over Tor through Orbot). Its result always says that only the laptop check is thorough and that spyware on the same phone could hide from an app on that phone. The Android engine (Kotlin) is built and tested on the PC; no app was installed on any phone. The iPhone companion and the SimpleGo Phone help App are plans. See [docs/MOBILE.md](docs/MOBILE.md).

<p align="center"><img src="docs/screens/mobile/overview.en.png" alt="SimpleGo Pegasus Check mobile screens" width="100%"></p>

## Screens

The design proposal, as images in English and German, is in [docs/screens/](docs/screens/): start, consent, connect the phone (iPhone and Android), progress, the two results, history, delete, indicator lists, and the knowledge and help section.

<p align="center"><img src="docs/screens/pegasus-check-design.en.gif" alt="SimpleGo Pegasus Check design" width="80%"></p>

## Getting started

Needs Linux or WSL (MVT does not run natively on Windows), Python 3.11+, and for the real checks a Tor SOCKS port.

```sh
# the engine's own environment (hash-locked)
python3 -m venv .venv && .venv/bin/pip install --require-hashes -r engine/requirements-dev.lock -r engine/requirements.lock
# MVT in its own environment (hash-locked, pinned)
python3 -m venv mvt-venv && mvt-venv/bin/pip install --require-hashes --no-deps -r engine/pegasus_check/data/mvt-requirements.txt

# unit tests (no MVT, no network)
.venv/bin/python -m pytest -q

# with the real MVT on its public test artifacts
tools/fetch_mvt_test_artifacts.sh
PEGASUS_CHECK_MVT_VENV=$PWD/mvt-venv PEGASUS_CHECK_MVT_ARTIFACTS=$HOME/.cache/simplego-pegasus-check/mvt-src/tests/artifacts .venv/bin/python -m pytest -q
```

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for the command line, the screens and the tools.

## Documentation

| Document | Content |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | parts, data flow, trust boundaries |
| [docs/SECURITY_MODEL.md](docs/SECURITY_MODEL.md) | what is encrypted how, keys, deleting, what it does not protect against |
| [docs/RESULT_MODEL.md](docs/RESULT_MODEL.md) | MVT output to one result, the verdict rule, the wording rules |
| [docs/MOBILE.md](docs/MOBILE.md) | the mobile version: shared data, Android quick check, iPhone and Phone plans |
| [shared/help/FORMAT.md](shared/help/FORMAT.md) | the shared help data format |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | build, tests, screens, regenerating images |
| [docs/SOURCES.md](docs/SOURCES.md) | sources of the help texts with dates, and the licence or terms of every indicator-list source |
| [docs/LEGAL.md](docs/LEGAL.md) | third-party components, the MVT licence and how we use MVT |
| [docs/DISCLAIMER.md](docs/DISCLAIMER.md) | disclaimer (EN/DE) |
| [docs/TRADEMARK.md](docs/TRADEMARK.md) | trademark notice (EN/DE) |

## Licence

| Part | Licence |
|---|---|
| Our code (`engine`, `android`, `tests`, `tools`), the texts (`shared`) and the screens | GNU AGPL-3.0 ([LICENSE](LICENSE)) |
| MVT, AndroidQF (separate programs, installed by you, not part of this repository) | MVT License 1.1 |
| pymobiledevice3 (separate program) | GPL-3.0-or-later |
| Inter and Space Grotesk typefaces (downloaded to render the screens, not committed) | SIL Open Font License 1.1 |

MVT's licence allows use only with the explicit, informed consent of the person whose data is read. This App is built around that rule. See [docs/LEGAL.md](docs/LEGAL.md).

## Acknowledgments

the [MVT project](https://github.com/mvt-project/mvt) for the toolkit, [Amnesty International Security Lab](https://securitylab.amnesty.org) and the other researchers named in [docs/SOURCES.md](docs/SOURCES.md) for the public indicator lists (mentioned factually; no affiliation, see above), [AndroidQF](https://github.com/mvt-project/androidqf), [pymobiledevice3](https://github.com/doronz88/pymobiledevice3), [age](https://age-encryption.org) and [pyrage](https://github.com/woodruffw/pyrage), [Tor](https://www.torproject.org), [Citizen Lab](https://citizenlab.ca) and all the researchers whose published work the help texts rest on, and [Inter](https://github.com/rsms/inter) by Rasmus Andersson.

---

<p align="center">
  <i>SimpleGo is an independent open-source project by IT &amp; MORE Systems, Recklinghausen, Germany.</i><br>
  <i>It is not affiliated with or endorsed by any third party. See <a href="docs/DISCLAIMER.md">docs/DISCLAIMER.md</a> for full legal notices.</i>
</p>
