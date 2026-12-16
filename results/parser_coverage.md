# Abdeckung des Text-Parsers

Anteil der Kartensätze, denen `riftbound/effects.py` einen Effekt oder Auslöser zuordnet. 
Erzeugt von `scripts/parser_coverage.py`. Ziel Stufe 2: Turnierlisten **≥ 90 %**.

## Turnierlisten

- 249 Listen, 479 verschiedene Karten
- **gewichtet nach Kopien: 80.6%** (12332 von 15309 Sätzen)
- jede Karte einmal: 63.9% (450 von 704 Sätzen)

## Je Set (jede Karte einmal, ohne Runen, Schlachtfelder, Legenden)

| Set | Karten | Sätze | verstanden | Abdeckung |
|---|---|---|---|---|
| ogn | 271 | 351 | 200 | 57.0% |
| unl | 196 | 307 | 190 | 61.9% |
| sfd | 196 | 262 | 141 | 53.8% |
| ven | 148 | 240 | 122 | 50.8% |
| rad | 141 | 227 | 114 | 50.2% |
| ogs | 20 | 22 | 15 | 68.2% |
| opp | 5 | 6 | 3 | 50.0% |
| spiritforged | 3 | 5 | 1 | 20.0% |
| origins | 2 | 3 | 0 | 0.0% |
| pr | 1 | 1 | 1 | 100.0% |

## Häufigste nicht verstandene Textmuster (Turnierlisten, gewichtet nach Kopien)

| Kopien | Muster |
|---|---|
| 141 | choose a friendly unit |
| 123 | move me to its location and it to my original location |
| 106 | swap the mights of two units at the same battlefield this turn |
| 105 | [show off] a card |
| 84 | when you play your first card each turn, if i'm at a battlefield, your next card costs 2rr less |
| 77 | i have an additional +n might |
| 75 | return this to its owner's hand |
| 73 | repeat this gear's play effect |
| 72 | banish a unit |
| 72 | its owner plays it to the same location, ignoring its cost |
| 64 | [show off] a gear |
| 63 | empower something here |
| 49 | ignore this spell's cost |
| 45 | while i'm empowered three times, i have deflect n and ganking |
| 38 | choose a unit you control and another unit you control at a different location |
| 38 | move each to the other's location |
| 37 | move a friendly unit |
| 37 | i have +n might |
| 34 | when any unit takes damage this turn, kill it |
| 32 | optional additional costs you pay cost n or r less |
| 32 | exhaust: return another friendly gear, unit, or hidden card to its owner's hand |
| 32 | kill a friendly unit to give +might equal to its might to another friendly unit this turn |
| 31 | recycle me if i was played from face down |
| 31 | [show off] a card with hidden |
| 31 | friendly units here have ganking |
| 31 | kill a friendly unit or gear as an additional cost to play me |
| 31 | any amount of your damage is enough to kill enemy units |
| 31 | choose a unit |
| 30 | i enter there |
| 28 | r, exhaust: kill this |
| 24 | i have deflect and ganking |
| 23 | this costs n less if you've played a unit or gear to a battlefield this turn |
| 22 | play me to an open battlefield |
| 22 | i don't deal combat damage unless there's a friendly gear here |
| 21 | when i become empowered, you may choose a unit in your trash with energy cost no more than n and power cost no more than r |
| 21 | play it to your base, ignoring its cost |
| 21 | move it to a battlefield |
| 21 | give it temporary |
| 21 | exhaust: give a unit with the named tag -n might this turn |
| 18 | banish a friendly unit |

## Häufigste nicht verstandene Sätze (Turnierlisten)

| Kopien | Satz | Karten |
|---|---|---|
| 123 | choose a friendly unit. | Tideturner |
| 123 | Move me to its location and it to my original location | Tideturner |
| 106 | Swap the Mights of two units at the same battlefield this turn | Switcheroo |
| 105 | [Show Off] a card | The Empyrean |
| 84 | When you play your first card each turn, if I'm at a battlefield, your next card costs 2RR less | Astral Heron |
| 75 | return this to its owner's hand | Demacian Standard, The Good Stuff |
| 73 | Repeat this gear's play effect | Sprite Fountain |
| 72 | Banish a unit | Temporal Breach |
| 72 | its owner plays it to the same location, ignoring its cost | Temporal Breach |
| 64 | [Show Off] a gear | Battle Preparations |
| 63 | empower something here. | Tornado Warrior |
| 62 | I have an additional +2 Might | Brutalizer |
| 49 | ignore this spell's cost | Call to Glory |
| 45 | While I'm EMPOWERED three times, I have DEFLECT 3 and GANKING | Kayle - Justified |
| 38 | Choose a unit you control and another unit you control at a different location. | Smoke and Mirrors |
| 38 | move each to the other's location. | Smoke and Mirrors |
| 34 | When any unit takes damage this turn, kill it | Imperial Decree |
| 32 | Optional additional costs you pay cost 1 or R less | Ezreal - Prodigy |
| 32 | exhaust: Return another friendly gear, unit, or HIDDEN card to its owner's hand | Pack of Wonders |
| 32 | Kill a friendly unit to give +Might equal to its Might to another friendly unit this turn. | Deathgrip |
| 31 | recycle me if I was played from face down | Elnuk Herd |
| 31 | [Show Off] a card with HIDDEN | Gutter Guardian |
| 31 | Friendly units here have GANKING | Portable Portal |
| 31 | kill a friendly unit or gear as an additional cost to play me | Shimmering Swimmer |
| 31 | Any amount of your damage is enough to kill enemy units | Elder Dragon |
| 31 | Choose a unit. | Counter Strike, Dragon Form, Ki Barrier, Mirror Image |
| 30 | I enter there | Baron Nashor |
| 28 | R, exhaust: Kill this | Treasure Trove |
| 25 | I have +2 Might | Escaped Grayback, Mournful Witness |
| 24 | I have DEFLECT and GANKING | Master Yi - Tempered |
| 23 | This costs 2 less if you've played a unit or gear to a battlefield this turn | Hold 'Em |
| 22 | play me to an open battlefield | Miss Fortune - Buccaneer, Ocean Drake, Sneaky Deckhand |
| 22 | I don't deal combat damage unless there's a friendly gear here | Orianna - Exquisite |
| 21 | When I become EMPOWERED, you may choose a unit in your trash with Energy cost no more than 3 and Power cost no more than R. | Tail-Cloaked Matriarch |
| 21 | Play it to your base, ignoring its cost | Tail-Cloaked Matriarch |
| 21 | move it to a battlefield | Showstopper |
| 21 | exhaust: Give a unit with the named tag -2 Might this turn | The List |
| 18 | Choose a friendly unit. | Alpha Strike, Tactical Retreat |
| 18 | Banish a friendly unit | Portal Rescue, Thrill of the Hunt |
| 18 | or when this leaves the board, banish the top card of your Main Deck. | Runeblade Anvil |
