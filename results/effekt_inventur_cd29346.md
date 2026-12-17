# Effekt-Inventur aller Sets

Commit `cd29346` · 2026-12-17 · 963 spielbare Karten (OGN 265, OGS 20, RAD 141, SFD 197, UNL 193, VEN 147) · neuestes Set **RAD** · 249 Turnierdecks.

Zuordnung per Stichwort auf den Effektteil (Auslöser und Kosten abgetrennt), ein Satz kann mehrere Typen haben. "Nicht verstanden" ist die Zählung des Parsers (`Script.unparsed`) und damit eine **Untergrenze** der Lücke: Laut Rückwärtstest (#49) war von 20 als verstanden gezählten Radiance-Karten nur 1 wirklich korrekt.

Gold-Liste `/mnt/project-files/nachtplan/gold_karten.json`: 60 von 60 Karten gefunden (Liste aus #50, liegt noch nicht im Repo; Namen stehen in der JSON-Ergebnisdatei).

## Priorisierte Reihenfolge für Parser-Runden

Priorität = Mittel aus (Karten mit nicht verstandenem Satz des Typs / alle Karten) und demselben Anteil im neuesten Set (RAD; zählt in "alle" mit, also leicht stärker gewichtet). Turnier-Kopien: alle Karten des Typs, nicht nur die mit Lücke.

| Rang | Effekttyp | Karten (alle) | Anteil alle | Anteil RAD | Turnier-Kopien | nicht verstanden: Karten (davon RAD) | Gold-Karten | Priorität |
|---|---|---|---|---|---|---|---|---|
| 1 | Might ändern/Buff | 210 | 21,8 % | 21,3 % | 2463 | 53 (7) | 10 | 5,2 % |
| 2 | Karte aus anderer Zone spielen | 42 | 4,4 % | 7,8 % | 277 | 26 (10) | 4 | 4,9 % |
| 3 | Ablage/Recyceln/Abwerfen | 103 | 10,7 % | 10,6 % | 794 | 39 (7) | 11 | 4,5 % |
| 4 | Schaden | 123 | 12,8 % | 11,3 % | 831 | 39 (6) | 5 | 4,2 % |
| 5 | Bewegen | 69 | 7,2 % | 7,8 % | 950 | 35 (6) | 5 | 3,9 % |
| 6 | Zielwahl/Wahl | 95 | 9,9 % | 12,8 % | 1059 | 38 (5) | 7 | 3,8 % |
| 7 | Bereit machen | 99 | 10,3 % | 13,5 % | 736 | 27 (6) | 7 | 3,5 % |
| 8 | Kosten/Rabatt | 67 | 7,0 % | 8,5 % | 644 | 33 (5) | 5 | 3,5 % |
| 9 | Verbannen | 27 | 2,8 % | 6,4 % | 182 | 19 (7) | 4 | 3,5 % |
| 10 | Töten/Zerstören | 69 | 7,2 % | 10,6 % | 531 | 24 (6) | 7 | 3,4 % |
| 11 | Keyword vergeben | 66 | 6,9 % | 7,8 % | 378 | 33 (4) | 3 | 3,1 % |
| 12 | Erschöpfen | 85 | 8,8 % | 12,1 % | 717 | 23 (5) | 6 | 3,0 % |
| 13 | Show Off/Flow/Repeat | 11 | 1,1 % | 4,3 % | 293 | 10 (6) | 1 | 2,6 % |
| 14 | Aufdecken/Ansehen/Vorhersagen | 43 | 4,5 % | 7,8 % | 583 | 18 (4) | 5 | 2,4 % |
| 15 | Runen/Energie | 61 | 6,3 % | 7,8 % | 612 | 15 (4) | 11 | 2,2 % |
| 16 | Token erzeugen | 66 | 6,9 % | 9,2 % | 664 | 9 (4) | 5 | 1,9 % |
| 17 | Karten ziehen | 134 | 13,9 % | 16,3 % | 2326 | 15 (3) | 9 | 1,8 % |
| 18 | Auf die Hand zurück | 38 | 4,0 % | 6,4 % | 564 | 11 (3) | 5 | 1,6 % |
| 19 | Punkte/Erobern/Halten | 24 | 2,5 % | 2,1 % | 43 | 17 (2) | 2 | 1,6 % |
| 20 | Zurückrufen (Recall) | 12 | 1,2 % | 0,7 % | 74 | 11 (1) | 1 | 0,9 % |
| 21 | Kampf/Showdown | 21 | 2,2 % | 1,4 % | 80 | 9 (1) | 2 | 0,8 % |
| 22 | Betäuben/Entwaffnen | 24 | 2,5 % | 1,4 % | 296 | 2 (1) | 1 | 0,5 % |
| 23 | Level/XP/Empower | 30 | 3,1 % | 0,0 % | 427 | 8 (0) | 1 | 0,4 % |
| 24 | Kopieren/Tauschen | 6 | 0,6 % | 0,0 % | 127 | 5 (0) | 0 | 0,3 % |
| 25 | Konter | 12 | 1,2 % | 0,7 % | 429 | 0 (0) | 0 | 0,0 % |
| – | Sonstiges | 183 | 19,0 % | 11,3 % | 1681 | 78 (13) | 12 | 8,7 % |

**Nicht abgedeckt:** 183 Karten (19,0 %) haben mindestens einen Satz ohne erkannten Typ, 78 davon mit Lücke. Die Reihenfolge sagt über diesen Teil nichts; er besteht meist aus Regelausnahmen einzelner Karten.

## Beispiele nicht verstandener Sätze (RAD, je Typ bis zu 3)

- **Might ändern/Buff:** Elnuk Herd: When you play me, give another friendly unit +3 Might this turn, then recycle me if I was played from face down · Ephemeral Ward: Your units have +2 Might · High Note: Give a unit –Might this turn equal to the number of exhausted units you control
- **Karte aus anderer Zone spielen:** Akali - Brash: Until your next Ending Phase, you may play that card · Chronobreak: Banish that many units you control, then for each, its owner plays that unit back to the same location or to their base, ignoring its cost · Clocktower Guardian: You may play it, ignoring its Energy cost
- **Ablage/Recyceln/Abwerfen:** Coalesced Energy: At the end of your turn, recycle all your runes, then channel 4 runes exhausted · Elnuk Herd: When you play me, give another friendly unit +3 Might this turn, then recycle me if I was played from face down · Forbidden Technique: When you play a card with Energy cost 7 or more, you may play this from your trash for 1RR
- **Schaden:** Armored Tusker: When I move, you may deal damage equal to my SHIELD to a unit at a battlefield · Improvised Projectile: Deal damage equal to its Energy cost to a unit at a battlefield · Ntofo Strikes: Give a friendly unit SHIELD 2 this turn, then deal damage equal to its SHIELD to an enemy unit
- **Bewegen:** Angler Wyrm: They must move a unit they control to my battlefield · Cataclysm: Move a friendly unit to an occupied enemy battlefield · Gravity Field: Opponents must pay 1R to move one or more units to this battlefield
- **Zielwahl/Wahl:** Angler Wyrm: exhaust: Choose an opponent · Drakehound Packmaster: Choose one and banish it, then play it, ignoring its cost · Improvised Projectile: Choose a friendly gear
- **Bereit machen:** Disposal Expert: I enter ready if you control no other units · Firebrand Raider: When you play me, ready all enemy units · Firebrand Raider: Other units enter ready
- **Kosten/Rabatt:** Bloodscent Swarm: I cost 2 less for each battlefield you've conquered this turn · Dune Devourer: You may kill a friendly unit as an additional cost to play me · Dune Devourer: If you do, I cost 2 less
- **Verbannen:** Akali - Brash: The second time I move each turn, banish the top card of your Main Deck · Chronobreak: Banish that many units you control, then for each, its owner plays that unit back to the same location or to their base, ignoring its cost · Clocktower Guardian: Banish the top card of your Main Deck
- **Töten/Zerstören:** Dockside Lock-Up: When you hold here, kill this to play the banished card, ignoring its cost · Dune Devourer: You may kill a friendly unit as an additional cost to play me · Ephemeral Ward: When you play a unit, kill this
- **Keyword vergeben:** Clanging Sentry: Your Mechs have DISARM · Momentary Companion: When you play me, if it's not your turn, give me TEMPORARY · Ntofo Strikes: Give a friendly unit SHIELD 2 this turn, then deal damage equal to its SHIELD to an enemy unit
- **Erschöpfen:** Coalesced Energy: At the end of your turn, recycle all your runes, then channel 4 runes exhausted · High Note: Give a unit –Might this turn equal to the number of exhausted units you control · Mordekaiser - Twice Slain: Once each turn, if I would die, you may kill a friendly unit to heal me, exhaust me, and recall me instead
