# Legal overview

First look by the developers, **not legal advice**. The points marked "for the legal check" need a lawyer before the first public release.

## Documents

| Document | Content |
|---|---|
| [../LICENSE](../LICENSE) | GNU Affero General Public License 3.0, for our code |
| [DISCLAIMER.md](DISCLAIMER.md) | disclaimer, English and German |
| [TRADEMARK.md](TRADEMARK.md) | trademark notice and name check, English and German |
| [SOURCES.md](SOURCES.md) | sources of the knowledge and help texts |
| [../SECURITY.md](../SECURITY.md) | how to report vulnerabilities |

## Our code

`engine/pegasus_check/` (code, texts, i18n tables, knowledge texts), `tests/`, `tools/`, `screens/theme.css` and the rendered screens in `docs/screens/`: AGPL-3.0-only, Copyright IT and More Systems. The files `engine/pegasus_check/data/*-requirements.txt` are lists of names, versions and hashes of other people's packages. They contain none of their code.

## MVT and how we use it

MVT (Mobile Verification Toolkit) is published under **MVT License 1.1**, an adaptation of the Mozilla Public License 2.0 with an added section 3.0, the *Consensual Use Restriction*: use of the software, or of a "Larger Work" made with it, is permitted provided that the Data Owner explicitly consents to the procedure, free from any form of coercion, and is fully informed about its nature, its privacy implications and any data retention and disposal policy.

| Question | Our reading | Mark |
|---|---|---|
| Do we copy or modify MVT code? | No. MVT is installed by the user from PyPI into its own Python environment (hash-locked), and started as a child process with command-line arguments and a folder of files. We read the JSON files it writes. We do not import it. Its test artifacts are fetched into a cache outside the repository and never committed. | |
| Is calling it a separate program from an AGPL-3.0 App allowed? | MVT is "Incompatible With Secondary Licenses" (version 1.1 licence without a secondary-licence grant, definition 1.5(b)), so MVT's code cannot be relicensed under the AGPL and cannot be combined with ours into one work. Running it as a separate process, with only file paths and JSON files crossing the boundary, keeps the two as separate works. That is the usual reading for arm's-length process invocation (communication by command line and files). Our AGPL does not touch MVT, and MVT's licence does not touch our code. | for the legal check |
| What does section 3.0 ask from us? | The consent step. It is built to mirror the clause: what is read (procedure), what it means for privacy, where results are kept (retention), how everything is deleted (disposal), plus a free, personal decision of the person who uses the phone. **Who must agree:** the licence defines the "Data Owner" (1.17) as whoever made legitimate use of the device from which data is extracted, and says this person may differ from the "Device Owner" (1.16, the legal owner). So for a company phone the employee who uses it must consent personally, not only the company; for a family phone the person who uses it, not only whoever paid for it. The consent screens ask who is confirming and refuse a confirmation from someone who only owns or manages the phone (test `test_a_company_phone_cannot_be_checked_on_the_companys_word`); records made before this rule (consent version 1) are not valid. The engine refuses to touch phone data without a valid consent record for that check, and has no mode that hides or skips it. If a court saw our App and MVT as one "Larger Work", 3.3 lets us choose our own terms for our part as long as we comply with MVT's licence for MVT's part, and 3.0 applies to the use. | for the legal check |
| Does the AGPL's "no further restrictions" rule collide with 3.0? | The restriction is on MVT, not on our code. Our code can be used, changed and shared under the AGPL without any field-of-use limit. The App's own consent step is a feature of the software, not a licence term. If SimpleGo ever shipped MVT inside the same image, that would be an aggregate on one medium (AGPL section 5), still two separate works. | for the legal check |
| What if we distribute MVT (for example inside a SimpleGo OS image)? | Then 3.1 and 3.2 apply to that distribution: the licence text and notices stay, the source must be offered, and recipients' rights under MVT License 1.1 must not be restricted. So far we do not distribute it. | |
| Names | Section 2.3: no rights in a Contributor's trademarks. We name MVT and Amnesty International only factually, to say what we use, whose lists we compare with and where to get help; we use no logos; and every place that advertises or describes the App says: **SimpleGo Pegasus Check is independent and not affiliated with or endorsed by Amnesty International.** See [TRADEMARK.md](TRADEMARK.md). | |
| Free software? | The MVT project itself says its licence infringes freedom 0 of the FSF definition and may not meet the OSI Open Source Definition. Our App is AGPL, but it needs a program that is not free software in that sense. A distribution that only ships free software would have to treat MVT as an optional download, which is what the App does. | for the legal check |

## MVT is never part of our package

**Rule: we never ship MVT.** Not in this repository, not in a release, not in a SimpleGo OS image built from it unless the licence terms for distribution (MVT License 1.1, sections 3.1, 3.2 and 3.4) are met in that image. What the App does instead:

- At setup it installs MVT **from PyPI** into its own Python environment, with `pip install --require-hashes` from a lock file (`engine/pegasus_check/data/mvt-requirements.txt`) that names version 2026.12.17 and the SHA-256 of every package. The pinned wheel and source archive hashes are in `engine/pegasus_check/data/pins.json`; `MvtRuntime.verify()` refuses to run MVT when the lock or the installed set differs.
- **Licence:** MVT License 1.1 (an adaptation of the Mozilla Public License 2.0 with a Consensual Use Restriction). Text: https://github.com/mvt-project/mvt/blob/main/LICENSE (and in every MVT package as `LICENSE`).
- **Where MVT's source is:** https://github.com/mvt-project/mvt (the pinned release is the tag `v2026.12.17`, commit `420534b5211484a226fa109bfc49c7a0aecc2f84`); the source archive is also on PyPI (`mvt-2026.12.17.tar.gz`, SHA-256 in `pins.json`).
- AndroidQF (the Android collector) is likewise a separate download: the release asset from https://github.com/mvt-project/androidqf (licence: MVT License 1.1), checked against its pinned SHA-256 before use. pymobiledevice3 (GPL-3.0-or-later) is installed from PyPI into its own environment.
- A test (`test_mvt_is_never_part_of_the_package`) fails if MVT code, its licence header or an import of it turns up in this repository, or if MVT is a dependency of the engine's own environment. MVT's public test artifacts are fetched into a cache outside the repository.

## Third-party components

| Component | Version | Licence | How it is used | Source |
|---|---|---|---|---|
| MVT | 2026.12.17 | MVT License 1.1 | separate program, checks the data (installed by the user, not in this repository) | https://github.com/mvt-project/mvt |
| MVT's Python dependencies | as in `mvt-requirements.txt` | MIT, BSD, Apache-2.0, PSF, MPL-2.0 (certifi), MPL-1.1/GPL-2.0/LGPL-2.1 (tld, choose one), LGPL-3 (NSKeyedUnArchiver); one of them, `iphone_backup_decrypt`, ships its licence inside the package | installed with MVT in MVT's own environment; no code of ours links them | PyPI |
| AndroidQF | 1.8.3 | MVT License 1.1 | separate binary; downloaded by the user, checked against the pinned SHA-256 | https://github.com/mvt-project/androidqf |
| pymobiledevice3 | 11.78.1 | GPL-3.0-or-later | separate program for the iPhone backup; installed in its own environment | https://github.com/doronz88/pymobiledevice3 |
| Tor (expert bundle or system package) | 16.0.4 tested | BSD-3-Clause | separate program on the laptop; the App speaks SOCKS5 to it | https://www.torproject.org |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause | AES-256-GCM for sealing | https://github.com/pyca/cryptography |
| PyYAML | 6.0.5 | MIT | reads MVT's public indicator index | https://github.com/yaml/pyyaml |
| pyrage | 1.4.0 | MIT | age keys and decryption for the Android archive | https://github.com/woodruffw/pyrage |
| pytest | 9.2.0 | MIT | tests only | https://pytest.org |
| Inter | 4.1 | SIL Open Font License 1.1 | typeface for the screens, downloaded by a tool, not committed | https://github.com/rsms/inter |
| Space Grotesk | variable font from the Google Fonts repository | SIL Open Font License 1.1 | typeface of the mobile screens (title and GO), downloaded by a tool, not committed | https://github.com/google/fonts/tree/main/ofl/spacegrotesk |
| Kotlin and its standard library | 2.2.10 | Apache-2.0 | the Android quick check engine | https://kotlinlang.org |
| Gradle (wrapper, distribution hash pinned) | 9.9.1 | Apache-2.0 | builds and tests the Android module on the PC | https://gradle.org |
| JUnit 5 (through kotlin-test) | as resolved by Gradle | EPL-2.0 | tests only | https://junit.org |
| android-json (Apache-2.0 copy of Android's org.json API) | 0.0.20131108.vaadin1 | Apache-2.0 | stands in for the platform's own org.json in the PC tests; on Android the platform's org.json is used. The JSON-licensed `org.json:json` is deliberately not used. | https://github.com/vaadin/external-android-json |
| Android SDK stubs (android.jar) | API 35 | Android SDK License | the collector module is compiled against them only; not distributed | https://developer.android.com |
| Orbot | – | BSD-3-Clause | Tor on Android; the quick check talks to its SOCKS port, nothing is bundled | https://guardianproject.info/apps/org.torproject.android/ |
| Pillow | any recent | HPND | only to make the design GIF | https://python-pillow.org |
| Chrome or Chromium | any recent | its own licences | only to render the screens | |

All dependency versions are those hash-locked in `engine/requirements.lock` and in `engine/pegasus_check/data/`. The licences of the engine's own dependencies (Apache-2.0, BSD, MIT) are compatible with AGPL-3.0. pymobiledevice3 (GPL-3.0-or-later) is compatible with AGPL-3.0 as well, and we only call it as a separate process.

## Indicator lists

The App downloads public lists at run time over Tor. They are not stored in this repository. The index and some collections are published by the mvt-indicators project (MIT); others come from the repositories of the researchers who published them (for example Amnesty International's `investigations` repository). Their licences and terms are recorded, with links, in [SOURCES.md](SOURCES.md) (section "Indicator lists: licence and terms of every source"); where a source states no licence, that is said there. **For the legal check:** before SimpleGo OS ships a copy of any list inside an image, check the licence of each source. Downloading at run time, as MVT's own `download-iocs` does, is how the App avoids this today. **Lists that name Zimperium as a publisher** (today: BTMOB) are left out of the default set, because Zimperium's repository explicitly states no licence; see SOURCES.md, section 5.

## Knowledge texts

The help texts are written by us, in our own words, from the sources in [SOURCES.md](SOURCES.md). No text is copied. Two or three short phrases are paraphrased, never quoted at length. Third-party names (Pegasus, Predator, Graphite, NSO Group, Paragon, Intellexa, Apple, Google and others) appear only to say what the text is about.

## Open points for the legal check

1. The reading of MVT License 1.1 (separate program, section 3.0, "Larger Work", "Incompatible With Secondary Licenses") against our AGPL-3.0 App, above all if a future SimpleGo OS image bundles MVT.
2. The licence of each indicator source, before any list is bundled.
3. The product name, which is decided; the register search and a lawyer's view of the confusion risk with NSO Group's product are still recommended (see [TRADEMARK.md](TRADEMARK.md)).
4. Whether the consent step is enough as a "Data Owner" consent in the sense of section 3.0 for the situations where a person hands their phone to a helper, and how to word that for lawyers and NGOs.
5. Data-protection law (GDPR) for the case where a helper organisation uses the App on other people's phones: the App keeps everything local, but the organisation is the controller.
