---
id: what-it-can-and-cannot-find
title: Was die Prüfung finden kann und was nicht, und warum "keine bekannten Spuren" kein Beweis ist
short: Was sie finden kann und was nicht
summary: Die Grenzen öffentlicher Indikatorlisten, von iPhone-Backups und Android-Sammlungen.
updated: 2026-12-20
sources: S14, S15, S05
---
## Was sie finden kann

- Spuren, die Forschende in echten Angriffen schon gefunden und als Indikatoren veröffentlicht haben: zum Beispiel Webadressen, die Pegasus oder Predator benutzen, Namen schädlicher Dateien oder Prozesse und die Kennungen bekannter schädlicher Apps.
- Zeichen derselben Spuren in den Daten, die sie lesen kann: Nachrichten, Webverlauf, App-Listen, Systemdateien und Protokolle.
- Einige ungewöhnliche Einstellungen, die einen Blick wert sind, etwa ein Root-Werkzeug auf einem Android-Telefon oder eine App, die nicht aus einem Store stammt. Das sind Hinweise, keine Urteile.

## Was sie nicht finden kann

- **Alles Neue oder Nichtöffentliche.** Öffentliche Listen enthalten nur, was veröffentlicht wurde. Die Dokumentation von MVT selbst sagt, dass öffentliche Indikatoren nicht ausreichen, um ein Gerät als "sauber" einzustufen, und dass man sich mit ihnen allein in falscher Sicherheit wiegen kann. Fachleute nutzen auch Listen, die nicht öffentlich sind.
- **Spuren, die nicht mehr da sind.** Neustarts, Updates und Aufräumroutinen der Spyware können Spuren entfernen (zum Beispiel berichtete Amnesty International am 18.07.2021, Pegasus unter iOS habe sich nach einem Neustart nicht mehr gehalten). Android-Protokolle sind begrenzt, ältere Einträge werden überschrieben.
- **Dinge, die ein Backup nicht enthält.** Ein iPhone-Backup enthält nur einen Teil dessen, was auf dem Telefon ist. Ein vollständiger Dateisystem-Abzug ist umfassender, braucht aber einen Jailbreak, und den bietet diese App nicht an. Android liefert weniger brauchbare Datenquellen als das iPhone, deshalb ist die Android-Prüfung begrenzter.
- **Spyware, die in den gelesenen Daten keine Spur hinterlässt.**

## Warum die Überschrift so formuliert ist

"Keine bekannten Spuren gefunden" sagt, was geschehen ist: wir haben verglichen und keine Übereinstimmung gefunden. Es sagt nicht, dass nichts da ist. Deshalb sagt die App nie, ein Telefon sei "sauber" oder "sicher", und ein Treffer wird als "verdächtige Spur" gezeigt, nicht als Infektion. Ein Treffer kann von einem wiederverwendeten Link oder einem fehlerhaften Listeneintrag kommen. Nur Fachleute können das entscheiden.

## Ein Wort zum Werkzeug selbst

MVT sagt von sich, es sei ein forensisches Werkzeug für Technikerinnen und Techniker und nicht für die Selbstprüfung durch Endnutzende gedacht. Diese App ergänzt Einwilligung, einfache Sprache und einen klaren Weg zu Fachleuten, kann diese Grenze aber nicht aufheben. Wenn Sie wirklich gefährdet sind, nutzen Sie diese Prüfung als ersten Schritt und bitten Sie das Security Lab von Amnesty International oder Access Now um eine richtige Untersuchung.
