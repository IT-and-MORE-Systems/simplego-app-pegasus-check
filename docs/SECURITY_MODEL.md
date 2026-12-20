# Security model

What is protected, how, and what is not.

## What the data is

| Data | Where | Protection |
|---|---|---|
| The phone's content (backup or collection) | the check's work folder, only while the check runs | the iPhone encrypts its backup with the owner's password; AndroidQF encrypts its archive to an age key made for this check; the work folder is mode 0700 and is overwritten and removed after the check, also after an error |
| The result (verdict, alerts, timeline, indicator dates) | `checks/<id>/result.sealed` | AES-256-GCM with the check's data key |
| Metadata and consent record | `checks/<id>/meta.sealed` | same key; the record holds no name and no device data |
| Optional kept MVT output (for an expert) | `checks/<id>/data.sealed` | same key, 1 MiB chunks, ordered and tamper-evident; only if the owner asks |
| The check's data key | `checks/<id>/key.wrap` | wrapped with the vault master key |
| The vault master key | memory only | derived from the passphrase with scrypt (n = 2^15, r = 8, p = 1, 16-byte salt); only a sealed canary is stored to check the passphrase |
| Indicator lists | `indicators/` | public data, kept in plain files with their SHA-256; changed files are refused |

## Primitives

No own cryptography. scrypt (RFC 7914, Python standard library), AES-256-GCM (OpenSSL through the `cryptography` package), age with X25519 (pyrage, which wraps the Rust `rage` library, as used by AndroidQF's own encryption), SHA-256.

Sealed blobs carry a four-byte magic, a random 96-bit nonce and the ciphertext. Associated data binds a blob to its role and its check id (`meta:<id>`, `result:<id>`, `data:<id>`, `key:<id>`), so a file moved into another check does not open. Sealed streams use a random 64-bit nonce prefix with a 32-bit chunk counter and add a final-chunk flag to the associated data, so reordering and truncation are detected.

## Deleting

`delete_check` does three things in this order: it overwrites and removes the wrapped key (the check can no longer be opened, by anyone), then every other file of the check, then any work folder. It returns a report with the number of files and whether the key is gone. A check that was half made, or a stray work folder, is removed by `delete_all`.

Honest limits: overwriting a file is best effort. On SSDs with wear levelling, on journalling or copy-on-write file systems, and with snapshots or backups of the laptop, old blocks can survive. That is why the design does not depend on overwriting. Everything of value is encrypted from the start, so a surviving old block is noise once the key is gone, and the wrapped key is the first thing destroyed. If an old block of the *key file* survives and the passphrase is known, that single key could still be recovered. Full-disk encryption on the laptop is recommended, and the App says so.

## Network

- MVT runs with `--disable-update-check`, `--disable-indicator-update-check` and `MVT_NETWORK_ACCESS_ALLOWED=false`. Where the kernel allows unprivileged user namespaces, it also runs under `unshare -rn`, an empty network namespace, so it could not connect even if one of those settings were ignored. The result records which of the two modes was used (`sandbox`: `netns` or `env`).
- The only network use of the App is `TorFetcher`: a small SOCKS5 client that sends the host name to Tor (remote resolution), speaks https only, and only to `raw.githubusercontent.com` and `check.torproject.org`. If Tor is not reachable it fails. There is no direct fallback. Before it downloads anything it asks Tor's check service that the connection really is Tor.
- Installing MVT, pymobiledevice3 and AndroidQF is a setup step with a normal download, verified by hash. It is not part of a check. A later version should offer to do it over Tor too.

## Threat model

| Threat | What happens |
|---|---|
| Someone steals the laptop (off) | sealed files need the passphrase (scrypt) |
| Someone gets the laptop while it is unlocked and the vault is open | the history and results are readable. The vault locks when the App closes. |
| Someone coerces the person who uses the phone into a check | not preventable by software. The consent screen says that nobody may be forced, and the licence of MVT forbids it. |
| A person with access to the phone checks it secretly | the engine has no silent mode and needs the phone's owner at the consent step and for the backup password and the trust prompt on the phone. It cannot stop someone who has the unlocked phone and the laptop from clicking through. |
| A planted or changed indicator file | refused: it must be a STIX2 bundle and match its stored hash; a changed file is detected at use |
| A hostile backup or archive | extraction checks paths; MVT parses it without network access |
| Malware on the laptop | out of scope: the data is in plain text in the work folder for the duration of the check |
| The check misses a spyware | possible and expected: public lists are incomplete. The result says so. |
| False alarm | possible: a match is a "suspicious trace", with a pointer to experts |

## Residual risks we know

- pymobiledevice3 takes the backup password on its command line, so other local users could see it in the process list while the command runs. Use the App on a single-user laptop; a later version should use a prompt or a file descriptor if the tool allows it.
- The passphrase can be given in an environment variable for scripts (`PEGASUS_CHECK_PASSPHRASE`). The screens will prompt instead.
- Work folders live under the App's home folder on disk. Putting `work/` on a RAM disk (tmpfs) would avoid writing phone data to a disk at all, but an iPhone backup can be tens of gigabytes. A configurable work folder is an open point.
