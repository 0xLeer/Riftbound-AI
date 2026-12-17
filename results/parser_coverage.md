# Abdeckung des Text-Parsers (Nebenwert)

Hauptkennzahl der Stufe 2 ist das Gold-Set (`scripts/gold_set.py`, `results/gold_*.json`). 
Diese Abdeckung zählt seit #50 ehrlich: Teiltreffer, weggelassene Bedingungen, Platzhalter, verworfene 
Wirkungen und Effekte, die die Engine nicht kennt, zählen nicht; Keyword-Zeilen zählen mit. 
Ob die Engine einen Schlüssel kennt, wird nur im Quelltext gesucht; das ist eine Obergrenze. 
Erzeugt von `scripts/parser_coverage.py`.

## Turnierlisten

- 249 Listen, 479 verschiedene Karten
- **ehrlich, gewichtet nach Kopien: 66.5%** (13491 von 20275 Sätzen)
- ehrlich, jede Karte einmal: 54.4% (510 von 938 Sätzen)
- alte Zählung zum Vergleich: gewichtet 91.1%, jede Karte einmal 75.6%

## Je Set (jede Karte einmal, ohne Runen, Schlachtfelder, Legenden)

| Set | Karten | Sätze (ehrlich) | verstanden | Abdeckung ehrlich | alte Zählung |
|---|---|---|---|---|---|
| ogn | 271 | 433 | 219 | 50.6% | 66.9% |
| unl | 196 | 427 | 179 | 41.9% | 65.7% |
| sfd | 196 | 362 | 182 | 50.3% | 64.9% |
| ven | 148 | 272 | 112 | 41.2% | 67.4% |
| rad | 141 | 293 | 111 | 37.9% | 57.5% |
| ogs | 20 | 25 | 18 | 72.0% | 72.7% |
| opp | 5 | 7 | 5 | 71.4% | 66.7% |
| spiritforged | 3 | 5 | 0 | 0.0% | 20.0% |
| origins | 2 | 3 | 0 | 0.0% | 0.0% |
| pr | 1 | 1 | 1 | 100.0% | 100.0% |
| **alle** | 983 | 1828 | 827 | **45.2%** | 64.6% |

Für ein neues Set ohne Turnierlisten zählt diese Abdeckung je Karte, nicht die gewichtete.

## Häufigste nicht verstandene Textmuster (Turnierlisten, gewichtet nach Kopien)

| Kopien | Muster |
|---|---|
| 263 | draw n |
| 232 | they reveal their hand |
| 232 | choose an opponent |
| 229 | gain n xp |
| 176 | you can look at their facedown cards this turn |
| 176 | look at the top n cards of your main deck |
| 167 | they can't move it this turn |
| 163 | recycle the rest |
| 160 | flow |
| 150 | repeat |
| 136 | choose a friendly unit and an enemy unit |
| 132 | you may return an enemy unit there to its owner's hand |
| 132 | choose a battlefield |
| 127 | as you play this, you may pay r as an additional cost |
| 109 | legion |
| 106 | swap the mights of two units at the same battlefield this turn |
| 105 | [show off] a card |
| 105 | predict equal to its power cost |
| 99 | play a gold gear token exhausted |
| 95 | quick-draw |
| 94 | level |
| 87 | when i become exhausted, choose one play a gold gear token exhausted |
| 87 | pay r to draw n |
| 77 | i have an additional +n might |
| 76 | deal n to up to three units at the same location |
| 69 | move an enemy unit at a different location to my battlefield |
| 69 | kill guardian angel instead |
| 68 | when you choose or ready me, give me +n might this turn |
| 64 | hunt |
| 64 | [show off] a gear |
| 64 | ready up to n runes |
| 61 | draw n if your other units have total might n or more |
| 60 | once each turn, when an enemy unit dies while i'm at a battlefield, play a gold gear token exhausted |
| 59 | this costs n less |
| 53 | play a n might bird unit token with deflect to your base |
| 53 | as an additional cost to play this, exhaust a friendly unit |
| 52 | predict |
| 49 | as you play this, you may spend a buff as an additional cost |
| 49 | ignore this spell's cost |
| 45 | banish this |

## Häufigste nicht verstandene Sätze (Turnierlisten)

| Kopien | Satz | Karten |
|---|---|---|
| 255 | draw 1 | Affectionate Poro, Back Off, Catalyst of Aeons, Clockwork Keeper, Hextech Gauntlets, Lonely Poro, Mobilize, Patched Porobot, Shen - Scourge of Shadows |
| 232 | They reveal their hand. | Ashe - Focused, Mindsplitter, Sabotage, Scuttle Crab |
| 222 | Choose an opponent. | Sabotage, Scuttle Crab |
| 176 | You can look at their facedown cards this turn. | Scuttle Crab |
| 176 | Gain 1 XP | Scuttle Crab |
| 167 | They can't move it this turn | Vex - Apathetic |
| 160 | FLOW | Brittle Steel, Death Mark, Dragon Form, Dredge Up, Lacerate, Lightning Rush, Onslaught, Perfect Execution, Public Execution, Shadow Dash, Shuriken Flip, Twilight Shroud, Up from the Deep |
| 156 | Recycle the rest | Command: Attack, Rift Herald, Trifarian Captain |
| 150 | REPEAT | Bellows Breath, Blood Rush, Curtain Call, Danger Zone, Desert's Call, Downstage Dramatics, Existential Dread, Frigid Touch, Hard Bargain, Piercing Light, Rocket Barrage |
| 136 | Choose a friendly unit and an enemy unit. | Challenge, Rampage |
| 132 | you may return an enemy unit there to its owner's hand | Bedeviling Stranger |
| 132 | choose a battlefield. | Bedeviling Stranger |
| 127 | As you play this, you may pay R as an additional cost | Rampage |
| 109 | LEGION | Noxus Hopeful, Undying Legion, Vanguard Captain |
| 108 | look at the top 4 cards of your Main Deck. | Trifarian Captain |
| 106 | Swap the Mights of two units at the same battlefield this turn | Switcheroo |
| 105 | [Show Off] a card | The Empyrean |
| 105 | PREDICT equal to its Power cost | The Empyrean |
| 95 | QUICK-DRAW | Cloth Armor, Long Sword, Protector's Shield, Spinning Axe, Sterak's Gage |
| 94 | LEVEL | Concentrate, Gemhand Hunter, Master Yi - Tempered, Master Yi - Unstoppable, Soul Sword, Wuju Apprentice |
| 87 | When I become exhausted, choose one Play a Gold gear token exhausted. | Reckless Innovator |
| 87 | Pay R to draw 1 | Reckless Innovator |
| 76 | Deal 1 to up to three units at the same location | Bellows Breath |
| 69 | move an enemy unit at a different location to my battlefield | Evelynn - Entrancing |
| 69 | kill Guardian Angel instead. | Guardian Angel |
| 68 | When you choose or ready me, give me +1 Might this turn | Irelia - Fervent |
| 64 | HUNT | Arachnoid Horror, Enthralling Protector, Gemhand Hunter, Herald of Spring, Hunter's Machete, Master Yi - Tempered, Voracious Gromp, Wuju Apprentice |
| 64 | [Show Off] a gear | Battle Preparations |
| 64 | ready up to 2 runes | Battle Preparations |
| 62 | I have an additional +2 Might | Brutalizer |
| 62 | Play a Gold gear token exhausted | Honest Broker, Wages of Pain |
| 61 | draw 1 if your other units have total Might 5 or more | Kinkou Initiate |
| 60 | Once each turn, when an enemy unit dies while I'm at a battlefield, play a Gold gear token exhausted | Pyke - Returned |
| 53 | Play a 1 Might Bird unit token with DEFLECT to your base | Carrion Dredger, Hunting Dog |
| 53 | As an additional cost to play this, exhaust a friendly unit | Ki Burst, Life from Stone |
| 53 | this costs 2 less | Find Your Center |
| 52 | PREDICT | Abandon, Clairvoyance, Consult the Heavens, Diana - Lunari, Eclipse |
| 49 | As you play this, you may spend a buff as an additional cost. | Call to Glory |
| 49 | ignore this spell's cost | Call to Glory |
| 48 | gain 1 XP | Demacian Diplomat, Shepherd's Heirloom |
