# Abdeckung des Text-Parsers

Anteil der Kartensätze, denen `riftbound/effects.py` einen Effekt oder Auslöser zuordnet. 
Erzeugt von `scripts/parser_coverage.py`. Ziel Stufe 2: Turnierlisten **≥ 90 %**.

## Turnierlisten

- 249 Listen, 479 verschiedene Karten
- **gewichtet nach Kopien: 67.7%** (10422 von 15387 Sätzen)
- jede Karte einmal: 50.6% (359 von 710 Sätzen)

## Je Set (jede Karte einmal, ohne Runen, Schlachtfelder, Legenden)

| Set | Karten | Sätze | verstanden | Abdeckung |
|---|---|---|---|---|
| ogn | 271 | 352 | 171 | 48.6% |
| unl | 196 | 309 | 165 | 53.4% |
| sfd | 196 | 262 | 111 | 42.4% |
| ven | 148 | 242 | 89 | 36.8% |
| rad | 141 | 228 | 101 | 44.3% |
| ogs | 20 | 22 | 13 | 59.1% |
| opp | 5 | 6 | 2 | 33.3% |
| spiritforged | 3 | 5 | 1 | 20.0% |
| origins | 2 | 3 | 0 | 0.0% |
| pr | 1 | 1 | 0 | 0.0% |

## Häufigste nicht verstandene Textmuster (Turnierlisten, gewichtet nach Kopien)

| Kopien | Muster |
|---|---|
| 232 | choose an opponent |
| 142 | choose a friendly unit |
| 133 | i have +n might |
| 132 | choose a battlefield |
| 123 | move me to its location and it to my original location |
| 106 | swap the mights of two units at the same battlefield this turn |
| 105 | [show off] a card |
| 89 | attach it to a unit you control here |
| 84 | when you play your first card each turn, if i'm at a battlefield, your next card costs 2rr less |
| 77 | i have an additional +n might |
| 75 | return this to its owner's hand |
| 73 | repeat this gear's play effect |
| 72 | banish a unit |
| 72 | its owner plays it to the same location, ignoring its cost |
| 69 | kill guardian angel instead |
| 69 | heal me, exhaust me, and recall me |
| 68 | play a spell from your trash with energy cost no more than n, ignoring its energy cost |
| 68 | recycle that spell after you play it |
| 64 | [show off] a gear |
| 63 | empower something here |
| 60 | an additional +n might this turn if it is the only unit you control there |
| 59 | this costs n less |
| 49 | ignore this spell's cost |
| 47 | play a unit from your hand to your base, ignoring its energy cost |
| 46 | choose a non-unit card from it, and recycle that card |
| 45 | i can be empowered up to three times |
| 45 | i have +n might for each time i'm empowered |
| 45 | while i'm empowered three times, i have deflect n and ganking |
| 45 | while i'm mighty, i have deflect, ganking, and shield |
| 43 | spend n xp |
| 42 | its owner channels n rune exhausted |
| 39 | kill a gear |
| 39 | choose a unit |
| 38 | choose a unit you control and another unit you control at a different location |
| 38 | move each to the other's location |
| 37 | move a friendly unit |
| 34 | when any unit takes damage this turn, kill it |
| 33 | while there's a stunned enemy unit here, i have +n might |
| 33 | pay r as an additional cost to play me |
| 32 | optional additional costs you pay cost n or r less |
| 32 | exhaust: return another friendly gear, unit, or hidden card to its owner's hand |
| 32 | kill a friendly unit to give +might equal to its might to another friendly unit this turn |
| 31 | recycle me if i was played from face down |
| 31 | [show off] a card with hidden |
| 31 | friendly units here have ganking |
| 31 | kill a friendly unit or gear as an additional cost to play me |
| 31 | any amount of your damage is enough to kill enemy units |
| 31 | choose up to one enemy unit at each location |
| 31 | deal n to them |
| 30 | choose a player |
| 29 | play a unit from your trash, ignoring its energy cost |
| 28 | r, exhaust: kill this |
| 28 | return me to my owner's hand |
| 28 | give a unit ganking this turn |
| 26 | counter a spell unless its controller pays n |
| 26 | choose a battlefield where you have units |
| 26 | then give enemy units there -n might this turn |
| 24 | i have deflect and ganking |
| 23 | this costs n less if you've played a unit or gear to a battlefield this turn |
| 22 | play me to an open battlefield |
| 22 | i don't deal combat damage unless there's a friendly gear here |
| 21 | when i become empowered, you may choose a unit in your trash with energy cost no more than n and power cost no more than r |
| 21 | play it to your base, ignoring its cost |
| 21 | move it to a battlefield |
| 21 | give it temporary |
| 21 | exhaust: give a unit with the named tag -n might this turn |
| 20 | choose a friendly unit and a spell |
| 20 | counter that spell and give that unit +might equal to that spell's energy cost this turn |
| 18 | banish a friendly unit |
| 18 | this spell's energy cost is reduced by the highest might among units you control |

## Häufigste nicht verstandene Sätze (Turnierlisten)

| Kopien | Satz | Karten |
|---|---|---|
| 222 | Choose an opponent. | Sabotage, Scuttle Crab |
| 132 | choose a battlefield. | Bedeviling Stranger |
| 123 | choose a friendly unit. | Tideturner |
| 123 | Move me to its location and it to my original location | Tideturner |
| 106 | Swap the Mights of two units at the same battlefield this turn | Switcheroo |
| 105 | [Show Off] a card | The Empyrean |
| 89 | attach it to a unit you control here | Edge of Night |
| 84 | When you play your first card each turn, if I'm at a battlefield, your next card costs 2RR less | Astral Heron |
| 75 | return this to its owner's hand | Demacian Standard, The Good Stuff |
| 73 | I have +7 Might | Steel Paws |
| 73 | Repeat this gear's play effect | Sprite Fountain |
| 72 | Banish a unit | Temporal Breach |
| 72 | its owner plays it to the same location, ignoring its cost | Temporal Breach |
| 69 | kill Guardian Angel instead. | Guardian Angel |
| 69 | Heal me, exhaust me, and recall me | Guardian Angel |
| 68 | play a spell from your trash with Energy cost no more than 3, ignoring its Energy cost. | Fizz - Trickster |
| 68 | Recycle that spell after you play it | Fizz - Trickster |
| 64 | [Show Off] a gear | Battle Preparations |
| 63 | empower something here. | Tornado Warrior |
| 62 | I have an additional +2 Might | Brutalizer |
| 60 | an additional +1 Might this turn if it is the only unit you control there | En Garde |
| 53 | this costs 2 less | Find Your Center |
| 49 | ignore this spell's cost | Call to Glory |
| 47 | Play a unit from your hand to your base, ignoring its Energy cost | Rift Herald |
| 46 | Choose a non-unit card from it, and recycle that card | Sabotage |
| 45 | I can be EMPOWERED up to three times | Kayle - Justified |
| 45 | I have +2 Might for each time I'm EMPOWERED | Kayle - Justified |
| 45 | While I'm EMPOWERED three times, I have DEFLECT 3 and GANKING | Kayle - Justified |
| 45 | While I'm MIGHTY, I have DEFLECT, GANKING, and SHIELD | Fiora - Victorious |
| 43 | Spend 1 XP | Shepherd's Heirloom |
| 42 | Its owner channels 1 rune exhausted | Retreat |
| 39 | Choose a unit. | Counter Strike, Dragon Form, Friendship, Ki Barrier, Lacerate, Mirror Image |
| 38 | Choose a unit you control and another unit you control at a different location. | Smoke and Mirrors |
| 38 | move each to the other's location. | Smoke and Mirrors |
| 35 | I have +1 Might | Akali - Deadly Weapon, Gemhand Hunter, Legion Marauder, Punching Poro |
| 34 | When any unit takes damage this turn, kill it | Imperial Decree |
| 33 | While there's a stunned enemy unit here, I have +2 Might | Kennen - Keeper of Balance |
| 33 | pay R as an additional cost to play me | Nami - Headstrong, Pyke - Dockside Butcher |
| 32 | Optional additional costs you pay cost 1 or R less | Ezreal - Prodigy |
| 32 | exhaust: Return another friendly gear, unit, or HIDDEN card to its owner's hand | Pack of Wonders |
| 32 | Kill a friendly unit to give +Might equal to its Might to another friendly unit this turn. | Deathgrip |
| 31 | recycle me if I was played from face down | Elnuk Herd |
| 31 | [Show Off] a card with HIDDEN | Gutter Guardian |
| 31 | Friendly units here have GANKING | Portable Portal |
| 31 | kill a friendly unit or gear as an additional cost to play me | Shimmering Swimmer |
| 31 | Any amount of your damage is enough to kill enemy units | Elder Dragon |
| 31 | choose up to one enemy unit at each location. | Elder Dragon |
| 31 | Deal 1 to them | Elder Dragon |
| 30 | choose a player. | Bewitching Spirit |
| 28 | R, exhaust: Kill this | Treasure Trove |
| 28 | return me to my owner's hand | Blitzcrank - Impassive |
| 28 | give a unit GANKING this turn | Gem Jammer |
| 26 | Kill a gear. | An Offer You Can't Refuse, Detonate |
| 26 | Counter a spell unless its controller pays 2 | Hard Bargain |
| 26 | Choose a battlefield where you have units. | Moonfall |
| 26 | Then give enemy units there -2 Might this turn | Moonfall |
| 25 | I have +2 Might | Escaped Grayback, Mournful Witness |
| 24 | I have DEFLECT and GANKING | Master Yi - Tempered |
| 23 | This costs 2 less if you've played a unit or gear to a battlefield this turn | Hold 'Em |
| 22 | play me to an open battlefield | Miss Fortune - Buccaneer, Ocean Drake, Sneaky Deckhand |
| 22 | I don't deal combat damage unless there's a friendly gear here | Orianna - Exquisite |
| 21 | When I become EMPOWERED, you may choose a unit in your trash with Energy cost no more than 3 and Power cost no more than R. | Tail-Cloaked Matriarch |
| 21 | Play it to your base, ignoring its cost | Tail-Cloaked Matriarch |
| 21 | move it to a battlefield | Showstopper |
| 21 | exhaust: Give a unit with the named tag -2 Might this turn | The List |
| 20 | Choose a friendly unit and a spell. | Riposte |
| 20 | Counter that spell and give that unit +Might equal to that spell's Energy cost this turn | Riposte |
| 19 | Choose a friendly unit. | Alpha Strike, Public Execution, Tactical Retreat |
| 18 | Banish a friendly unit | Portal Rescue, Thrill of the Hunt |
| 18 | This spell's Energy cost is reduced by the highest Might among units you control | Sky Splitter |
