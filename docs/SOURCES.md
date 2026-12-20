# Sources for the knowledge and help section

Every text in `engine/pegasus/data/knowledge/` is written in our own words and carries the date it was written (`updated:` in its header; the App shows the newest date). This file lists what each text rests on. It was checked on **2026-12-19**; three texts were changed on 2026-12-20 (see their `updated:` lines).

"Fetched" means a person or tool opened the page and read it on 2026-12-19. "Excerpt only" means the page could not be opened (it answered 403 or was blocked) and we know it only from a search-result excerpt or from a second source that cites it. Claims that rest on an excerpt only are worded cautiously or left out. Nothing is quoted at length.

| ID | Source | Publisher | Date on the page | Status | Used for |
|---|---|---|---|---|---|
| S01 | [Massive data leak reveals Israeli NSO spyware used to target activists, journalists, and political leaders](https://www.amnesty.org/en/latest/press-release/2021/07/the-pegasus-project/) | Amnesty International | 2021-07-18 | fetched | Pegasus Project, about 50,000 numbers, at least 180 journalists, numbers were selected, not proven infections |
| S02 | [Forensic Methodology Report: How to catch NSO Group's Pegasus](https://www.amnesty.org/en/latest/news/2021/07/forensic-methodology-report-how-to-catch-nso-groups-pegasus/) | Amnesty International Security Lab | 2021-07-18, modified 2023-08-10 | fetched | journalists, lawyers and human rights defenders among those examined; Pegasus on iOS and persistence |
| S03 | [FORCEDENTRY: NSO Group iMessage Zero-Click Exploit Captured in the Wild](https://citizenlab.ca/2021/09/forcedentry-nso-group-imessage-zero-click-exploit-captured-in-the-wild/) | Citizen Lab | 2021-09-13 | fetched | zero-click through iMessage, patched September 2021 |
| S04 | [BLASTPASS: NSO Group iPhone Zero-Click, Zero-Day Exploit Captured in the Wild](https://citizenlab.ca/2023/09/blastpass-nso-group-iphone-zero-click-zero-day-exploit-captured-in-the-wild/) | Citizen Lab | 2023-09-07 | fetched | PassKit attachments, Lockdown Mode believed to block it |
| S05 | [First Forensic Confirmation of Paragon's iOS Mercenary Spyware Finds Journalists Targeted ("Graphite Caught")](https://citizenlab.ca/2025/06/first-forensic-confirmation-of-paragons-ios-mercenary-spyware-finds-journalists-targeted/) | Citizen Lab | 2025-06-12 | fetched | Graphite, iMessage zero-click on iOS 18.2.1, fixed in 18.3.1, infection not visible to the target |
| S06 | [Hooking Candiru: Another Mercenary Spyware Vendor Comes into Focus](https://citizenlab.ca/2021/07/hooking-candiru-another-mercenary-spyware-vendor-comes-into-focus/) | Citizen Lab | 2021-07-15 | fetched | Candiru sells only to governments |
| S07 | [Sanctioned but Still Spying: Intellexa's Prolific Zero-Day Exploits Continue](https://cloud.google.com/blog/topics/threat-intelligence/intellexa-zero-day-exploits-continue) | Google Threat Intelligence Group | 2025-12-03 | fetched | Predator and Intellexa, one-click links through messengers, prepared advertisements |
| S08 | [Spyware vendor targets users in Italy and Kazakhstan](https://blog.google/threat-analysis-group/italian-spyware-vendor-targets-users-in-italy-and-kazakhstan/) | Google Threat Analysis Group | 2022-06-23 | fetched | RCS Labs |
| S09 | [About Apple threat notifications and protecting against mercenary spyware](https://support.apple.com/en-us/102174) | Apple | 2026-08-13 | fetched | threat notifications, what Apple never asks, who is typically targeted, "vast majority never targeted" |
| S10 | [About Lockdown Mode](https://support.apple.com/en-us/105120) (German: [Informationen zum Blockierungsmodus](https://support.apple.com/de-de/105120)) | Apple | 2026-09-14 | fetched | what Lockdown Mode blocks, iOS 16 or later |
| S11 | [Improve device security with Advanced Protection for Android](https://support.google.com/android/answer/16339980) | Google | no date on the page | fetched | Advanced Protection on Android |
| S12 | [Google Advanced Protection Program](https://support.google.com/accounts/answer/7539956) | Google | no date on the page | fetched | account protection, passkeys and security keys |
| S13 | [GrapheneOS FAQ, supported devices](https://grapheneos.org/faq#supported-devices) | GrapheneOS | read 2026-12-19 | fetched | only Google Pixel models are officially supported |
| S14 | [MVT documentation: Introduction, Indicators](https://docs.mvt.re/en/latest/introduction/) (same text in the repository tag v2026.12.17) | MVT project | tag v2026.12.17 | fetched | MVT is not for end-user self-assessment, public indicators cannot show a device is "clean", where to get expert help, consensual use |
| S15 | [MVT documentation: Android methodology, iOS install and backup](https://docs.mvt.re/en/latest/android/methodology/) | MVT project | tag v2026.12.17 | fetched | AndroidQF replaces ADB analysis; pymobiledevice3 for iPhone backups; Android has fewer useful data sources |
| S16 | [Apple threat notifications and spyware](https://www.accessnow.org/apple-threat-notifications-and-spyware/) and [Digital Security Helpline](https://www.accessnow.org/help/) | Access Now | 2026-08-26 (guide); helpline page read 2026-12-19 | fetched | "no obvious signs" is not "no attack", keep the device, helpline details (24/7, ten languages, reply within two hours as stated on the page) |
| S17 | [CPJ Safety Advisory: Journalists targeted by Pegasus](https://cpj.org/2019/11/cpj-safety-advisory-journalist-targets-of-pegasus/) | Committee to Protect Journalists | 2019-11-06, updated 2026-03-18 | fetched | journalists learn of infections through experts; restart habit; use another device |
| S18 | [RSF's recommendations for those who could be spied on with Pegasus](https://rsf.org/en/news/rsfs-recommendations-those-who-could-be-spied-pegasus) and [RSF Digital Security Lab](https://rsf.org/en/digital-security-lab) | Reporters Without Borders | 2021-07-23; 2023-02-01 | fetched | keep the device as evidence, a restart can stop Pegasus on iPhone temporarily, the Lab examines devices for journalists |
| S19 | [Device integrity](https://www.privacyguides.org/en/device-integrity) | Privacy Guides | undated | fetched | restarts help only against non-persistent malware |
| S20 | Mercenary Spyware auf Apple-Geräten ([BSI](https://www.bsi.bund.de/DE/Themen/Unternehmen-und-Organisationen/Informationen-und-Empfehlungen/Empfehlungen-nach-Angriffszielen/Buero/Apple_Mercenary-Spyware/apple_mercenary-spyware_node.html)) | Bundesamt für Sicherheit in der Informationstechnik | November 2026 | fetched | update unless a forensic analysis is planned, consider replacing the device when the risk is high |
| S21 | [Thai Opposition Leader Hacked With Paragon Spyware During 2026 Elections](https://citizenlab.ca/research/thai-opposition-leader-hacked-with-paragon-spyware-during-2026-elections/) | Citizen Lab | 2026-12-10 | fetched | recent case, politicians as targets, some functions survived restarts and updates |
| S22 | [LANDFALL is new commercial-grade Android spyware](https://unit42.paloaltonetworks.com/landfall-is-new-commercial-grade-android-spyware/) | Palo Alto Networks Unit 42 | 2025-11-07 | fetched | Samsung phones, image files, zero-click possible but not confirmed |
| S23 | [What's New in Android Security and Privacy in 2026](https://blog.google/security/whats-new-in-android-security-privacy-2026/) and [TechCrunch on Intrusion Logging](https://techcrunch.com/2026/05/12/google-launches-new-android-security-feature-to-help-uncover-spyware-attacks/) | Google; TechCrunch | 2026-05-12 | fetched | Intrusion Logging is opt-in, rolling out, Pixel first |
| S24 | [Android Intrusion Logging as a new source of data for consensual forensic analysis](https://securitylab.amnesty.org/latest/2026/05/android-intrusion-logging-as-a-new-source-of-data-for-consensual-forensic-analysis/) | Amnesty International Security Lab | 2026-05 | **excerpt only** (403), also cited by the MVT documentation | logging has to be on before an attack |
| S25 | [You've been targeted by government spyware, now what?](https://techcrunch.com/2025/12/29/youve-been-targeted-by-government-spyware-now-what/) | TechCrunch | 2025-12-29 | fetched | spyware may leave no traces; steps after a finding |
| S26 | [Spyware maker NSO Group blocked from targeting WhatsApp](https://techcrunch.com/2025/10/18/spyware-maker-nso-group-blocked-from-whatsapp) | TechCrunch | 2025-10-18 | fetched | permanent injunction October 2025; 2019 campaign against more than 1,400 users |
| S27 | [Governments can hack into your phone while you sleep](https://www.amnesty.org/en/latest/impact/2023/09/governments-can-hack-into-your-phone-while-you-sleep-this-is-how-to-stop-it/) | Amnesty International | 2023-09-25 | fetched | background for Lockdown Mode |

## Things we did not use because they could not be checked

- The NSA's "Mobile Device Best Practices" (weekly restart advice): the PDF could not be opened, so it is not cited. The restart advice in the texts rests on S17, S18 and S19 and is worded as a weak habit.
- Amnesty's "Predator Files" pages and the Amnesty article "Inside Pegasus" (2026-07): not opened (403). Network-injection delivery of Predator is therefore not stated.
- Citizen Lab guidance about replacing a device (page not found) and a Front Line Defenders helpline page (not opened): not used. Citizen Lab's contact page says it does not give technical support to individuals.
- WhatsApp's 2019 call flaw (CVE-2019-3568): only press coverage and the court case reporting (S26) were found, so only the number from the case is used.

## Disagreements between sources, and what the texts do

| Question | What the sources say | What the texts say |
|---|---|---|
| Factory reset after a finding | CPJ lists it as an option if the phone must stay in use. RSF and Access Now say it can destroy evidence and does not stop re-infection. | Do not reset; ask the experts first. |
| Update before an examination | Access Now: update. BSI: update unless a forensic analysis is planned. | Left to the helpline; both views are named. |
| Restart as protection | Amnesty International (2021-07-18, S02) and RSF (2021-07-23, S18) describe Pegasus on iOS as not surviving a restart. Citizen Lab (2026-12-10, S21, Paragon in Thailand) describes functions built to survive restarts and updates. | A weak extra habit; every statement about surviving or not surviving a restart names its source and date in the text itself (rule from the project owner, 2026-12-20, checked by a test). |
| Intrusion Logging scope | Google: Android 16 December update or newer. TechCrunch and Amnesty: Pixel only for now. | "Offered on Pixel phones first"; has to be on beforehand. |
| Vendor status | Sanctions, ownership and contracts changed during 2025 and 2026. | The vendor list carries an "as of" date. |

## Keeping it current

When a text is changed, update its `updated:` line and this file. The App shows the newest date, so a reader can see how old the section is. The facts most likely to age first: vendor names and status, the Android Intrusion Logging rollout, Apple's and Google's setting names, and the helpline details.
