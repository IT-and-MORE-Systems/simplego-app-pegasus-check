---
id: zero-click
title: Wie Zero-Click-Angriffe funktionieren
short: Zero-Click-Angriffe
summary: Angriffe, die keinen Fingertipp brauchen, wie sie ankommen und was über neuere Fälle bekannt ist.
updated: 2026-12-19
sources: S03, S04, S05, S07, S09, S10, S22, S26
---
Bei den meisten Angriffen, von denen man hört, muss man selbst etwas tun: eine Datei öffnen, einen Link antippen, eine App installieren. Ein **Zero-Click-Angriff** braucht nichts von Ihnen. Die Angreifenden schicken etwas an Ihr Telefon, zum Beispiel eine Nachricht mit einer präparierten Datei, und ein Fehler in der Art, wie das Telefon diese Datei verarbeitet, lässt sie Code ausführen. Das kann geschehen, bevor Sie die Nachricht überhaupt sehen.

## Fälle, die Forschende dokumentiert haben

- **FORCEDENTRY (2021).** Citizen Lab fing einen Exploit ein, der über iMessage ein iPhone ohne jeden Fingertipp mit Pegasus infizierte. Apple hat die Lücke im September 2021 geschlossen.
- **BLASTPASS (2023).** Eine weitere Angriffskette über iMessage, von Citizen Lab gefunden, mit Anhängen, die von PassKit, einem Teil von iOS, verarbeitet werden. Apple hat sie behoben. Citizen Lab und Apple gehen davon aus, dass der Blockierungsmodus (Lockdown Mode) sie abwehrt.
- **Graphite (2025).** Citizen Lab bestätigte Paragons Spyware auf den iPhones von Journalistinnen und Journalisten. Sie kam über eine iMessage-Zero-Click-Lücke in iOS 18.2.1, die Apple mit iOS 18.3.1 behoben hat. Citizen Lab schrieb, die Infektion wäre für die betroffenen Personen nicht sichtbar gewesen.
- **LANDFALL (2025).** Unit 42 von Palo Alto Networks beschrieb Spyware für Samsung-Telefone, die in Bilddateien ankam. Ein Zero-Click-Weg ist möglich, im Bericht aber nicht bestätigt, und ein Hersteller wird nicht genannt.
- **WhatsApp (2019).** Eine Lücke bei WhatsApp-Anrufen wurde laut dem Verfahren, das WhatsApp gegen die NSO Group geführt hat, gegen mehr als 1.400 Nutzerinnen und Nutzer eingesetzt.

## Nicht jeder Angriff ist Zero-Click

Die Bedrohungsforschung von Google berichtet, dass Predator meist als **One-Click-Angriff** ausgeliefert wird: ein Link, über einen Messenger geschickt, der das Telefon beim Öffnen infiziert. Bei manchen Kunden nutzt sie auch präparierte Werbeanzeigen, die ein Ziel erkennen und umleiten. Ein Link von einer fremden Person, oder auch von einem bekannten Kontakt, der selbst betroffen sein könnte, verdient Vorsicht.

## Was das für Sie heißt

Nichts, was Sie getan haben, löst eine Zero-Click-Infektion aus, und nichts, was Sie sehen können, warnt Sie. Zwei Dinge helfen: Updates schnell installieren, denn jede geschlossene Lücke schließt einen Weg hinein, und verringern, was ein Telefon von Fremden annimmt, so wie es der Blockierungsmodus und der erweiterte Schutz tun. Beides ist keine Garantie. Siehe "So schützen Sie sich".
