# Mobile version

Decision of the project owner, 2026-12-20: SimpleGo Pegasus Check also comes out as a mobile version, even if it holds only the help texts. **The thorough check stays on the laptop.** This page says what each mobile device gets, what is built in this repository, and what is only planned.

## Scope, stated in the App

| Device | What it gets | State |
|---|---|---|
| every SimpleGo device (laptop, Android, iPhone, SimpleGo Phone) | the whole knowledge and help section, English and German, offline, with the date of every text | one shared data source (`shared/help/`); laptop and Android read it; iPhone and Phone are plans |
| Android (SimpleGo Android App family) | the help section and a **quick check** of the phone itself | engine in Kotlin with tests on the PC; screens as images; no app was installed on any phone |
| iPhone | a companion, for now **part of the plan only** (there is no SimpleGo iPhone App yet) | planned, section "iPhone companion" |
| SimpleGo Phone (ESP32-P4) | help texts only, as an App for the App host | data format written down, nothing built on the Phone |

Every screen of the quick check and the help home says the same sentence about the limit: **"Only the laptop check is thorough. Spyware on this phone could hide from an app on this phone."**

## Shared data: one source, no copies

```
shared/
  help/   the ten help texts in English and German, index.json (generated, hash-checked), FORMAT.md
  ui/     mobile.<lang>.json (texts of the mobile screens and of the quick check's result wording)
          common.<lang>.json (strings used by laptop and Android: the expert help lines)
          wording-rules.json (the words no result text may contain)
```

- The laptop engine reads `shared/help` (`engine/pegasus_check/knowledge.py`) and merges `shared/ui/common.<lang>.json` into its own texts.
- The Android module packages the same folder as assets (`assets.srcDir("../../shared")`) and its Kotlin code reads `index.json` and verifies every text against the SHA-256 in it (`Help.kt`).
- `index.json` is generated (`python tools/build_help_index.py`). Tests on both sides fail when it is out of date, when a text does not match its hash, when a second copy of a help text exists anywhere else, when English and German keys differ, and when a result text uses a forbidden word.
- The format is in [`shared/help/FORMAT.md`](../shared/help/FORMAT.md).

## Android quick check

`android/quickcheck` (Kotlin, pure JVM, no Android classes) is the engine. `android/collector` is the thin Android part that reads the phone; it is compiled here against the SDK stubs only.

### What it compares

| Reads from the phone | How (Android API) | Compared with |
|---|---|---|
| installed apps: package names | `PackageManager.getInstalledPackages` | `app:id` indicators |
| signing certificate hashes of each app (SHA-256, SHA-1, MD5 of the DER certificate) | `PackageInfo.signingInfo` | `app:cert.*` indicators |
| device admin apps | `DevicePolicyManager.getActiveAdmins` | `app:id` |
| enabled accessibility services | `AccessibilityManager.getEnabledAccessibilityServiceList` | `app:id` |
| VPN apps | `PackageManager.queryIntentServices(android.net.VpnService)` | `app:id` |
| user-installed CA certificates | `KeyStore "AndroidCAStore"`, aliases starting with `user:` | `app:cert.*` |
| APK files (the base file and the split files) of apps that are not part of the system image | SHA-256, SHA-1 or MD5 of each file, read on the phone in 64 KiB pieces, never copied or sent | `file:hashes.sha256/sha1/md5` |

**APK hashes only where the lists provide them.** Before the collector runs, the check looks at the stored lists and tells the collector (a `CollectPlan`) which algorithms some list holds; an APK is hashed only with those, and with no file-hash list nothing is hashed. On 2026-12-20, 11 of the 20 public lists hold file hashes (3,462 SHA-256 values, no SHA-1 or MD5), so the plan today asks for SHA-256 only. Both spellings of the STIX key (`file:hashes.'SHA-256'` and `file:hashes.sha256`) are read, as MVT does. System apps are skipped unless they were updated (they live on the read-only system image).

The lists are MVT's public STIX2 lists (the same ones as on the laptop), fetched through Tor (Orbot, SOCKS5 on 127.0.0.1:9050) with their source and date and stored under their SHA-256. The result shows the date of the lists.

### Honest limits (also shown in the App)

- It runs on the phone it checks. Spyware on that phone could hide from it. Only the laptop check is thorough.
- It sees only what the public lists name: app ids and certificate hashes. It does not read messages, files or network traffic, and it does not use MVT.
- Android does not tell an app which VPN profiles other apps hold, so it lists VPN-capable apps instead, and it cannot tell which VPN is active.
- Seeing all installed apps needs the permission `QUERY_ALL_PACKAGES` (Android 11 and later). Stores that restrict that permission would not accept the App; SimpleGo distributes it itself.
- Few public indicators are app ids or certificate hashes (4 of the 20 lists hold certificate hashes on 2026-12-20, the RCS Lab list holds 5 app ids). File hashes cover more (11 of 20 lists). A clear result still says little, and hashing all apps reads a lot of data on a phone (time and battery; the result screen says how many files were compared).

### Consent, privacy, delete

- Consent first, as on the laptop: seven items (who agrees: the person who uses the phone, not only its owner; what is read; privacy; where the result stays; how it is deleted; the limits; the user's free decision), a question who is confirming (a confirmation by someone who only owns or manages the phone is refused), plus "the person who uses the phone is here". `QuickCheck.run` does not call the collector, and so reads nothing, unless a valid consent for that check is given.
- The result holds only counts, matches and the lists used. The list of apps is not kept (a test checks that an app name that did not match does not appear in the result).
- Results are encrypted with AES-256-GCM, a key per check (Android Keystore on the device; an in-memory key store in the tests), bound to the check id. Delete destroys the key first, then overwrites and removes the file.
- Nothing is sent anywhere. The only network use is the Tor download of the public lists.

### Wording

Two headlines, both always with the note above:

| Verdict | English | Deutsch |
|---|---|---|
| nothing matched | Quick check: nothing suspicious found | Schnellprüfung: nichts Verdächtiges gefunden |
| a match | Quick check: suspicious entry found | Schnellprüfung: verdächtiger Eintrag gefunden |

A match shows what was found, says it can be a false alarm, names Amnesty International Security Lab, the Access Now Digital Security Helpline and the RSF Digital Security Lab, and advises: keep the phone as it is, do the full laptop check with SimpleGo Pegasus Check on a laptop you trust (not on this phone), use another device for sensitive messages, contact an expert from another device.

### What the project owner decided about it (2026-12-20)

The quick check stays, with its honest wording. `QUERY_ALL_PACKAGES` is accepted: the App is distributed by SimpleGo itself. APK file hashes are added where the lists provide them (done in the engine, section above). The two readings of the Dock reference are confirmed: the icon's centre sits 25 u from the box's inner edge, and a mock draws no hold ring.

### Not done

The Android app itself (activities, the Orbot hand-over, the Android Keystore key store, assets packaging, the Dock inside the SimpleGo Android App) is not built. `android/collector` compiles against the SDK stubs and has never been run on a phone.

## iPhone companion (plan)

There is no SimpleGo iPhone App yet, and an iPhone app cannot look at other apps or system files, so there is **no quick check on iPhone**. The companion would hold:

1. **The help texts**, from the same shared data (`shared/help`, reader rules in `FORMAT.md`, a Swift reader of about the size of `Help.kt`). English and German, offline, dated.
2. **A step-by-step guide to the encrypted backup for the laptop check**, on the phone's side: unlock the iPhone and connect it by cable, tap "Trust" and enter the passcode, choose a backup password and write it down, keep the iPhone unlocked and connected until the laptop says it is done, and what the password is for. The laptop makes the backup itself (pymobiledevice3); the companion only explains the phone's side and why an encrypted backup holds more.
3. **How to switch on Lockdown Mode**, with Apple's own explanation and the honest limits (it narrows what an attacker can use, it is not a guarantee, it does not remove spyware that is already there). The exact menu path and the minimum iOS version are to be taken from Apple's current page (source S10 in `docs/SOURCES.md`) when the screen is written.
4. A link to what to do after an Apple threat notification (source S09) and the expert contacts.

What it would not do: read the phone, send anything, or say anything about whether the phone is affected. Its screens follow the same template and the same wording rules.

## SimpleGo Phone (ESP32-P4): help texts only

Nothing is built on the Phone in this run. What the Phone would read, and what the App host would need:

| Item | Plan |
|---|---|
| App descriptor | `simplego.pegasus-check.help` (an `sg_app_desc_t` with no services, no hooks, no quick function, no conflicts, no broker grants: no network, no radio, no storage write); `deactivate_policy` irrelevant; `remove_warning_key` says that Remove deletes nothing of the user's data |
| Data format | exactly the shared data of this repository: `index.json` and the ten `.md` texts per language, format 1, rules in `shared/help/FORMAT.md` |
| Size | about 58 KB of text in both languages (one language about 29 KB), 24 KB index: fits comfortably in flash; one text at a time (at most about 4 KB) is read into RAM |
| Integrity | the SHA-256 of each text is checked against the index (mbedTLS is on the Phone already) before it is shown; a mismatch shows an error and not the text |
| Rendering | LVGL labels for headings, paragraphs and bullets; tables shown as bullets; bold as the accent colour or the bold face; no images or links. German umlauts and the characters used in the texts need to be in the Phone's font set (they are Latin) |
| Language | the Phone's language setting picks `en` or `de` |
| Updates | the data changes with a firmware or Store update of the App; the index date is shown on the help home, so a user can see how old the texts are |
| Not on the Phone | no check of any kind; no Tor; no result wording |
| Build steps (each its own briefing, after approval) | 1. pack `shared/help` into the build (a generated C array or a file system image, never a hand-made copy); 2. reader and screens in the SimpleGo template; 3. descriptor and App host entry |

## Screens

`docs/screens/mobile/en/` (English, the presentation set) and `docs/screens/mobile/de/` (the translation set): start, consent, quick check running, both results, help home, one help article, and the indicator-lists page (publishers with their licence, hosting licence, dates, and the lists that are not included by default). Style: SimpleGo template release 1 for Android (480 u wide, header bar 72 u, black and gold). The Dock is built exactly from the Dock reference (starry sky, GO 66 u, chevrons, side handles with bell and moon, one centre line at 46 u). The result screens show sample data and say so; the amber of a suspicious entry is `#F2A23A` (text `#F2C88A`); red is only for deleting.
