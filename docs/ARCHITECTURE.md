# Architecture

SimpleGo Pegasus Check checks a phone for known traces of mercenary spyware. It is a front end: the checking is done by MVT, a separate, unmodified program. This repository holds the engine (Python) and the design of the screens. The screens are images for now, and the engine is tested on a PC. Neither runs inside SimpleGo OS yet.

## Why Python for the engine

| Reason | Detail |
|---|---|
| MVT is Python | The engine and MVT can use the same interpreter on the target system, and the engine can read MVT's output without a bridge. |
| Small job | The engine starts programs, reads JSON, seals files and deletes them. It does no heavy work and has no real-time needs. |
| Reviewable | One standard-library-heavy package with three small dependencies (cryptography, PyYAML, pyrage), all hash-locked. |
| Replaceable | The interface to the screens is a command line that prints JSON (`python -m pegasus_check`). SimpleGo OS's shell is written in Rust. When the App moves into the OS, the Rust side can call that interface, or the engine can be ported. The result model, the wording and the texts are plain data and do not change. |

The engine itself is not MVT code and does not import it: MVT runs in its own environment.

## Parts

| Part | File | What it does |
|---|---|---|
| Consent | `consent.py` | the six items that mirror MVT License 1.1, section 3.0; a record bound to one check and one platform |
| Vault | `vault.py` | scrypt master key, one random data key per check, AES-256-GCM for blobs and for sealed streams, shredding |
| Checks | `checks.py` | new, consent, work folder, analyze, history, delete; every route to phone data goes through the consent check |
| Indicators | `indicators.py`, `torfetch.py` | the public lists over Tor (own SOCKS5 client, no fallback), stored with source, date and SHA-256 |
| MVT runner | `mvtrun.py` | install and verify the pinned MVT from a hash-locked file; run it as a child process, no network |
| Acquisition | `acquire.py`, `agekeys.py` | the command lines for pymobiledevice3 (iPhone) and AndroidQF (Android), the pinned hashes, the age key for the Android archive |
| Result model | `results.py` | MVT's JSON becomes one `Result`; the verdict rule |
| Wording | `wording.py`, `i18n.py`, `data/i18n/` | the two headlines, the forbidden words, English and German texts |
| Knowledge | `knowledge.py`, `shared/help/` | the offline help section, dated, sourced; one data source for the laptop, Android and the Phone (see [MOBILE.md](MOBILE.md)) |
| Command line | `cli.py` | one JSON document per command; no flag skips consent |
| Screens | `tools/render_screens.py`, `screens/` | the design proposal rendered to PNG from the same texts |

## Mobile and the shared data

`shared/` holds what every device uses: the help texts with a generated, hash-checked index, the UI texts of the mobile screens and the wording rules. `android/quickcheck` is the Kotlin engine of the Android quick check, `android/collector` the thin Android reader. See [MOBILE.md](MOBILE.md).

## Data flow

```
              consent (owner, in person)
                        |
 phone --USB--> pymobiledevice3 / AndroidQF --> work folder (mode 0700, wiped after the check)
                                                    |
 public lists --Tor--> indicators/ (SHA-256, date)  |
                              |                     v
                              +--------------> mvt-ios / mvt-android   (child process, no network)
                                                    |  JSON
                                                    v
                                      results.parse_output --> Result --> sealed with the check's key
                                                    |
                                  screens <-- wording (EN / DE) <-- Result
```

Everything below `work/` is deleted after the check, also when it fails. What stays is `checks/<id>/`: the wrapped key, the sealed metadata, the sealed result and, only if the owner asked for it, a sealed archive of MVT's output.

## Trust boundaries

| Boundary | What crosses it | Rule |
|---|---|---|
| Owner to App | consent | explicit, personal, per check; no remote or hidden mode |
| Phone to laptop | the copied data | only after consent; encrypted by the iPhone (backup password) or by age while AndroidQF writes it |
| Laptop to MVT | a folder and the indicator files | MVT is a separate process with a clean environment, no network (empty network namespace where the kernel allows it), its own HOME inside the work folder |
| Laptop to Tor | only requests for the public lists | host allow-list, https only, no data about the phone or the user |
| MVT to engine | JSON files | parsed strictly; unknown levels are errors; device identifiers are never copied |
| Engine to disk | sealed files | AES-256-GCM, key per check, bound to the check id |

The engine trusts: the Linux kernel and user separation, OpenSSL (through `cryptography`), the pinned MVT and its dependencies (as installed from the hash-locked file), and Tor for hiding the download. It does not trust the content of MVT's output (it parses it defensively), the indicator files (they must be STIX2 bundles and match their stored SHA-256) or archives from AndroidQF (extracted with a path check).

See [SECURITY_MODEL.md](SECURITY_MODEL.md) for keys and threats.

## The pins

`engine/pegasus_check/data/pins.json` names the versions the App uses, with their hashes: MVT 2026.12.17, pymobiledevice3 11.78.1 and AndroidQF 1.8.3 (SHA-256 of every release asset). `verify()` refuses to run MVT when the lock file or the installed packages differ from the pins. Updating a pin is a reviewed change, never an automatic one.
