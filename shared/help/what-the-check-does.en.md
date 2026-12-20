---
id: what-the-check-does
title: What the check does, step by step
short: What the check does
summary: From consent to deletion: what is read, where it goes and what is compared.
updated: 2026-12-20
sources: S14, S15
---
SimpleGo Pegasus Check is a friendly front end for the **Mobile Verification Toolkit (MVT)**, a free forensic program (mvt.re) whose documentation points to Amnesty International's Security Lab for expert help. MVT stays a separate, unmodified program. This App starts it, reads the files it writes, and explains the result in plain language.

## The steps

1. **Consent.** The person who uses the phone (for a company phone the employee, not only the company) reads what will be read, what it means for privacy, where the results stay and how they are deleted, and agrees in person. Without this nothing starts.
2. **Indicator lists.** The App has public lists of known traces: web addresses, file names, app names, process names and more, as published by researchers (Amnesty International and others). They are fetched over Tor and stored with their date and source. You see both dates before and after a check.
3. **Getting the data.** On an **iPhone**, the App makes an encrypted backup over USB. On an **Android phone**, a collection tool called AndroidQF reads logs, settings, the list of apps, and, if you allow it, text messages. The Android data is encrypted on this laptop while it is written.
4. **Opening the data.** The data is opened on this laptop only. If the backup is encrypted, MVT decrypts it with the password you chose.
5. **Comparing.** MVT goes through messages, web history, app and process lists, files and settings and compares each item with the indicator lists. It also notes some unusual things that are not on any list, for example an app installed from outside a store.
6. **Result.** The App shows one of two headlines: "No known traces found" or "Suspicious trace found". It lists what was checked, the dates of the indicator lists, and any notes.
7. **Deleting.** The copied phone data is overwritten and removed right after the check. The result stays, encrypted, until you delete it.

## Nothing leaves the laptop

MVT is started with its network access switched off. Where the system allows it, it runs inside an empty network namespace, so it could not connect even if a setting were wrong. The only network use of this App is the Tor download of public indicator lists, and it sends nothing about you or your phone.
