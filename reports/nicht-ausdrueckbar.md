# Nicht ausdrückbare Kartentexte (#86)

Was das Effekt-Schema (`data/effekte/schema.json`) oder die Engine noch nicht ausdrücken kann, je Karte mit
Regelstelle aus `docs/regeln/`. Das ist die Liste fehlender Engine-Bausteine. Erzeugt von
`python scripts/effekte_pruefen.py --bericht` aus `data/effekte/<set>.json`, nicht von Hand ändern.

## Fehlende Bausteine nach Häufigkeit

| Baustein | Karten |
|---|---|
| Bomb-Token (187.12) | 6 |
| Show Off (832) | 6 |
| Modus wählen: Choose one/two (191.3.b) | 5 |
| Verbannen und später spielen (428) | 4 |
| Predict (437) | 3 |
| Neuer Auslöser: Karte mit Kosten ab 7 gespielt; aus dem Abfall spielen | 2 |
| Zusatzkosten (204.2): eigene Einheit erschöpfen (fehlt, Karte wird ohne sie gespielt) | 2 |
| Fähigkeit mit Kosten: eigene Einheit erschöpfen | 2 |
| Modus wählen: Choose one/two (191.3.b); Auslöser: erschöpft werden | 2 |
| Neuer Auslöser: erschöpft werden | 2 |
| Zusatzkosten (204.2): eigene Einheit auf die Hand (fehlt, Karte wird ohne sie gespielt) | 2 |
| Variabler Wert: SHIELD-Wert | 2 |
| Ziel 'another' (Quelle selbst ausschließen) | 2 |
| Mehrere verschiedene Ziele (damage mit count kann dieselbe Einheit zweimal treffen) | 1 |
| Variabler Wert: Keyword-Wert = Might | 1 |
| Bedingung im Effekt: in diesem Zug gestorben | 1 |
| Token an ein gewähltes Schlachtfeld spielen | 1 |
| Fähigkeit ohne Wirkung außer Verlassen (hängt am Baustein oben) | 1 |
| Neuer Auslöser: n-tes Bewegen im Zug; Ressourcen hinzufügen | 1 |
| Zugende-Auslöser; Runen recyceln | 1 |
| Zusatzkosten (204.2): eigene Einheit/Ausrüstung töten als Kosten im Effekt | 1 |
| DEATHKNELL zusätzlich auslösen | 1 |
| Gegnerische Deckkarte spielen | 1 |
| Gegnerische Einheiten bereit machen | 1 |
| Dauereffekt: alle Einheiten kommen bereit | 1 |
| Dauereffekt: Awaken-Phase ändern | 1 |
| Ersatzeffekt beim Sterben (Einheit) | 1 |
| Fähigkeit mit Abwerf-Kosten; mich selbst neu spielen | 1 |
| Bonus Damage | 1 |
| Neuer Auslöser: Kampf gewonnen (Ausrüstung) | 1 |
| Bedingung im Effekt: schon gebufft | 1 |
| Neuer Auslöser: Karte mit Kosten ab 7 gespielt | 1 |
| Eigene Einheit in die Basis bewegen | 1 |
| Bewegungsverbot bis Zugende | 1 |
| Neuer Auslöser: gegnerische Einheit stirbt | 1 |
| Keyword an eigene Ausrüstung vergeben | 1 |
| Neuer Auslöser: Might einer gegnerischen Einheit gesenkt | 1 |
| Might-Aura von Ausrüstung | 1 |
| Neuer Auslöser: eigene Einheit gespielt | 1 |
| Legende bereit machen | 1 |
| Fähigkeit an Legende vergeben | 1 |
| Bedingung im Effekt: eigene Ausrüstung hier (Kampfschaden) | 1 |
| Gegnerische Einheit von überall bewegen (pull holt nur aus der Basis) | 1 |
| Variabler Wert: SHIELD verdoppeln | 1 |
| Variabler Wert: Anzahl erschöpfter Einheiten | 1 |
| Zugende-Auslöser | 1 |
| Predict (437); Auslöser: erschöpft werden | 1 |
| DISARM an Stamm vergeben | 1 |
| Variabler Wert: Energiekosten einer Ausrüstung | 1 |
| Neuer Auslöser: Karte gespielt; Variabler Wert | 1 |
| Bewegungskosten für Gegner | 1 |
| Zaubern Tempo REACTION geben | 1 |
| Raten und Aufdecken | 1 |
| Neuer Auslöser: drei Einheiten gleichzeitig erschöpft | 1 |
| Zusatzkosten (204.2): eigene Ausrüstung auf die Hand; Variabler Wert | 1 |
| Kostensenkung für andere Karten (einmal je Zug) | 1 |
| Neuer Auslöser: Karte gespielt | 1 |
| Neuer Auslöser: Karten gezogen bei voller Hand | 1 |
| Bedingung im Effekt: DEPLOY-Ausrüstung am Schlachtfeld (Might) | 1 |
| Aufdecken mit Bedingung | 1 |
| Zusatzkosten (204.2): eigene Ausrüstung auf die Hand | 1 |
| Ressourcen hinzufügen als Effekt | 1 |
| Kostensenkung je erobertem Schlachtfeld | 1 |
| Bedingung im Effekt: verdeckt gespielt; mich recyceln | 1 |
| Zauberverbot für Gegner | 1 |
| Eigene Einheit an ein besetztes gegnerisches Schlachtfeld bewegen | 1 |
| Zusatzkosten (204.2): Power im Effekt zahlen | 1 |
| Neuer Auslöser: stärkste Einheit gespielt | 1 |
| Neuer Auslöser: Karte verdeckt gespielt | 1 |
| Tempo an Ausrüstung vergeben | 1 |
| Bedingung im Effekt: DEPLOY-Ausrüstung hier | 1 |
| Ersatzeffekt beim Channeln | 1 |
| Bedingung im Effekt: keine anderen eigenen Einheiten | 1 |
| Bedingung im Effekt: nicht dein Zug; TEMPORARY geben | 1 |
| Bedingung im Effekt: in diesem Zug bewegt; gegnerische Einheit bewegen | 1 |
| Bedingung im Effekt: verdeckt im eigenen Zug gespielt | 1 |
| Bedingung im Effekt: Anzahl Einheiten am Schlachtfeld | 1 |
| Zusätzliche verdeckte Karte | 1 |
| Bedingung im Effekt: verdeckte Karte hier | 1 |
| Auslöser Beginn-Phase; Aufdecken mit Vergleich | 1 |
| Zusatzkosten (204.2): eigene Ausrüstung töten im Effekt | 1 |
| Gegner bewegt eigene Einheit (pull holt nur aus der Basis) | 1 |
| Neuer Auslöser: eigene Einheit erschöpft | 1 |
| Einheit zurück und kleinere kostenlos spielen | 1 |
| Zusatzkosten (204.2): Energie im Effekt zahlen | 1 |
| Kostensenkung je erschöpfter Einheit | 1 |
| Ziel Einheit oder Ausrüstung wählen | 1 |
| Burn (441) | 1 |
| Zusatzkosten (204.2): eigene Einheit töten für Rabatt | 1 |
| Deck oben durchsuchen | 1 |
| Neuer Auslöser: eigene Ausrüstung stirbt | 1 |
| Neuer Auslöser: eigene Einheit stirbt | 1 |
| Ersatzeffekt für Token | 1 |
| Eigene Einheit an mein Schlachtfeld bewegen | 1 |
| Kostenlos aus dem Abfall spielen: reanimate zahlt die Power, nimmt keine Ausrüstung, prüft die Power-Grenze nicht | 1 |
| Zusatzkosten (204.2): Abwerfen als Kosten im Effekt | 1 |
| Zusatzkosten (204.2): beliebig viel Power; Variabler Wert | 1 |
| Verknüpfte Ziele über mehrere Effekte (fight wählt neu) | 1 |
| Equip-Kosten (Engine legt ohne Kosten an) | 1 |
| Wirkung auf die nächste gespielte Einheit | 1 |
| Optionale Wirkung (Bot-Entscheidung fehlt) | 1 |
| Zusätzliche Legende | 1 |

## Set RAD

163 Karten, davon 28 ohne Lücke übersetzt, 22 in eigenem Code (Legenden, Schlachtfelder).

| Karte | Satz | Regel | Baustein |
|---|---|---|---|
| Amateur Demolitionist | When you play me, play a Bomb gear token to a battlefield. | 187.12 | Bomb-Token (187.12) |
| Bilgewater Tracker | each of up to 2 units | 191.3 | Mehrere verschiedene Ziele (damage mit count kann dieselbe Einheit zweimal treffen) |
| Brawl | Give a unit ASSAULT this turn equal to its Might. | 807.2 | Variabler Wert: Keyword-Wert = Might |
| Lingering Animus | I enter ready if a friendly unit or gear died this turn. | 143.4 | Bedingung im Effekt: in diesem Zug gestorben |
| Rally for War | Choose an occupied enemy battlefield. Play three 1 Might Recruit unit tokens there. | 440.2 | Token an ein gewähltes Schlachtfeld spielen |
| Forbidden Technique | When you play a card with Energy cost 7 or more, you may play this from your trash for 1RR. Banish this. | 383.1 | Neuer Auslöser: Karte mit Kosten ab 7 gespielt; aus dem Abfall spielen |
| Incorrigible Construct | [Show Off] a Mech. I enter ready if you showed off. | 832.1 | Show Off (832) |
| Runeblade Anvil | When you play this or when this leaves the board, banish the top card of your Main Deck. Until your next Ending Phase, you may play that card. | 428.1 | Verbannen und später spielen (428) |
| Runeblade Anvil | 2R, exhaust: Kill this. | 151.1 | Fähigkeit ohne Wirkung außer Verlassen (hängt am Baustein oben) |
| Lost to the Sands | Choose one - Deal 4 to a unit at a battlefield. Kill a gear. | 191.3.b | Modus wählen: Choose one/two (191.3.b) |
| Akali - Brash | The first time I move each turn, ADD 1R. | 383.3.e | Neuer Auslöser: n-tes Bewegen im Zug; Ressourcen hinzufügen |
| Akali - Brash | The second time I move each turn, banish the top card of your Main Deck. Until your next Ending Phase, you may play that card. | 428.1 | Verbannen und später spielen (428) |
| Coalesced Energy | At the end of your turn, recycle all your runes, then channel 4 runes exhausted. | 317.1.a | Zugende-Auslöser; Runen recyceln |
| Detonation Amplifier | When you play this, you may kill another friendly unit or gear to draw 1. | 204.2 | Zusatzkosten (204.2): eigene Einheit/Ausrüstung töten als Kosten im Effekt |
| Detonation Amplifier | Friendly DEATHKNELL effects here trigger an additional time. | 808.1 | DEATHKNELL zusätzlich auslösen |
| Drakehound Packmaster | When you play me, reveal the top card of each opponent's Main Deck. Choose one and banish it, then play it, ignoring its cost. Recycle the rest. | 428.1 | Gegnerische Deckkarte spielen |
| Firebrand Raider | When you play me, ready all enemy units. | 416.1 | Gegnerische Einheiten bereit machen |
| Firebrand Raider | Other units enter ready. | 143.4 | Dauereffekt: alle Einheiten kommen bereit |
| Firebrand Raider | Units don't ready during the Awaken Phase. | 315.1 | Dauereffekt: Awaken-Phase ändern |
| Mordekaiser - Twice Slain | Once each turn, if I would die, you may kill a friendly unit to heal me, exhaust me, and recall me instead. | 369 | Ersatzeffekt beim Sterben (Einheit) |
| Ekko - Revolutionary | Discard 1, 1R: Banish me, then play me to your base, ignoring my cost. | 145.1 | Fähigkeit mit Abwerf-Kosten; mich selbst neu spielen |
| Ziggs - Short-Fused | When you play me, play a Bomb gear token to a battlefield. | 187.12 | Bomb-Token (187.12) |
| Ziggs - Short-Fused | Abilities of friendly gear deal 1 Bonus Damage. | 418.5 | Bonus Damage |
| Blossoming Dreamroot | When you win a combat here, draw 1. | 383.4 | Neuer Auslöser: Kampf gewonnen (Ausrüstung) |
| Consult the Heavens | PREDICT. | 437.1 | Predict (437) |
| Iridescent Avian | If it's already buffed, give it +2 Might this turn instead. | 427.1 | Bedingung im Effekt: schon gebufft |
| Ki Burst | As an additional cost to play this, exhaust a friendly unit. | 204.2 | Zusatzkosten (204.2): eigene Einheit erschöpfen (fehlt, Karte wird ohne sie gespielt) |
| Life from Stone | As an additional cost to play this, exhaust a friendly unit. | 204.2 | Zusatzkosten (204.2): eigene Einheit erschöpfen (fehlt, Karte wird ohne sie gespielt) |
| Sanctum Conservator | When you play a card with Energy cost 7 or more, ready me. | 383.1 | Neuer Auslöser: Karte mit Kosten ab 7 gespielt |
| Stoic Ferryman | When you play me to a battlefield, you may move another unit you control here to your base. | 421.1 | Eigene Einheit in die Basis bewegen |
| Battle Preparations | [Show Off] a gear. If you showed off, ready up to 2 runes. | 832.1 | Show Off (832) |
| Command: Attack | Choose one - Move a friendly gear with DEPLOY to a battlefield. Look at the top 5 cards of your Main Deck. You may reveal a gear from among them and draw it. Recycle the rest. | 191.3.b | Modus wählen: Choose one/two (191.3.b) |
| Hunker Down | It can't move this turn. | 421.1 | Bewegungsverbot bis Zugende |
| Invigorating Bloom | Exhaust a friendly MIGHTY unit, exhaust: Draw 1. | 151.1 | Fähigkeit mit Kosten: eigene Einheit erschöpfen |
| Storm Raptor | When a stunned enemy unit here dies, draw 1. | 383.1 | Neuer Auslöser: gegnerische Einheit stirbt |
| Watchful Curator | Your gear have DEFLECT. | 809.1 | Keyword an eigene Ausrüstung vergeben |
| Ahri - Confident | When you reduce the Might of an enemy unit here by 1 or more, give me +1 Might this turn. | 383.1 | Neuer Auslöser: Might einer gegnerischen Einheit gesenkt |
| Ephemeral Ward | Your units have +2 Might. | 147 | Might-Aura von Ausrüstung |
| Ephemeral Ward | When you play a unit, kill this. | 383.1 | Neuer Auslöser: eigene Einheit gespielt |
| Heartening Soul | When you play me, ready a friendly legend. | 416.1 | Legende bereit machen |
| Heartening Soul | Friendly legends have "exhaust: Give a unit +3 Might this turn." | 107.4 | Fähigkeit an Legende vergeben |
| Orianna - Exquisite | I don't deal combat damage unless there's a friendly gear here. | 467.2 | Bedingung im Effekt: eigene Ausrüstung hier (Kampfschaden) |
| Riven - Broken Blade | When I become exhausted, choose one that hasn't been chosen this turn - BUFF me. Spend my buff to STUN an enemy unit. Spend my buff to ready me. | 191.3.b | Modus wählen: Choose one/two (191.3.b); Auslöser: erschöpft werden |
| Hunting Blind | you may move an enemy unit to this battlefield | 421.1 | Gegnerische Einheit von überall bewegen (pull holt nur aus der Basis) |
| K'Sante - Dauntless | When I attack or defend, double the SHIELD of a unit you control here this turn. | 814.2 | Variabler Wert: SHIELD verdoppeln |
| Resplendent Rostrum | When I become exhausted, give a friendly unit +3 Might this turn. | 383.1 | Neuer Auslöser: erschöpft werden |
| High Note | Give a unit -Might this turn equal to the number of exhausted units you control. | 143.2 | Variabler Wert: Anzahl erschöpfter Einheiten |
| Mysterious Chronomancer | When you play me, PREDICT 2. | 437.1 | Predict (437) |
| Parallel Convergence | As an additional cost to play this, return a friendly unit to its owner's hand. | 204.2 | Zusatzkosten (204.2): eigene Einheit auf die Hand (fehlt, Karte wird ohne sie gespielt) |
| Resource Extractor | At the end of your turn, if you control this battlefield, play a Gold gear token exhausted. | 317.1.a | Zugende-Auslöser |
| Strigian Oracle | When I become exhausted, PREDICT. | 437.1 | Predict (437); Auslöser: erschöpft werden |
| Clanging Sentry | Your Mechs have DISARM. | 831.1 | DISARM an Stamm vergeben |
| Improvised Projectile | Choose a friendly gear. Deal damage equal to its Energy cost to a unit at a battlefield. | 418.1 | Variabler Wert: Energiekosten einer Ausrüstung |
| Piltovan Guidebot | When you play a card, you may have my base Might become equal to that card's Energy cost this turn. | 383.1 | Neuer Auslöser: Karte gespielt; Variabler Wert |
| The Empyrean | [Show Off] a card. When you play me, if you showed off a card, PREDICT equal to its Power cost, then draw 2. | 832.1 | Show Off (832) |
| Ekko - Ingenious | As an additional cost to play me, return a friendly unit to its owner's hand. | 204.2 | Zusatzkosten (204.2): eigene Einheit auf die Hand (fehlt, Karte wird ohne sie gespielt) |
| Gravity Field | Opponents must pay 1R to move one or more units to this battlefield. | 421.1 | Bewegungskosten für Gegner |
| Kai'Sa - Rebel | While I'm in a showdown, your spells have REACTION. | 155 | Zaubern Tempo REACTION geben |
| Scrutinizing Scope | 1, exhaust: Choose an opponent. They guess a card type. Reveal the top card of your Main Deck. If it has that type, recycle it. Otherwise, draw it. | 425.1 | Raten und Aufdecken |
| Seraphine - Inspiring | Once each turn, when you exhaust three or more friendly units at the same time, you may draw 1. | 383.3.e | Neuer Auslöser: drei Einheiten gleichzeitig erschöpft |
| Spirit of the Forge | You may return a friendly gear to its owner's hand as an additional cost to play me. When you play me, if you paid the additional cost, ready me and give me +Might this turn equal to the Energy cost of the gear you returned. | 204.2 | Zusatzkosten (204.2): eigene Ausrüstung auf die Hand; Variabler Wert |
| Clocktower Guardian | When you play me or when I hold, PREDICT 3. | 437.1 | Predict (437) |
| Clocktower Guardian | DEATHKNELL - Banish the top card of your Main Deck. You may play it, ignoring its Energy cost. | 428.1 | Verbannen und später spielen (428) |
| Orianna - Mechanical Marvel | Once each turn, while I'm at a battlefield, you may pay 1R less to play a gear. | 356.4 | Kostensenkung für andere Karten (einmal je Zug) |
| Zero Point Inflection | When you play a card, draw 2. | 383.1 | Neuer Auslöser: Karte gespielt |
| Zero Point Inflection | When you draw 1 or more cards with 9 or more other cards in your hand, discard your hand, kill this, and choose an opponent. They score 1 point. | 383.1 | Neuer Auslöser: Karten gezogen bei voller Hand |
| Overloaded Traveler | While there's a friendly gear with DEPLOY at my battlefield, I have +1 Might. | 143.2 | Bedingung im Effekt: DEPLOY-Ausrüstung am Schlachtfeld (Might) |
| Raving Witness | When I move, reveal the top card of your Main Deck. If it's MIGHTY, draw it. Otherwise, recycle it. | 425.1 | Aufdecken mit Bedingung |
| Skystrike Squadron | You may return a friendly gear to its owner's hand as an additional cost to play me. If you do, I cost 2 less. | 204.2 | Zusatzkosten (204.2): eigene Ausrüstung auf die Hand |
| Sneaky Zeebles | When I conquer, ADD R. | 163 | Ressourcen hinzufügen als Effekt |
| Armored Tusker | When I move, you may deal damage equal to my SHIELD to a unit at a battlefield. | 814.2 | Variabler Wert: SHIELD-Wert |
| Bloodscent Swarm | I cost 2 less for each battlefield you've conquered this turn. | 356.4 | Kostensenkung je erobertem Schlachtfeld |
| Elnuk Herd | then recycle me if I was played from face down. | 811.1 | Bedingung im Effekt: verdeckt gespielt; mich recyceln |
| Elnuk Herd | another friendly unit | 191.3 | Ziel 'another' (Quelle selbst ausschließen) |
| Primordial Roar | [Show Off] a unit. If you showed off a unit, deal damage equal to that unit's Might to a unit. | 832.1 | Show Off (832) |
| Cataclysm | Opponents can't play spells this turn. | 155 | Zauberverbot für Gegner |
| Cataclysm | Move a friendly unit to an occupied enemy battlefield. | 421.1 | Eigene Einheit an ein besetztes gegnerisches Schlachtfeld bewegen |
| Portable Portal | When you play this, you may pay R to ready a unit here. | 204.2 | Zusatzkosten (204.2): Power im Effekt zahlen |
| Titanic Shrine | When you play a unit with Might greater than each other unit on the board, exhaust me to draw 1. | 383.1 | Neuer Auslöser: stärkste Einheit gespielt |
| Evelynn - Consuming | When you play a card from face down, ready me and give me +1 Might this turn. | 383.1 | Neuer Auslöser: Karte verdeckt gespielt |
| Jarvan IV - Martial Paragon | Your gear with DEPLOY have ACTION. | 830.1 | Tempo an Ausrüstung vergeben |
| Jarvan IV - Martial Paragon | When I conquer, if there is a friendly gear with DEPLOY here, channel 1 rune exhausted. | 383.4.c | Bedingung im Effekt: DEPLOY-Ausrüstung hier |
| Seraphic Wyvern | If you would channel runes, channel that many runes plus 1 exhausted rune instead. | 369 | Ersatzeffekt beim Channeln |
| Disposal Expert | I enter ready if you control no other units. | 143.4 | Bedingung im Effekt: keine anderen eigenen Einheiten |
| Explosimian | When I hold, play three Bomb gear tokens to a single battlefield. | 187.12 | Bomb-Token (187.12) |
| Momentary Companion | When you play me, if it's not your turn, give me TEMPORARY. | 816.1 | Bedingung im Effekt: nicht dein Zug; TEMPORARY geben |
| Satchel Charge | then play a Bomb gear token to a battlefield. | 187.12 | Bomb-Token (187.12) |
| Siren's Song | Move an enemy unit that moved this turn. | 421.1 | Bedingung im Effekt: in diesem Zug bewegt; gegnerische Einheit bewegen |
| The Waters' Wage | If it's your turn and you played this from face down, play three ready Gold gear tokens instead. | 811.1 | Bedingung im Effekt: verdeckt im eigenen Zug gespielt |
| Demon Shade | Choose a friendly unit, then choose one - Move it to an open battlefield. Give it GANKING this turn if there are no open battlefields. | 191.3.b | Modus wählen: Choose one/two (191.3.b) |
| Gutter Guardian | [Show Off] a card with HIDDEN. When you play me, if you showed off, ADD R. | 832.1 | Show Off (832) |
| Reckless Innovator | When I become exhausted, choose one - Play a Gold gear token exhausted. Pay R to draw 1. | 191.3.b | Modus wählen: Choose one/two (191.3.b); Auslöser: erschöpft werden |
| Bedeviling Stranger | When you play me, choose a battlefield. If there are 4 or more units there, you may return an enemy unit there to its owner's hand. | 170.11 | Bedingung im Effekt: Anzahl Einheiten am Schlachtfeld |
| Bushwhack Trap | While you or an ally control this battlefield, that player may hide an additional card here. | 107.3.b | Zusätzliche verdeckte Karte |
| Evelynn - In Control | When I hold, if you control a facedown card here, score 1 point. | 383.4.d | Bedingung im Effekt: verdeckte Karte hier |
| Lulu - Whimsical | another unit's | 191.3 | Ziel 'another' (Quelle selbst ausschließen) |
| Mechanical Bandit | At the start of your Beginning Phase, each player reveals the top card of their Main Deck. If you revealed a card with the lowest Energy cost, draw it. Recycle the rest. | 315.2 | Auslöser Beginn-Phase; Aufdecken mit Vergleich |
| Ziggs - Explosive | 1, exhaust: Play a Bomb gear token to a battlefield. | 187.12 | Bomb-Token (187.12) |
| Ziggs - Explosive | When I defend, you may kill a friendly gear to give me +2 Might this turn. | 204.2 | Zusatzkosten (204.2): eigene Ausrüstung töten im Effekt |
| Angler Wyrm | They must move a unit they control to my battlefield. | 421.1 | Gegner bewegt eigene Einheit (pull holt nur aus der Basis) |
| Riven - Deserter | When another friendly unit becomes exhausted, give me +1 Might this turn. | 383.1 | Neuer Auslöser: eigene Einheit erschöpft |
| Riven - Deserter | Exhaust a friendly unit: Ready a unit. Use this ability only once each turn. | 151.1 | Fähigkeit mit Kosten: eigene Einheit erschöpfen |
| Transpositionist | R, exhaust: Return a friendly unit to its owner's hand. You may play a unit with less Might than that unit had, ignoring its cost. | 356.1.b.1 | Einheit zurück und kleinere kostenlos spielen |
| Concert Poster | When you play this or when you conquer here, you may pay 1 to play a 1 Might Recruit unit token to your base. | 204.2 | Zusatzkosten (204.2): Energie im Effekt zahlen |
| Meticulous Restorationist | When you play a card with Energy cost 7 or more, you may play me from your trash for R. | 383.1 | Neuer Auslöser: Karte mit Kosten ab 7 gespielt; aus dem Abfall spielen |
| Party Crasher | I cost 1 less for each exhausted unit you control. | 356.4 | Kostensenkung je erschöpfter Einheit |
| Burn Away | or a gear | 191.3 | Ziel Einheit oder Ausrüstung wählen |
| Burn Away | BURN 2. | 441.1 | Burn (441) |
| Dune Devourer | You may kill a friendly unit as an additional cost to play me. If you do, I cost 2 less. | 204.2 | Zusatzkosten (204.2): eigene Einheit töten für Rabatt |
| Rousing Display | SHOW OFF a card with Energy cost 7 or more. If you showed off, play four to your base instead. | 832.1 | Show Off (832) |
| Trifarian Captain | When you play me, look at the top 4 cards of your Main Deck. You may reveal from among them a unit or gear with Energy cost no more than 3 and with Power cost no more than R and draw it. Recycle the rest. | 425.1 | Deck oben durchsuchen |
| Battlefield Armorer | When a friendly gear at a battlefield dies, you may pay 1 to return it to its owner's hand. | 383.1 | Neuer Auslöser: eigene Ausrüstung stirbt |
| Demacian Illuminators | When one or more friendly units die, BUFF a friendly unit. | 383.1 | Neuer Auslöser: eigene Einheit stirbt |
| Heimerdinger - Academy Instructor | If you would play a unit token to a location while I'm at a battlefield, you may play a 3 Might Mech unit token to that same location instead. | 369 | Ersatzeffekt für Token |
| Jarvan IV - Royal Heir | When I attack, you may move a unit you control to my battlefield. | 421.1 | Eigene Einheit an mein Schlachtfeld bewegen |
| Remember the Fallen | units and/or gear ... and Power cost no more than R, ignoring their costs | 356.1.b.1 | Kostenlos aus dem Abfall spielen: reanimate zahlt die Power, nimmt keine Ausrüstung, prüft die Power-Grenze nicht |
| Dockside Lock-Up | When you hold here, kill this to play the banished card, ignoring its cost. | 428.1 | Verbannen und später spielen (428) |
| Mordekaiser - Dominating | When you play me or when I attack, you may discard 1 to kill a unit or gear. | 204.2 | Zusatzkosten (204.2): Abwerfen als Kosten im Effekt |
| Seraphine - Not Alone | or when I become exhausted, play a 1 Might Recruit unit token to your base. | 383.1 | Neuer Auslöser: erschöpft werden |
| Chronobreak | As an additional cost to play this, pay any amount of Power. Banish that many units you control, then for each, its owner plays that unit back to the same location or to their base, ignoring its cost. | 204.2 | Zusatzkosten (204.2): beliebig viel Power; Variabler Wert |
| Hexplosive Minefield | Kill any number of friendly Bomb tokens. At end of turn, play that many Bomb tokens to a single battlefield. | 187.12 | Bomb-Token (187.12) |
| Realm of Death | They deal damage equal to their Mights to each other. | 191.3 | Verknüpfte Ziele über mehrere Effekte (fight wählt neu) |
| The Ball | When you play or move this, choose one - Draw 1. Deal 2 to enemy units here. | 191.3.b | Modus wählen: Choose one/two (191.3.b) |
| Ntofo Strikes | then deal damage equal to its SHIELD to an enemy unit. | 814.2 | Variabler Wert: SHIELD-Wert |
| Blade of the Exile | EQUIP - R or exhaust a friendly unit. | 150.3 | Equip-Kosten (Engine legt ohne Kosten an) |
| Encore | Choose two - Deal 2 to a unit. Play two 1 Might Recruit unit tokens. Give up to two units each +1 Might this turn. Look at the top 2 cards of your Main Deck, draw 1 and recycle the other. | 191.3.b | Modus wählen: Choose one/two (191.3.b) |
| Last Caress | The next unit you play this turn (even from face down) can be played to any battlefield. When you play it, BUFF it. | 383.1 | Wirkung auf die nächste gespielte Einheit |
| Demacian Standard | When you hold here, you may return this to its owner's hand. | 383.4.d | Optionale Wirkung (Bot-Entscheidung fehlt) |
| Neeko - Blending In | If Neeko is in your deck, choose 3 different legends in addition to your starting legend. When you play me, choose one of those legends and add it to your Legend Zone while I'm on the board. | 107.4.d.1 | Zusätzliche Legende |
