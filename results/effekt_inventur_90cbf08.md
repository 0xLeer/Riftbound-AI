# Effekt-Inventur aller Sets

Commit `90cbf08` · 2026-12-17 · 963 spielbare Karten (OGN 265, OGS 20, RAD 141, SFD 197, UNL 193, VEN 147) · neuestes Set **RAD** · 249 Turnierdecks.

Zuordnung per Stichwort, ein Satz kann mehrere Typen haben. "Nicht verstanden" ist die Zählung des Parsers (`Script.unparsed`) und damit eine **Untergrenze** der Lücke: Laut Rückwärtstest (#49) war von 20 als verstanden gezählten Radiance-Karten nur 1 wirklich korrekt.

Gold-Liste `/mnt/project-files/nachtplan/gold_karten.json`: 60 von 60 Karten gefunden.

## Priorisierte Reihenfolge für Parser-Runden

Priorität = Mittel aus (Karten mit nicht verstandenem Satz des Typs / alle Karten) und demselben Anteil im neuesten Set (RAD).

| Rang | Effekttyp | Karten (alle) | Anteil alle | Anteil RAD | Turnier-Kopien | nicht verstanden: Karten (davon RAD) | Gold-Karten | Priorität |
|---|---|---|---|---|---|---|---|---|
| 1 | Might ändern/Buff | 309 | 32,1 % | 29,8 % | 3236 | 75 (8) | 17 | 6,7 % |
| 2 | Bewegen | 103 | 10,7 % | 11,3 % | 1208 | 47 (10) | 6 | 6,0 % |
| 3 | Karte aus anderer Zone spielen | 48 | 5,0 % | 8,5 % | 284 | 29 (11) | 4 | 5,4 % |
| 4 | Erschöpfen | 134 | 13,9 % | 19,9 % | 921 | 40 (9) | 11 | 5,3 % |
| 5 | Ablage/Recyceln/Abwerfen | 114 | 11,8 % | 11,3 % | 803 | 42 (8) | 11 | 5,0 % |
| 6 | Schaden | 129 | 13,4 % | 11,3 % | 885 | 40 (6) | 6 | 4,2 % |
| 7 | Zielwahl/Wahl | 96 | 10,0 % | 12,8 % | 1061 | 38 (5) | 7 | 3,8 % |
| 8 | Bereit machen | 103 | 10,7 % | 13,5 % | 805 | 28 (6) | 7 | 3,6 % |
| 9 | Kosten/Rabatt | 67 | 7,0 % | 8,5 % | 644 | 34 (5) | 5 | 3,5 % |
| 10 | Töten/Zerstören | 76 | 7,9 % | 10,6 % | 552 | 26 (6) | 7 | 3,5 % |
| 11 | Verbannen | 27 | 2,8 % | 6,4 % | 182 | 19 (7) | 4 | 3,5 % |
| 12 | Keyword vergeben | 67 | 7,0 % | 7,8 % | 416 | 34 (4) | 3 | 3,2 % |
| 13 | Kampf/Showdown | 78 | 8,1 % | 6,4 % | 424 | 33 (4) | 5 | 3,1 % |
| 14 | Punkte/Erobern/Halten | 79 | 8,2 % | 9,2 % | 565 | 26 (4) | 8 | 2,8 % |
| 15 | Show Off/Flow/Repeat | 11 | 1,1 % | 4,3 % | 293 | 10 (6) | 1 | 2,6 % |
| 16 | Aufdecken/Ansehen/Vorhersagen | 44 | 4,6 % | 7,8 % | 583 | 18 (4) | 5 | 2,4 % |
| 17 | Runen/Energie | 68 | 7,1 % | 7,8 % | 628 | 17 (4) | 11 | 2,3 % |
| 18 | Token erzeugen | 67 | 7,0 % | 9,2 % | 667 | 10 (4) | 5 | 1,9 % |
| 19 | Karten ziehen | 135 | 14,0 % | 16,3 % | 2347 | 15 (3) | 9 | 1,8 % |
| 20 | Auf die Hand zurück | 38 | 4,0 % | 6,4 % | 564 | 11 (3) | 5 | 1,6 % |
| 21 | Zurückrufen (Recall) | 12 | 1,2 % | 0,7 % | 74 | 11 (1) | 1 | 0,9 % |
| 22 | Level/XP/Empower | 46 | 4,8 % | 0,0 % | 499 | 14 (0) | 3 | 0,7 % |
| 23 | Betäuben/Entwaffnen | 31 | 3,2 % | 2,1 % | 303 | 4 (1) | 1 | 0,6 % |
| 24 | Kopieren/Tauschen | 6 | 0,6 % | 0,0 % | 127 | 5 (0) | 0 | 0,3 % |
| 25 | Konter | 12 | 1,2 % | 0,7 % | 429 | 0 (0) | 0 | 0,0 % |
| – | Sonstiges | 160 | 16,6 % | 9,2 % | 1521 | 66 (11) | 11 | 7,3 % |

## Beispiele nicht verstandener Sätze (RAD, je Typ bis zu 3)

- **Might ändern/Buff:** Elnuk Herd: When you play me, give another friendly unit +3 Might this turn, then recycle me if I was played from face down · Ephemeral Ward: Your units have +2 Might · High Note: Give a unit –Might this turn equal to the number of exhausted units you control
- **Bewegen:** Akali - Brash: The first time I move each turn, ADD 1R · Akali - Brash: The second time I move each turn, banish the top card of your Main Deck · Angler Wyrm: They must move a unit they control to my battlefield
- **Karte aus anderer Zone spielen:** Akali - Brash: Until your next Ending Phase, you may play that card · Chronobreak: Banish that many units you control, then for each, its owner plays that unit back to the same location or to their base, ignoring its cost · Clocktower Guardian: You may play it, ignoring its Energy cost
- **Erschöpfen:** Angler Wyrm: exhaust: Choose an opponent · Coalesced Energy: At the end of your turn, recycle all your runes, then channel 4 runes exhausted · High Note: Give a unit –Might this turn equal to the number of exhausted units you control
- **Ablage/Recyceln/Abwerfen:** Coalesced Energy: At the end of your turn, recycle all your runes, then channel 4 runes exhausted · Ekko - Revolutionary: Discard 1, 1R: Banish me, then play me to your base, ignoring my cost · Elnuk Herd: When you play me, give another friendly unit +3 Might this turn, then recycle me if I was played from face down
- **Schaden:** Armored Tusker: When I move, you may deal damage equal to my SHIELD to a unit at a battlefield · Improvised Projectile: Deal damage equal to its Energy cost to a unit at a battlefield · Ntofo Strikes: Give a friendly unit SHIELD 2 this turn, then deal damage equal to its SHIELD to an enemy unit
- **Zielwahl/Wahl:** Angler Wyrm: exhaust: Choose an opponent · Drakehound Packmaster: Choose one and banish it, then play it, ignoring its cost · Improvised Projectile: Choose a friendly gear
- **Bereit machen:** Disposal Expert: I enter ready if you control no other units · Firebrand Raider: When you play me, ready all enemy units · Firebrand Raider: Other units enter ready
- **Kosten/Rabatt:** Bloodscent Swarm: I cost 2 less for each battlefield you've conquered this turn · Dune Devourer: You may kill a friendly unit as an additional cost to play me · Dune Devourer: If you do, I cost 2 less
- **Töten/Zerstören:** Dockside Lock-Up: When you hold here, kill this to play the banished card, ignoring its cost · Dune Devourer: You may kill a friendly unit as an additional cost to play me · Ephemeral Ward: When you play a unit, kill this
- **Verbannen:** Akali - Brash: The second time I move each turn, banish the top card of your Main Deck · Chronobreak: Banish that many units you control, then for each, its owner plays that unit back to the same location or to their base, ignoring its cost · Clocktower Guardian: Banish the top card of your Main Deck
- **Keyword vergeben:** Clanging Sentry: Your Mechs have DISARM · Momentary Companion: When you play me, if it's not your turn, give me TEMPORARY · Ntofo Strikes: Give a friendly unit SHIELD 2 this turn, then deal damage equal to its SHIELD to an enemy unit
