# Vorausschauender Bot (LookaheadBot) – Ergebnisse

## Spielstärke

| Einstellung | Gegen GreedyBot |
|---|---|
| 4 Kandidaten, 3 Simulationen | 62 % (200 Partien) |
| 6 Kandidaten, 3 Simulationen (Standard) | 66 % (240 Partien) |
| 8 Kandidaten, 5 Simulationen | 67 % (200 Partien) |
| andere Gewichte der Bewertung | 64–66 % (kein klarer Unterschied) |

Mehr Kandidaten helfen mehr als mehr Simulationen pro Kandidat.

## Realitätscheck (Rangkorrelation Simulation vs. echte Platzierung, 36 Legenden)

| Engine / Bot | Spearman |
|---|---|
| v0.1 ohne Effekte, GreedyBot | +0.09 |
| v0.2 mit Effekten, GreedyBot | +0.20 bis +0.27 (je nach Durchlauf) |
| v0.2 mit Effekten, LookaheadBot | +0.25 |

Der stärkere Bot macht die Simulation kaum realistischer. Er spielt die Decks,
die in der Engine stark sind, noch besser aus (Spannweite 10–90 % Siegquote).

## Wichtigste Erkenntnis

Die systematisch unterschätzten Legenden sind fast alle **Ausrüstungs-Decks**:
Orianna (10 %), Ornn (19 %), Azir (19 %), Jayce (21 %). Ausrüstung wird bisher
nur als Might-Bonus plus Keywords angelegt; aktivierbare Ausrüstungsfähigkeiten,
Ausrüsten-Kosten, WEAPONMASTER, Jayces Bereitmachen und Oriannas
„Ausrüstung wird zur Einheit" fehlen. Dazu kommen Seraphine, Irelia und Ezreal,
die von HIDDEN, mehrfachem Zielen und Bereitmachen leben.

Der nächste Hebel für realistischere Ergebnisse liegt deshalb in der Engine
(Ausrüstung), nicht im Bot.
