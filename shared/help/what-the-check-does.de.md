---
id: what-the-check-does
title: Was die Prüfung tut, Schritt für Schritt
short: Was die Prüfung tut
summary: Von der Einwilligung bis zum Löschen: was gelesen wird, wohin es geht und was verglichen wird.
updated: 2026-12-20
sources: S14, S15
---
SimpleGo Pegasus Check ist eine freundliche Oberfläche für das **Mobile Verification Toolkit (MVT)**, ein freies forensisches Programm (mvt.re), dessen Dokumentation für fachliche Hilfe auf das Security Lab von Amnesty International verweist. MVT bleibt ein eigenes, unverändertes Programm. Diese App startet es, liest die Dateien, die es schreibt, und erklärt das Ergebnis in einfacher Sprache.

## Die Schritte

1. **Einwilligung.** Die Person, die das Telefon benutzt (bei einem Firmentelefon die Mitarbeiterin oder der Mitarbeiter, nicht nur die Firma), liest, was gelesen wird, was das für die Privatsphäre bedeutet, wo die Ergebnisse bleiben und wie sie gelöscht werden, und stimmt persönlich zu. Ohne das startet nichts.
2. **Indikatorlisten.** Die App hat öffentliche Listen bekannter Spuren: Webadressen, Dateinamen, App-Namen, Prozessnamen und mehr, wie Forschende sie veröffentlichen (Amnesty International und andere). Sie werden über Tor geladen und mit Datum und Quelle gespeichert. Beide Daten sehen Sie vor und nach einer Prüfung.
3. **Die Daten holen.** Bei einem **iPhone** macht die App per USB ein verschlüsseltes Backup. Bei einem **Android-Telefon** liest ein Sammelwerkzeug namens AndroidQF Protokolle, Einstellungen, die App-Liste und, wenn Sie es erlauben, Textnachrichten. Die Android-Daten werden auf diesem Laptop schon beim Schreiben verschlüsselt.
4. **Die Daten öffnen.** Die Daten werden nur auf diesem Laptop geöffnet. Ist das Backup verschlüsselt, entschlüsselt MVT es mit dem Passwort, das Sie gewählt haben.
5. **Vergleichen.** MVT geht Nachrichten, Webverlauf, App- und Prozesslisten, Dateien und Einstellungen durch und vergleicht jeden Eintrag mit den Indikatorlisten. Es vermerkt auch einige ungewöhnliche Dinge, die auf keiner Liste stehen, zum Beispiel eine App, die nicht aus einem Store stammt.
6. **Ergebnis.** Die App zeigt eine von zwei Überschriften: "Keine bekannten Spuren gefunden" oder "Verdächtige Spur gefunden". Sie nennt, was geprüft wurde, die Daten der Indikatorlisten und eventuelle Hinweise.
7. **Löschen.** Die kopierten Telefondaten werden gleich nach der Prüfung überschrieben und entfernt. Das Ergebnis bleibt verschlüsselt, bis Sie es löschen.

## Nichts verlässt den Laptop

MVT wird mit abgeschaltetem Netzwerkzugriff gestartet. Wo das System es erlaubt, läuft es in einem leeren Netzwerk-Namensraum und könnte sich selbst bei einer falschen Einstellung nicht verbinden. Die einzige Netznutzung dieser App ist der Tor-Download der öffentlichen Indikatorlisten, und dabei wird nichts über Sie oder Ihr Telefon gesendet.
