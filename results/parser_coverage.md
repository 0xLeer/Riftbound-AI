# Abdeckung des Text-Parsers

Anteil der Kartensätze, denen `riftbound/effects.py` einen Effekt oder Auslöser zuordnet. 
Erzeugt von `scripts/parser_coverage.py`. Ziel Stufe 2: Turnierlisten **≥ 90 %**.

## Turnierlisten

- 249 Listen, 479 verschiedene Karten
- **gewichtet nach Kopien: 90.7%** (13760 von 15169 Sätzen)
- jede Karte einmal: 74.1% (516 von 696 Sätzen)

## Je Set (jede Karte einmal, ohne Runen, Schlachtfelder, Legenden)

| Set | Karten | Sätze | verstanden | Abdeckung |
|---|---|---|---|---|
| ogn | 271 | 350 | 227 | 64.9% |
| unl | 196 | 306 | 200 | 65.4% |
| sfd | 196 | 259 | 163 | 62.9% |
| ven | 148 | 232 | 151 | 65.1% |
| rad | 141 | 226 | 127 | 56.2% |
| ogs | 20 | 22 | 16 | 72.7% |
| opp | 5 | 6 | 4 | 66.7% |
| spiritforged | 3 | 5 | 1 | 20.0% |
| origins | 2 | 3 | 0 | 0.0% |
| pr | 1 | 1 | 1 | 100.0% |
| **alle** | 983 | 1410 | 890 | **63.1%** |

Für ein neues Set ohne Turnierlisten zählt diese Abdeckung je Karte, nicht die gewichtete.

## Häufigste nicht verstandene Textmuster (Turnierlisten, gewichtet nach Kopien)

| Kopien | Muster |
|---|---|
| 105 | [show off] a card |
| 64 | [show off] a gear |
| 38 | choose a unit you control and another unit you control at a different location |
| 38 | move each to the other's location |
| 32 | optional additional costs you pay cost n or r less |
| 32 | exhaust: return another friendly gear, unit, or hidden card to its owner's hand |
| 31 | recycle me if i was played from face down |
| 31 | [show off] a card with hidden |
| 30 | i enter there |
| 24 | i have deflect and ganking |
| 22 | i don't deal combat damage unless there's a friendly gear here |
| 21 | give it temporary |
| 21 | exhaust: give a unit with the named tag -n might this turn |
| 18 | or when this leaves the board, banish the top card of your main deck |
| 18 | until your next ending phase, you may play that card |
| 18 | 2r, exhaust: kill this |
| 17 | as i'm revealed from your deck, add n |
| 17 | your mechs have vision |
| 16 | friendly units played from anywhere other than a player's hand have accelerate |
| 15 | i have an additional +n might |
| 15 | pay r to ready it |
| 15 | your deathknell effects trigger an additional time |
| 15 | your dragons' energy costs are reduced by n, to a minimum of n |
| 14 | reveal the top card of your main deck |
| 14 | draw it |
| 14 | it becomes a copy of that unit |
| 13 | otherwise, kill it |
| 13 | burn n |
| 13 | when a showdown begins here, you may pay n |
| 13 | 1r: move me and a shadow clone you control to each other's locations |
| 12 | give me temporary |
| 12 | kill a friendly gear |
| 12 | you may play a gear with energy cost no more than n from hand this turn, ignoring its energy cost |
| 12 | choose a spell with energy cost no more than n |
| 12 | pay r |
| 12 | gain control of it and you may make new choices for it |
| 11 | return it to its owner's hand instead of putting it in their trash |
| 10 | channel that many runes plus n exhausted rune instead |
| 10 | return a friendly gear to its owner's hand as an additional cost to play me |
| 10 | i cost n less |

## Häufigste nicht verstandene Sätze (Turnierlisten)

| Kopien | Satz | Karten |
|---|---|---|
| 105 | [Show Off] a card | The Empyrean |
| 64 | [Show Off] a gear | Battle Preparations |
| 38 | Choose a unit you control and another unit you control at a different location. | Smoke and Mirrors |
| 38 | move each to the other's location. | Smoke and Mirrors |
| 32 | Optional additional costs you pay cost 1 or R less | Ezreal - Prodigy |
| 32 | exhaust: Return another friendly gear, unit, or HIDDEN card to its owner's hand | Pack of Wonders |
| 31 | recycle me if I was played from face down | Elnuk Herd |
| 31 | [Show Off] a card with HIDDEN | Gutter Guardian |
| 30 | I enter there | Baron Nashor |
| 24 | I have DEFLECT and GANKING | Master Yi - Tempered |
| 22 | I don't deal combat damage unless there's a friendly gear here | Orianna - Exquisite |
| 21 | exhaust: Give a unit with the named tag -2 Might this turn | The List |
| 18 | or when this leaves the board, banish the top card of your Main Deck. | Runeblade Anvil |
| 18 | Until your next Ending Phase, you may play that card | Runeblade Anvil |
| 18 | 2R, exhaust: Kill this. | Runeblade Anvil |
| 17 | As I'm revealed from your deck, ADD 2 | Undertitan |
| 17 | Your Mechs have VISION | Forecaster |
| 16 | Friendly units played from anywhere other than a player's hand have ACCELERATE | Rek'Sai - Breacher |
| 15 | I have an additional +1 Might | Soul Sword |
| 15 | pay R to ready it | Guards! |
| 15 | Your DEATHKNELL effects trigger an additional time | Karthus - Eternal |
| 15 | Your Dragons' Energy costs are reduced by 2, to a minimum of 1 | Herald of Scales |
| 14 | reveal the top card of your Main Deck. | Diana - Lunari, Raving Witness |
| 14 | It becomes a copy of that unit. | Mirror Image |
| 14 | Give it TEMPORARY | Mirror Image |
| 13 | Otherwise, kill it | Tomb-Raider Barbara |
| 13 | When a showdown begins here, you may pay 1. | Diana - Lunari |
| 13 | draw it | Diana - Lunari |
| 13 | 1R: Move me and a Shadow Clone you control to each other's locations | Zed - Without a Sound |
| 12 | give me TEMPORARY | Momentary Companion |
| 12 | kill a friendly gear. | Jayce - Man of Progress |
| 12 | you may play a gear with Energy cost no more than 7 from hand this turn, ignoring its Energy cost | Jayce - Man of Progress |
| 12 | Choose a spell with Energy cost no more than 4. | Rebuttal |
| 12 | pay R. | Rebuttal |
| 12 | gain control of it and you may make new choices for it. | Rebuttal |
| 11 | Return it to its owner's hand instead of putting it in their trash | Abandon |
| 10 | BURN 2 | Burn Away, Kennen - Storm of Shuriken |
| 10 | channel that many runes plus 1 exhausted rune instead | Seraphic Wyvern |
| 10 | return a friendly gear to its owner's hand as an additional cost to play me. | Skystrike Squadron |
| 10 | I cost 2 less | Skystrike Squadron |
