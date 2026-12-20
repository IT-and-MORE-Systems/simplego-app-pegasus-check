# Security Policy

## Supported versions

SimpleGo Pegasus Check is pre-release software (0.1.0-alpha). Only the latest commit on `main` is supported.

## Reporting a vulnerability

Please report vulnerabilities **privately** through GitHub Private Vulnerability Reporting: https://github.com/IT-and-MORE-Systems/simplego-app-pegasus-check/security/advisories/new

Never open a public issue for a security problem. Never put real phone data, backups or results into a report.

- We acknowledge a report within 72 hours.
- You get a status update within 7 days.
- We follow coordinated disclosure: please give us time to fix before you publish.

## What to include

- The affected file, function or screen
- Steps to reproduce, or a proof of concept (with synthetic data)
- The impact you expect
- Your name or handle if you want to be credited

## Scope

In scope: the engine (`engine/pegasus_check/`), the tests and tools in this repository, and the knowledge texts when they are wrong in a way that could hurt someone. Of special interest:

- any path where phone data is read, written or kept without a valid consent record for that check;
- any path where phone data, a key or a result stays on disk after a delete, or is written to disk unencrypted (outside the work folder that is wiped after every check);
- any path where MVT or another tool gets network access, or where data leaves the laptop;
- result wording that tells a user that a phone is "clean" or "safe", or that they are "infected";
- unsafe handling of MVT output, archives or indicator files (path traversal, oversized input, a list that was changed on disk).

Out of scope: vulnerabilities in MVT, AndroidQF, pymobiledevice3, Tor, age or other third-party components (report those upstream), and the SimpleGo OS host (report it in its own repository).

This App does not prove that a phone is free of spyware and makes no promise that it finds an attack. It is not forensic advice. See [docs/DISCLAIMER.md](docs/DISCLAIMER.md).
