# Contributing to SimpleGo Pegasus Check

Thank you for your interest. Please read the [Code of Conduct](CODE_OF_CONDUCT.md) first.

## Before you start

- Open an issue to discuss larger changes before you write code.
- Security problems go through [SECURITY.md](SECURITY.md), never through a public issue.
- Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/RESULT_MODEL.md](docs/RESULT_MODEL.md).
- Never commit or attach real phone data, backups, results, keys or passphrases. Tests use synthetic data and MVT's public test artifacts only.

## Types of contributions

Bug reports, corrections to the knowledge texts (with a source), translations, tests, and focused code changes are welcome.

## Development setup

| Tool | Version |
|---|---|
| Python | 3.11 or newer (3.12 tested) |
| Linux or WSL | needed for MVT; the unit tests also run elsewhere |
| MVT | 2026.12.17, pinned and hash-locked in `engine/pegasus_check/data/mvt-requirements.txt` |
| Chrome or Chromium | only to render the screens |
| Pillow | only for `tools/make_design_gif.py` and `tools/make_mobile_overview.py` |
| JDK 17 | for the Android quick check (`android/`, Gradle wrapper, Kotlin 2.2) |

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

## Coding rules

- **MVT stays a separate, unmodified program and is never shipped in our package** (the App installs it from PyPI, hash-checked). Never import MVT, never copy its code or its test artifacts into this repository. Call its commands as a child process and read its JSON.
- **Consent first, by the right person.** Nothing that touches phone data may run before `CheckStore._require_consent`. The person who uses the phone (the licence's Data Owner) must agree, not only its owner or employer: never weaken the `data_owner` item, the `confirmed_by` check or the consent version. There is no flag, option or environment variable that skips or pre-answers it, and none may be added. A hidden or remote mode will not be accepted.
- **Honest wording.** Result texts never say "clean", "safe" or "infected" (`wording.FORBIDDEN`). A change to result wording needs a test in both languages.
- **Offline and private.** MVT runs with network access off. The only network use is the Tor download of public indicator lists. No fallback to a direct connection, ever.
- No secrets, device identifiers or personal data in code, logs, tests or commits. Test values are synthetic and marked (`example.org`, `MARKER-...`).
- Knowledge texts: our own words, a source in `docs/SOURCES.md` for every claim, `updated:` date in the header. A page we could not open is marked "excerpt only" and not relied on.
- The help texts and the mobile UI texts exist once, in `shared/`. Never copy them into a platform; run `python tools/build_help_index.py` after a change. Android code must keep the rule "the collector is called only after consent" and a test for it.
- New source files carry an `SPDX-License-Identifier: AGPL-3.0-only` line.
- Third-party code must have a licence compatible with AGPL-3.0 and be listed in [docs/LEGAL.md](docs/LEGAL.md).

## Commit style

[Conventional Commits](https://www.conventionalcommits.org): `feat:`, `fix:`, `docs:`, `chore:`, `test:`, `refactor:`, with a scope per module (`feat(vault):`, `feat(indicators):`, `docs(help):`).

## Pull requests

1. Fork and branch from `main`.
2. Describe what changed and how you checked it (`pytest` output; for screen changes the new images).
3. Link the issue, if any.
4. Keep the pull request to one topic.

By contributing you agree that your contribution is licensed under AGPL-3.0.
