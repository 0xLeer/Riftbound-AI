---
name: sim-verbessern
description: Eine Änderung an Riftbound-Engine oder Bot messbar machen - Ausgangswert messen, genau eine Änderung, neu messen, nur bei besserem Wert übernehmen und dokumentieren.
---

# Simulation verbessern

Regel: Eine Verbesserung gilt nur, wenn die Messzahl steigt. Immer gleiche Parameter
(Partien, Seed, Bot) vorher und nachher. Antwort auf Deutsch, jeden Schritt erklären.

## 1. Ausgangswert messen (auf unverändertem Code)

Arbeitskopie muss sauber sein (`git status`). Dann für Seed 1 und Seed 2:

```bash
python scripts/matchups.py --games 100 --legends 24 --seed 1 --procs 4 | tail -2
python scripts/validate.py --games 40 --seed 1 --procs 4 | grep "Winrate-Matrix"
```
Notieren: Matchup-Korrelation r, mittlerer Fehler (MAE), Korrelation gegen das Feld
(`matchups.py`) und Spearman gegen echte Siegquoten (`validate.py`). Mit der Messbasis
in `CLAUDE.md` vergleichen; weicht sie ab, hat sich Code oder Datenstand geändert.
`results/` danach mit `git checkout results/` zurücksetzen.

## 2. Genau eine Änderung

- Eine offene Aufgabe aus Stufe 1 in `ROADMAP.md` (z. B. #3 "reaktive Bots halten
  Ressourcen offen"). Vorher aufschreiben, welche Zahl sich wie bewegen soll.
- Regelfragen gegen die offiziellen Core Rules prüfen (Subagent `regel-pruefer`).
- Neue Regel/Mechanik bekommt einen Test in `tests/`. `pytest` läuft per Hook automatisch.

## 3. Neu messen

Dieselben Befehle mit denselben Parametern. Zusätzlich einen zweiten Seed (`--seed 2`)
für vorher und nachher, damit Zufall nicht als Fortschritt zählt.

## 4. Entscheiden

- **Übernehmen** nur, wenn r bzw. Spearman steigt und der MAE nicht schlechter wird,
  auf beiden Seeds. Ein Anstieg unter ~0,05 bei der Matchup-r liegt im Seed-Rauschen
  und zählt nicht. Sonst die Änderung verwerfen (`git checkout riftbound/`) und das
  Ergebnis trotzdem dokumentieren: Auch "hilft nicht" ist ein Befund.
- **Zusatzkriterium für Mechaniken einzelner Legenden** (Kemal, 16.12.2026): Eine Legende ist
  nur 1/24 des Felds und kann die Matchup-r allein kaum um 0,05 heben. Eine solche Änderung wird
  übernommen, wenn (a) der Fehler dieser Legende gegen das Feld (Simulation − echt, aus
  `results/matchup_validation.md`) auf beiden Seeds klar kleiner wird (mehr als ~3 Pkt.) und
  (b) keine Gesamtzahl (Matchup-r, MAE, Feld-r, Spearman, Kreuzvalidierung) auf einem Seed
  schlechter wird.
- Gemischtes Ergebnis: dem Nutzer offen vorlegen, nicht schönreden.

## 5. Dokumentieren

- Tabelle vorher/nachher (Seed 1 und 2) im PR-Text und im Verlaufsabschnitt von
  `PROJEKT_RIFTBOUND_AI.md`; bei Übernahme die "Messbasis" in `CLAUDE.md` mit
  neuem Commit-Stand aktualisieren.
- `results/matchup_validation.md` mit dem neuen Stand committen.
- Weiterhin klar sagen: Die Simulation ist Forschungswerkzeug, solange die
  kreuzvalidierte Matchup-Vorhersage nicht besser als 50 % ist.
- Im PR `Closes #<nr>` angeben; nach dem Merge `ROADMAP.md` aktualisieren.
