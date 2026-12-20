# Development

Everything that runs MVT runs in Linux or WSL (Ubuntu 24.04 tested). No phone is needed: the tests use MVT's public test artifacts and synthetic data.

## Environments

Three separate Python environments, each hash-locked, so nothing is mixed:

| Environment | Holds | Lock file |
|---|---|---|
| engine (`.venv`) | cryptography, PyYAML, pyrage, pytest | `engine/requirements.lock`, `engine/requirements-dev.lock` |
| MVT (`mvt-venv`) | MVT 2026.12.17 and its dependencies | `engine/pegasus_check/data/mvt-requirements.txt` |
| iPhone backup (`ios-venv`) | pymobiledevice3 11.78.1 | `engine/pegasus_check/data/pymobiledevice3-requirements.txt` |

```sh
python3 -m venv .venv && .venv/bin/pip install --require-hashes -r engine/requirements-dev.lock -r engine/requirements.lock
python3 -m venv mvt-venv && mvt-venv/bin/pip install --require-hashes --no-deps -r engine/pegasus_check/data/mvt-requirements.txt
python3 -m venv ios-venv && ios-venv/bin/pip install --require-hashes --no-deps -r engine/pegasus_check/data/pymobiledevice3-requirements.txt
```

If `python3 -m venv` is missing (Ubuntu without `python3-venv` and without sudo), `pip install --user virtualenv` and `virtualenv DIR` do the same.

The lock files were made with `pip-compile --generate-hashes`. To change a pin: edit `engine/pegasus_check/data/pins.json`, regenerate the lock, update `lock_sha256` in the pins, run all tests, and review the diff by hand.

## Tests

```sh
.venv/bin/python -m pytest -q                       # unit tests, no MVT, no network

tools/fetch_mvt_test_artifacts.sh                   # public MVT test artifacts into a cache outside the repository
PEGASUS_CHECK_MVT_VENV=$PWD/mvt-venv \
PEGASUS_CHECK_MVT_ARTIFACTS=$HOME/.cache/simplego-pegasus-check/mvt-src/tests/artifacts \
  .venv/bin/python -m pytest -q                     # also the real-MVT tests
```

Without the two variables the real-MVT tests are skipped, not failed.

| File | What it proves |
|---|---|
| `test_vault.py` | sealing, wrong key, tampering, truncation, reordering, unsafe archive paths, shredding |
| `test_consent.py` | consent cannot be skipped, partial, forged or reused; no flag around it |
| `test_indicators.py`, `test_torfetch.py` | the date and source of every list, Tor is required, no fallback, a changed file is refused |
| `test_results.py` | parsing, the verdict rule, no device identifiers in the result |
| `test_wording.py` | honest wording in both languages, the indicator date is shown |
| `test_checks.py` | the whole lifecycle with a fake MVT, delete removes everything, no plain text of the phone on disk |
| `test_acquire.py` | the command lines, pins, age key |
| `test_knowledge.py` | all help texts exist in both languages, dated, sourced, no "clean" or "safe" claims |
| `test_mvt_integration.py` | the pinned MVT as a separate process on public iOS and Android test data, a planted match, no match, no network, age-encrypted Android input, delete after a real check |

## Command line

```sh
export PEGASUS_CHECK_HOME=$HOME/.local/share/simplego-pegasus-check-dev PEGASUS_CHECK_MVT_VENV=$PWD/mvt-venv
cd engine
python -m pegasus_check status
python -m pegasus_check indicators update --socks 127.0.0.1:9050      # needs Tor
python -m pegasus_check knowledge list --lang de
python -m pegasus_check check new --platform ios                       # prints an id
python -m pegasus_check check consent ID --accept data_owner,what_is_read,privacy,where_kept,how_deleted,limits,own_free_choice --confirmed-by user --present
python -m pegasus_check check analyze ID --input /path/to/decrypted-or-plain/backup
python -m pegasus_check check show ID --lang en
python -m pegasus_check history
python -m pegasus_check delete ID
```

The vault passphrase is asked for, or taken from `PEGASUS_CHECK_PASSPHRASE` for scripts. An encrypted iPhone backup's password goes in `PEGASUS_CHECK_BACKUP_PASSWORD`. The consent command has no option to skip anything.

## Screens

```sh
python tools/fetch_fonts.py           # Inter, SIL OFL, into screens/fonts (not committed)
python tools/render_screens.py        # docs/screens/*.png, English and German, from the engine's own texts
python tools/make_design_gif.py       # docs/screens/pegasus-check-design.{en,de}.{gif,png}
python tools/make_banner.py           # .github/assets/simplego_pegasus-check_banner.png
```

The screens are laptop screens and show no SimpleGo Dock (the Dock is the phone host's element). The bar on top and the sidebar are a mock of the laptop host. If a screen ever shows the Dock, it has to be built exactly from the Dock reference of the SimpleGo project (starry sky, GO, chevrons, side handles).

Needs Google Chrome or Chromium (`--chrome PATH` or the `CHROME` variable). The result screens show sample data and say so in the corner.

## Android quick check and shared data

```sh
cd android
./gradlew :quickcheck:test                       # 43 tests (JDK 17; the wrapper's Gradle 9.9.1 is hash-pinned); the live test is reported as skipped without Tor
PEGASUS_CHECK_TOR_SOCKS=127.0.0.1:9050 ./gradlew :quickcheck:test --tests '*LiveTorTest*' -i   # optional: the real lists over a real Tor
ANDROID_HOME=/path/to/sdk ./gradlew :collector:compileKotlin    # the Android part, against the SDK stubs only
```

The shared help data is in `shared/`. After a change to a help text or to `docs/SOURCES.md`:

```sh
python tools/build_help_index.py                 # regenerates shared/help/index.json (a test fails if you forget)
python tools/render_mobile.py                    # docs/screens/mobile/en and /de, 960 x 2080 PNG (use --check for overflow and font sizes)
python tools/make_mobile_overview.py             # docs/screens/mobile/overview.{en,de}.png
python tools/render_screens.py --check           # the laptop screens: overflow and font sizes (14 px body, 12 px small print)
```

## Not done yet

- The real acquisition steps are not run against a phone (the commands and checks are built and tested, not executed on a device).
- The screens are images. The UI in SimpleGo OS and the host side do not exist yet. The Android app itself (activities, Orbot hand-over, Keystore key store) is not built; see [MOBILE.md](MOBILE.md).
- Installing the pinned tools is a documented step, not yet a button.
