---
id: zero-click
title: How zero-click attacks work
short: Zero-click attacks
summary: Attacks that need no tap from you, how they arrive, and what is known about recent cases.
updated: 2026-12-19
sources: S03, S04, S05, S07, S09, S10, S22, S26
---
Most attacks you hear about need a mistake from you: opening a file, tapping a link, installing an app. A **zero-click** attack needs nothing from you. The attacker sends something to your phone, for example a message with a prepared file, and a flaw in the way the phone processes that file lets the attacker run code. This can happen before you see the message at all.

## Cases researchers have documented

- **FORCEDENTRY (2021).** Citizen Lab captured an exploit that used iMessage to infect an iPhone with Pegasus without any tap. Apple fixed the flaw in September 2021.
- **BLASTPASS (2023).** Another iMessage-based chain, found by Citizen Lab, using attachments handled by PassKit, a part of iOS. Apple fixed it. Citizen Lab and Apple believe that Lockdown Mode blocks it.
- **Graphite (2025).** Citizen Lab confirmed Paragon's spyware on the iPhones of journalists. It arrived through an iMessage zero-click flaw on iOS 18.2.1, which Apple fixed in iOS 18.3.1. Citizen Lab wrote that the infection would not have been visible to the person targeted.
- **LANDFALL (2025).** Palo Alto Networks' Unit 42 described spyware for Samsung phones that arrived inside image files. A zero-click path is possible but not confirmed in the report, and no vendor is named.
- **WhatsApp (2019).** A flaw in WhatsApp calls was used against more than 1,400 users, according to the court case WhatsApp brought against NSO Group.

## Not every attack is zero-click

Google's threat researchers report that Predator is mostly delivered as a **one-click** attack: a link, sent through a messenger, that infects the phone when it is opened. For some customers it also uses prepared advertisements that recognise a target and redirect them. A link from a stranger, or even from a known contact who may have been compromised, deserves caution.

## What this means for you

Nothing you did caused a zero-click infection, and nothing you can see warns you. Two things help: installing updates quickly, because every fixed flaw closes a way in, and reducing what a phone accepts from strangers, which is what Lockdown Mode and Advanced Protection do. Neither is a guarantee. See "How to protect yourself".
