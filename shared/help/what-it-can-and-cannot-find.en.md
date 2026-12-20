---
id: what-it-can-and-cannot-find
title: What the check can and cannot find, and why "no known traces" is not proof
short: What it can and cannot find
summary: The limits of public indicator lists, iPhone backups and Android collections.
updated: 2026-12-20
sources: S14, S15, S05
---
## What it can find

- Traces that researchers have already found in real attacks and published as indicators: for example web addresses used by Pegasus or Predator, names of malicious files or processes, and the identifiers of known malicious apps.
- Signs of the same traces in the data it can read: messages, web history, app lists, system files and logs.
- Some unusual settings that are worth a look, such as a root tool on an Android phone or an app installed from outside a store. These are notes, not verdicts.

## What it cannot find

- **Anything new or private.** Public lists only hold what has been published. MVT's own documentation says that public indicators are insufficient to decide that a device is "clean", and that relying on them alone can give a false sense of security. Experts also use lists that are not public.
- **Traces that are no longer there.** Restarts, updates and cleanup routines in the spyware can remove traces (for example, Amnesty International reported on 2021-07-18 that Pegasus on iOS no longer kept itself after a restart). Android logs are limited and older entries are overwritten.
- **Things a backup does not hold.** An iPhone backup contains only part of what is on the phone. A full file-system dump is more complete, but it needs a jailbreak, and this App does not offer it. Android gives fewer useful data sources than iPhone, which is why the Android check is more limited.
- **Spyware that leaves no trace in the data we read.**

## Why the headline is worded the way it is

"No known traces found" says what happened: we compared, and found no match. It does not say that nothing is there. For this reason the App never says that a phone is "clean" or "safe", and a match is shown as a "suspicious trace", not as an infection. A match can come from a link that was reused or from a flawed list entry. Only an expert can decide.

## A note on the tool itself

MVT says it is a forensic tool for technologists and not meant for self-assessment by end users. This App adds consent, plain language and a clear route to experts, but it cannot remove that limit. If you are at real risk, use this check as a first step and ask Amnesty International's Security Lab or Access Now for a proper examination.
