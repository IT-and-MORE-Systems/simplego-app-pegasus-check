---
id: glossary
title: Glossary
short: Glossary
summary: The words you meet in this App, in plain language.
updated: 2026-12-20
sources: S01, S03, S09, S10, S13, S14, S15
---
## Advanced Protection
A setting in Android, and a separate program for Google accounts, that turns on stronger protections at the cost of some convenience.

## adb (Android Debug Bridge)
A developer tool that lets a computer talk to an Android phone over USB. It needs USB debugging to be switched on. It is powerful, so turn it off when you are done.

## age
A small, modern file-encryption tool. AndroidQF can use it to encrypt the collected data as it is written.

## AndroidQF
"Android Quick Forensics", the collection tool for Android that MVT now recommends. It copies logs, settings and app lists for MVT to check.

## Backup
A copy of the data on a phone. An iPhone backup made over USB can be encrypted with a password, and an encrypted backup holds more useful data.

## Configuration profile
A file that changes system settings on an iPhone. Spyware or a malicious actor can use one. Lockdown Mode prevents new profiles.

## Consensual forensics
Examining a device only with the informed consent of the person who uses it. MVT's licence requires it and calls this person the Data Owner: whoever made legitimate use of the device, who is not always its owner (a company phone: the employee).

## Exploit
A piece of code that uses a flaw in software to make it do something that its makers did not intend.

## Forensics
Careful examination of a device so that traces are not changed and can be understood later.

## GrapheneOS
A hardened version of Android for supported Google Pixel phones.

## Indicator, IOC (indicator of compromise)
A known trace of an attack, for example a web address, a file name or an app ID. An indicator list collects many of them.

## Intrusion Logging
An optional Android feature, part of Advanced Protection, that records security-relevant events in an encrypted form. It must be on before an attack to help afterwards.

## Lockdown Mode
An optional setting on iPhone, iPad and Mac that blocks many features which attackers use, in exchange for convenience.

## Mercenary spyware
Phone surveillance software that a company sells to governments, such as Pegasus or Predator.

## MVT (Mobile Verification Toolkit)
The free forensic program (mvt.re) that does the comparing for this App. It stays a separate program.

## Network namespace
A feature of Linux that gives a program its own, empty network. This App uses it so that MVT cannot connect to anything.

## One-click attack
An attack that needs one tap from you, usually on a link.

## Persistence
Whether spyware survives a restart of the phone. Some implants do not: Amnesty International (2021-07-18) found Pegasus on iOS no longer kept itself after a restart. Others do: Citizen Lab reported on 2026-12-10, on a Paragon spyware case in Thailand, that some functions were built to survive restarts and iOS updates.

## STIX2
A standard file format for sharing indicators. The lists this App uses are STIX2 files.

## Threat notification
A message from Apple that tells you that you may have been individually targeted by mercenary spyware.

## Tor
A network that hides who is fetching what. This App uses it to download the public indicator lists.

## USB debugging
The Android setting that allows adb and AndroidQF to read data over USB.

## Zero-click attack
An attack that needs no action from you at all.

## Zero-day
A security flaw that the maker does not know about yet, so no fix exists.
