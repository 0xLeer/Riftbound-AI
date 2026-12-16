---
name: deck-check
description: Fokus-Auswertung einer Riftbound-Legende aus echten Turnierdaten - Siegquote gegen das Feld, Matchups, Konsens-Liste. Nutzen, wenn der Nutzer fragt, wie gut eine Legende oder Liste ist.
---

# Deck-Check

Eingabe: eine Legende (z. B. `Sett`). Grundlage sind nur echte Daten
(`data/winrate_matrix.json`, `data/meta_decks.json`). Die Simulation fließt nicht ein.
Antwort auf Deutsch, jeden Schritt kurz erklären.

## 1. Datenstand prüfen

`fetched_at` in `data/winrate_matrix.json` und `since` in `data/meta_decks.json` ansehen.
Ist der Stand älter als eine Turnierwoche oder gab es seitdem einen Bann/ein neues Set
(frisch nachschlagen), dem Nutzer zuerst den Skill `meta-update` empfehlen.

## 2. Auswerten

```bash
python scripts/meta_radar.py --legend <Legende>
python scripts/consensus_list.py <Legende>
python scripts/best_deck.py
```

## 3. Bericht

- **Einordnung:** Tier, erwartete Siegquote gegen das Feld mit Intervall, Platz-1-Chance,
  Rang in der Gesamtliste, Meta-Anteil
- **Matchups:** die 3-5 schlechtesten und besten, jeweils mit Anzahl echter Partien.
  Matchups unter ~30 Partien als unsicher markieren.
- **Liste:** Konsens-Liste (40 Karten, Runen, Schlachtfelder) und die bestplatzierte
  echte Liste (Spieler, Turnier, Platz/Teilnehmer). Abweichungen zwischen beiden nennen.
- **Einschränkungen:** wenig gespielte Legenden (Spielereffekt), Abstand zur Spitze
  kleiner als ~2 Punkte = Rauschen
- Vergleich mit der aktuellen Empfehlung in `results/empfehlung.md`
