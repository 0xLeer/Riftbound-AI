# Deck-Baukasten ohne Simulation: Rückwärtstest

Commit `2062773` · 2026-12-17 · neuestes Set **RAD** · 52 Legenden mit mindestens 3 Turnierdecks (249 Decks, Radiance nach Bann).

Wert je Karte = Effizienz-Überschuss (#51, Kurve ohne das neueste Set gelernt). Kostenkurve und Deckregeln vorab festgelegt, nicht aus Turnierlisten gelernt. Keine Simulation.

## Mittel über alle Legenden

| Wert | Überlappung mit echten Decks | Radiance: Trefferquote | Radiance: Abdeckung |
|---|---|---|---|
| Effizienz-Überschuss | 5 % | 11 % | 7 % |
| Baseline Might/Kosten | 5 % | 21 % | 9 % |
| Zufall (Mittel aus 20) | 6 % | 11 % | 6 % |

Effizienz besser als beide Baselines: Überlappung bei 11 von 52 Legenden, Radiance-Trefferquote bei 3, Radiance-Abdeckung bei 5.

Überlappung = Σ min(Kopien im Vorschlag, mittlere Kopien in den echten Decks) / 40. Echte Radiance-Karten = in mindestens 25 % der Decks der Legende.

## Je Legende

| Legende | Decks | Überlappung Effizienz / Might / Zufall | Radiance Treffer Effizienz / Might / Zufall | Radiance Abdeckung Effizienz / Might / Zufall |
|---|---|---|---|---|
| Vex, Gloomist | 21 | 9 % / 16 % / 5 % | 0 % / 33 % / 18 % | 0 % / 25 % / 9 % |
| Lillia, Bashful Bloom | 12 | 2 % / 2 % / 8 % | 0 % / 0 % / 16 % | 0 % / 0 % / 10 % |
| Nasus, Curator of the Sands | 11 | 1 % / 0 % / 6 % | 0 % / 0 % / 3 % | 0 % / 0 % / 5 % |
| Diana, Scorn of the Moon | 10 | 4 % / 4 % / 6 % | 0 % / 0 % / 0 % | 0 % / 0 % / 0 % |
| Irelia, Blade Dancer | 10 | 6 % / 2 % / 6 % | 33 % / 33 % / 14 % | 20 % / 20 % / 9 % |
| Master Yi, Wuju Bladesman | 10 | 4 % / 3 % / 4 % | 0 % / 0 % / 0 % | 0 % / 0 % / 0 % |
| Fiora, Grand Duelist | 8 | 2 % / 2 % / 6 % | 0 % / 0 % / 7 % | 0 % / 0 % / 4 % |
| Evelynn, Agony's Embrace | 7 | 20 % / 7 % / 7 % | 25 % / 33 % / 13 % | 12 % / 12 % / 7 % |
| Kennen, Heart of the Tempest | 7 | 0 % / 6 % / 5 % | 0 % / 25 % / 10 % | 0 % / 25 % / 5 % |
| Reksai, Void Burrower | 7 | 12 % / 2 % / 6 % | 50 % / 0 % / 18 % | 29 % / 0 % / 6 % |
| Sett, The Boss | 7 | 4 % / 2 % / 8 % | 0 % / 0 % / 8 % | 0 % / 0 % / 5 % |
| Leblanc, Deceiver | 6 | 1 % / 1 % / 6 % | 0 % / 0 % / 1 % | 0 % / 0 % / 2 % |
| Rengar, Pridestalker | 6 | 6 % / 2 % / 8 % | 0 % / 0 % / 1 % | 0 % / 0 % / 5 % |
| Akali, Rogue Assassin | 5 | 6 % / 2 % / 4 % | 0 % / 0 % / 0 % | 0 % / 0 % / 0 % |
| Azir, Emperor of the Sands | 5 | 2 % / 2 % / 5 % | 0 % / 0 % / 3 % | 0 % / 0 % / 10 % |
| Khazix, Voidreaver | 5 | 16 % / 2 % / 6 % | 0 % / 0 % / 0 % | 0 % / 0 % / 0 % |
| Riven, The Exile | 5 | 10 % / 15 % / 6 % | 0 % / 50 % / 34 % | 0 % / 29 % / 12 % |
| Mel, Soul's Reflection | 4 | 6 % / 5 % / 7 % | 0 % / 33 % / 5 % | 0 % / 33 % / 3 % |
| Zed, Master of Shadows | 4 | 2 % / 6 % / 8 % | 0 % / 50 % / 15 % | 0 % / 17 % / 8 % |
| Ahri, Nine-Tailed Fox | 3 | 4 % / 4 % / 6 % | 20 % / 33 % / 21 % | 25 % / 25 % / 10 % |
| Ambessa, Matriarch of War | 3 | 4 % / 2 % / 6 % | 0 % / 0 % / 2 % | 0 % / 0 % / 3 % |
| Draven, Glorious Executioner | 3 | 0 % / 8 % / 9 % | 0 % / 50 % / 15 % | 0 % / 50 % / 15 % |
| Ekko, Boy Who Shattered Time | 3 | 3 % / 8 % / 6 % | 40 % / 100 % / 55 % | 33 % / 17 % / 18 % |
| Ezreal, Prodigal Explorer | 3 | 2 % / 2 % / 6 % | 0 % / 0 % / 2 % | 0 % / 0 % / 5 % |
| Ivern, Green Father | 3 | 10 % / 16 % / 8 % | 0 % / 0 % / 2 % | 0 % / 0 % / 5 % |
| Jarvaniv, Exemplar of Demacia | 3 | 2 % / 1 % / 5 % | 33 % / 33 % / 55 % | 11 % / 11 % / 16 % |
| Jax, Grandmaster at Arms | 3 | 6 % / 6 % / 7 % | 25 % / 100 % / 12 % | 33 % / 33 % / 8 % |
| Jayce, Defender of Tomorrow | 3 | 2 % / 0 % / 4 % | 0 % / 0 % / 8 % | 0 % / 0 % / 10 % |
| Jhin, Virtuoso | 3 | 2 % / 5 % / 5 % | 0 % / 0 % / 2 % | 0 % / 0 % / 2 % |
| Jinx, Loose Cannon | 3 | 8 % / 9 % / 5 % | 25 % / 50 % / 4 % | 20 % / 20 % / 2 % |
| Kai'sa, Daughter of the Void | 3 | 0 % / 2 % / 5 % | 0 % / 0 % / 0 % | 0 % / 0 % / 0 % |
| Ksante, Pride of Nazumah | 3 | 3 % / 2 % / 5 % | 40 % / 50 % / 45 % | 18 % / 9 % / 12 % |
| Leona, Radiant Dawn | 3 | 6 % / 4 % / 6 % | 0 % / 0 % / 4 % | 0 % / 0 % / 3 % |
| Lucian, Purifier | 3 | 7 % / 2 % / 8 % | 0 % / 0 % / 2 % | 0 % / 0 % / 2 % |
| Lux, Lady of Luminosity | 3 | 0 % / 0 % / 6 % | 0 % / 0 % / 0 % | 0 % / 0 % / 0 % |
| Master Yi, Wuju Master | 3 | 3 % / 2 % / 5 % | 0 % / 0 % / 2 % | 0 % / 0 % / 2 % |
| Mordekaiser, Iron Revenant | 3 | 1 % / 2 % / 7 % | 20 % / 50 % / 26 % | 17 % / 17 % / 13 % |
| Orianna, Lady of Clockwork | 3 | 2 % / 2 % / 7 % | 25 % / 50 % / 23 % | 17 % / 17 % / 11 % |
| Ornn, Fire Below the Mountain | 3 | 2 % / 9 % / 7 % | 0 % / 0 % / 5 % | 0 % / 0 % / 5 % |
| Poppy, Keeper of the Hammer | 3 | 3 % / 6 % / 6 % | 0 % / 0 % / 0 % | 0 % / 0 % / 0 % |
| Pyke, Bloodharbor Ripper | 3 | 9 % / 0 % / 5 % | 25 % / 0 % / 20 % | 14 % / 0 % / 4 % |
| Renekton, Butcher of the Sands | 3 | 11 % / 2 % / 5 % | 0 % / 0 % / 2 % | 0 % / 0 % / 2 % |
| Rumble, Mechanized Menace | 3 | 2 % / 10 % / 8 % | 0 % / 0 % / 4 % | 0 % / 0 % / 5 % |
| Seraphine, Starry-Eyed Songstress | 3 | 10 % / 2 % / 5 % | 50 % / 33 % / 19 % | 40 % / 20 % / 13 % |
| Shen, Eye of Twilight | 3 | 10 % / 5 % / 5 % | 0 % / 0 % / 0 % | 0 % / 0 % / 0 % |
| Sivir, Battle Mistress | 3 | 8 % / 7 % / 7 % | 25 % / 33 % / 24 % | 8 % / 8 % / 5 % |
| Teemo, Swift Scout | 3 | 7 % / 7 % / 6 % | 0 % / 33 % / 14 % | 0 % / 14 % / 4 % |
| Viktor, Herald of the Arcane | 3 | 2 % / 2 % / 4 % | 0 % / 0 % / 2 % | 0 % / 0 % / 2 % |
| Vi, Piltover Enforcer | 3 | 0 % / 0 % / 5 % | 0 % / 0 % / 2 % | 0 % / 0 % / 1 % |
| Volibear, Relentless Storm | 3 | 6 % / 15 % / 4 % | 0 % / 100 % / 0 % | 0 % / 17 % / 0 % |
| Yasuo, Unforgiven | 3 | 3 % / 4 % / 6 % | 67 % / 67 % / 22 % | 22 % / 22 % / 5 % |
| Ziggs, Hexplosives Expert | 3 | 12 % / 5 % / 6 % | 50 % / 67 % / 13 % | 29 % / 29 % / 4 % |

## Beispiel-Vorschlag: Vex, Gloomist

Champion: Vex - Apathetic

3× Decree of Discord, 3× Acceptable Losses, 3× Ol' Poro, 3× The Waters' Wage, 3× Orianna - Exquisite, 3× Ziggs - Explosive, 3× Walking Roost, 3× Astral Heron, 2× Monch, 3× Twisted Fate - Gambler, 2× Shadowblade Lurker, 3× Party Favors, 3× Find Your Center, 2× Harpoon Squad
