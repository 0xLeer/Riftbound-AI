# Karten-Bewertung ohne Simulation (#51)

Commit `5a78ce5` · 2026-12-17 · neuestes Set **RAD** · 249 Turnierdecks (Radiance nach Bann) · 756 Karten älterer Sets, 139 Karten des neuesten Sets.

## Test auf dem neuesten Set (Spearman mit echter Spielrate)

| Karten | n | gespielt | Modell | Baseline Might/Kosten | Differenz 95-%-KI | Effizienz-Überschuss | Seltenheit |
|---|---|---|---|---|---|---|---|
| alle | 139 | 72 | +0,07 | +0,14 | -0,35 bis +0,20 | +0,18 | +0,06 |
| nur Einheiten | 86 | 49 | +0,28 | +0,14 | -0,17 bis +0,44 | +0,22 | +0,10 |

**Baseline klar geschlagen: nein** (vorab festgelegt: untere KI-Grenze der Differenz > 0 für alle Karten und für Einheiten).

## Leave-one-set-out auf den älteren Sets

Regularisierung λ = 1000.0 (gewählt nach mittlerem Spearman über die Sets).

| Test-Set | Karten | n | gespielt | Modell | Baseline Might/Kosten | Effizienz-Überschuss | Seltenheit |
|---|---|---|---|---|---|---|---|
| OGN | alle | 247 | 125 | +0,18 | -0,12 | +0,20 | -0,13 |
| OGN | Einheiten | 143 | 68 | +0,13 | +0,04 | +0,10 | -0,04 |
| SFD | alle | 181 | 92 | +0,32 | -0,16 | +0,07 | +0,15 |
| SFD | Einheiten | 105 | 44 | +0,32 | +0,11 | +0,21 | +0,20 |
| UNL | alle | 187 | 96 | +0,12 | -0,05 | -0,08 | +0,20 |
| UNL | Einheiten | 118 | 58 | +0,11 | -0,05 | +0,01 | +0,23 |
| VEN | alle | 141 | 65 | +0,28 | -0,08 | +0,16 | +0,13 |
| VEN | Einheiten | 91 | 39 | +0,35 | -0,00 | +0,08 | +0,26 |

## Effizienz-Kurve (Kosten-Punkte je Effekt-Einheit, ältere Sets)

Kosten = Energie + Power, je Kartentyp eine Regression. Preis = Kosten-Punkte je Einheit des Effekts; Wert pro Kosten-Punkt = 1 / Preis (nur sinnvoll bei positivem Preis). Negative Preise heißen: Karten mit diesem Merkmal sind bei sonst gleichen Effekten billiger (Nachteil oder Bedingung).

**gear** (n = 97, Kurve vs. echte Kosten r = +0.82, Grundkosten 2.82)

| Merkmal | Preis | Wert pro Kosten-Punkt |
|---|---|---|
| fx_score | +7.58 | +0.13 |
| kw_stun | +3.54 | +0.28 |
| fx_banish | +2.08 | +0.48 |
| fx_recall | -1.80 | +– |
| kw_empower | +1.53 | +0.66 |
| fx_kill | +1.52 | +0.66 |
| kw_equip | -1.10 | +– |
| fx_might_minus | -1.08 | +– |
| fx_token | +0.94 | +1.06 |
| fx_draw | -0.86 | +– |
| fx_discard | +0.78 | +1.28 |
| kw_vision | -0.74 | +– |

**spell** (n = 202, Kurve vs. echte Kosten r = +0.56, Grundkosten 4.73)

| Merkmal | Preis | Wert pro Kosten-Punkt |
|---|---|---|
| fx_recall | +2.77 | +0.36 |
| kw_reaction | -2.52 | +– |
| kw_flow | -1.87 | +– |
| fx_each_enemy | +1.85 | +0.54 |
| kw_repeat | -1.35 | +– |
| kw_ganking | -1.34 | +– |
| fx_move | -1.19 | +– |
| kw_action | -1.10 | +– |
| fx_cost_reduce | +1.08 | +0.92 |
| fx_counter | +0.97 | +1.03 |
| kw_predict | +0.77 | +1.30 |
| fx_kill | +0.73 | +1.36 |

**unit** (n = 457, Kurve vs. echte Kosten r = +0.92, Grundkosten 0.24)

| Merkmal | Preis | Wert pro Kosten-Punkt |
|---|---|---|
| fx_bounce | -1.52 | +– |
| might | +1.07 | +0.93 |
| kw_empower | -0.96 | +– |
| fx_kill | +0.80 | +1.24 |
| kw_flow | -0.69 | +– |
| fx_cost_reduce | +0.69 | +1.44 |
| kw_backline | -0.60 | +– |
| kw_shield | +0.51 | +1.98 |
| kw_stun | -0.43 | +– |
| kw_add | +0.36 | +2.76 |
| kw_deathknell | +0.35 | +2.87 |
| kw_buff | +0.33 | +3.05 |


## Höchste Vorhersagen im neuesten Set

| Karte | Vorhersage | echte Spielrate | Decks |
|---|---|---|---|
| Last Caress | 0.46 | 0.00 | 0/7 |
| Blade of the Exile | 0.42 | 1.00 | 5/5 |
| Demon Shade | 0.15 | 0.00 | 0/97 |
| Siren's Song | 0.14 | 0.03 | 3/97 |
| The Waters' Wage | 0.13 | 0.00 | 0/97 |
| Cataclysm | 0.13 | 0.00 | 0/76 |
| Hunker Down | 0.13 | 0.15 | 16/109 |
| Battle Preparations | 0.13 | 0.34 | 37/109 |
| Satchel Charge | 0.12 | 0.00 | 0/97 |
| Ki Burst | 0.12 | 0.02 | 2/109 |
| Forbidden Technique | 0.11 | 0.02 | 1/61 |
| Evelynn - Consuming | 0.11 | 0.03 | 2/76 |
| High Note | 0.10 | 0.00 | 0/82 |
| Life from Stone | 0.10 | 0.18 | 20/109 |
| Hold 'Em | 0.10 | 0.13 | 10/76 |

## Meistgespielte Karten des neuesten Sets

| Karte | Rang der Vorhersage | echte Spielrate | Decks |
|---|---|---|---|
| Blade of the Exile | 2 | 1.00 | 5/5 |
| Bedeviling Stranger | 75 | 0.57 | 55/97 |
| The Empyrean | 114 | 0.51 | 42/82 |
| Trifarian Captain | 83 | 0.51 | 37/73 |
| The Good Stuff | 115 | 0.40 | 39/97 |
| Reckless Innovator | 42 | 0.39 | 38/97 |
| Battle Preparations | 8 | 0.34 | 37/109 |
| Mordekaiser - Dominating | 122 | 0.32 | 23/73 |
| Portable Portal | 38 | 0.30 | 23/76 |
| Pillaged Armory | 102 | 0.24 | 18/76 |
| Elnuk Herd | 63 | 0.18 | 14/76 |
| Life from Stone | 14 | 0.18 | 20/109 |
| Shimmering Swimmer | 103 | 0.18 | 11/61 |
| Concert Poster | 43 | 0.15 | 11/73 |
| Hunker Down | 7 | 0.15 | 16/109 |

Spielrate = Anteil der Turnierdecks mit passenden Domänen, die die Karte im Hauptdeck oder als Champion führen. Gebannte Karten sind ausgelassen. Die Turnierdecks stammen alle aus dem Radiance-Meta; "ältere Sets" heißt Spielrate älterer Karten im aktuellen Meta.
