---
name: sim-verbessern
description: Eine Änderung an Riftbound-Engine oder Bot messbar machen - Ausgangswert messen, genau eine Änderung, neu messen, nur bei besserem Wert übernehmen (Regel-Fixes: eigene Übernahmeregel) und dokumentieren.
---

# Simulation verbessern

Regel: Eine Verbesserung gilt nur, wenn die Messzahl steigt. Immer gleiche Parameter
(Partien, Seed, Bot) vorher und nachher. Antwort auf Deutsch, jeden Schritt erklären.

## 1. Ausgangswert messen (auf unverändertem Code)

Arbeitskopie muss sauber sein (`git status`), gemessen wird der Ausgangscommit (meist `main`):

```bash
python scripts/messung.py              # LookaheadBot, 40 Partien, Seed 1+2 + crossval (gut 2,5 h)
python scripts/messung.py --schnell    # Vorprüfung mit GreedyBot (ca. 2 Min.), schreibt nichts
```
Die volle Messung schreibt `results/messung_<hash>.json` (Werte + Commit-Hash). Gibt es die Datei
für diesen Hash schon, ist der Ausgangswert bereits gemessen: sie verwenden, nicht neu messen.
Seit #37 entscheidet die Messung mit dem LookaheadBot (40 Partien je Matchup bzw. je Deck).
Die Vorprüfung mit `--schnell` zeigt nur, ob sich eine lange Messung lohnt. Lange Messungen
im Hintergrund starten; passt es besser, lokal auf Kemals PC laufen lassen (CLAUDE.md).
Mit der Messbasis in `CLAUDE.md` vergleichen; weicht sie ab, hat sich Code oder Datenstand geändert.

## 2. Genau eine Änderung

- Eine offene Aufgabe aus Stufe 1 in `ROADMAP.md` (z. B. #3 "reaktive Bots halten
  Ressourcen offen"). Vorher aufschreiben, welche Zahl sich wie bewegen soll.
- Regelfragen gegen die offiziellen Core Rules prüfen (Subagent `regel-pruefer`).
- Neue Regel/Mechanik bekommt einen Test in `tests/`. `pytest` läuft per Hook automatisch.

## 3. Neu messen

Änderung committen, dann `python scripts/messung.py --basis results/messung_<ausgangshash>.json`.
Gleiche Parameter (Bot, Partien, Seeds 1 und 2). **Die erste Messung zählt:** kein Nachmessen,
kein Seed-Wechsel, auch wenn das Ergebnis knapp ist (das Skript verweigert eine zweite Messung
desselben Hashes). Bei Regel-Fixes wird ein Fehler von `--basis` nur berichtet, er ist kein Veto.

## 4. Entscheiden

- **Regel-Fixes** (Lücken aus `reports/regel-luecken.md`, Kemal 17.12.2026): eigene Übernahmeregel.
  Übernommen wird, wenn (1) der PR die Regelstelle aus `docs/regeln/` zitiert, (2) Tests in `tests/` die
  Regel festhalten und auf dem alten Code fehlschlagen (vorher mit dem alten Stand prüfen),
  (3) `scripts/gold_set.py` in beiden Teilwerten nicht schlechter wird und (4) `scripts/messung.py` auf Seed 1 und 2 gelaufen
  ist und die Werte im PR stehen. Die Messwerte werden nur berichtet, sie sind **kein Veto**.
  Schritte 1, 3 und 5 gelten trotzdem (Ausgangswert und neue Messung, Messdateien committen).
- **Übernahmeregel** (Pflicht für Bot-, Parser- und Heuristik-Änderungen in `riftbound/`, auch Parser-Runden): Auf keinem
  Seed wird eine Gesamtzahl schlechter als Korrelationen (Matchup-r, Feld-r, Spearman,
  Kreuzvalidierungs-Skill) −0,03 bzw. MAE +0,5 Pkt. `--basis` prüft das und endet sonst mit Fehler.
  Verletzt: Änderung verwerfen und das Ergebnis trotzdem dokumentieren.
- **Als Verbesserung** zählt eine Bot-/Engine-Änderung nur, wenn r bzw. Spearman zusätzlich
  steigt, auf beiden Seeds. Ein Anstieg unter ~0,05 bei der Matchup-r liegt im Seed-Rauschen.
  Auch "hilft nicht" ist ein Befund.
- **Zusatzkriterium für Mechaniken einzelner Legenden** (Kemal, 16.12.2026): Eine Legende ist
  nur 1/24 des Felds und kann die Matchup-r allein kaum um 0,05 heben. Eine solche Änderung wird
  übernommen, wenn (a) der Fehler dieser Legende gegen das Feld (Simulation − echt, aus
  `results/matchup_validation.md`) auf beiden Seeds klar kleiner wird (mehr als ~3 Pkt.) und
  (b) keine Gesamtzahl (Matchup-r, MAE, Feld-r, Spearman, Kreuzvalidierung) auf einem Seed
  schlechter wird.
- Gemischtes Ergebnis: dem Nutzer offen vorlegen, nicht schönreden.

## 5. Dokumentieren

- Messdateien `results/messung_<hash>.json` (Ausgang und neu) committen.
- Tabelle vorher/nachher (Seed 1 und 2) im PR-Text mit dem Hash des Ausgangswerts und im Verlaufsabschnitt von
  `PROJEKT_RIFTBOUND_AI.md`; bei Übernahme die "Messbasis" in `CLAUDE.md` mit
  neuem Commit-Stand aktualisieren.
- `results/matchup_validation.md` mit dem neuen Stand committen.
- Weiterhin klar sagen: Die Simulation ist Forschungswerkzeug, solange die
  kreuzvalidierte Matchup-Vorhersage nicht besser als 50 % ist.
- Eintrag in `reports/arbeitslog.md` im selben PR (auch bei verworfener Änderung).
- Subagent `code-reviewer` laufen lassen, Ergebnis als Abschnitt `## Review` in den PR-Text.
- Parser: höchstens 2 Runden pro PR; Änderungen an der Abdeckungszählung in einen eigenen PR.
- Im PR `Closes #<nr>` angeben; nach dem Merge `ROADMAP.md` aktualisieren.
