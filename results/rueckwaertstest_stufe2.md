# Rückwärtstest Stufe 2 (#49)

Erzeugt mit `python scripts/rueckwaertstest.py --set rad --ref d55893b` auf Code-Stand `ae8f160` (main). Stichprobe: Seed 2026, geprüft vom Subagenten `regel-pruefer`. Rohdaten: `results/rueckwaertstest_stufe2.json`.

## Aufbau

- **Herausgenommenes Set:** Radiance (`rad`, erschienen 23.10.2026), das neueste Set.
- **Parser-Stand:** `riftbound/effects.py` aus Commit `d55893b`, dem letzten Commit vor Parser-Runde 1 (#25). Ab Runde 1 wurden die Muster an den Radiance-Turnierlisten ausgerichtet. Im lokalen Branch `rueckwaertstest-stufe2` (Commit `bbd45d8`, nicht gepusht) ist nur diese Datei zurückgesetzt; das Skript lädt den alten Parser direkt aus Git.
- **Einschränkung:** Einen Stand, der Radiance nie gesehen hat, gibt es im Repo nicht. Der erste Commit (`7cee938`) stammt aus der Übergabe, als Radiance schon das aktuelle Set war. `d55893b` ist also die beste verfügbare Näherung; dass Radiance dort fast gleich gut abgedeckt ist wie die anderen Sets (siehe unten), spricht dafür, dass der Übergabe-Parser nicht gezielt auf Radiance ausgerichtet war.
- `engine.py` wurde nicht verändert.

## Ergebnis 1: Abdeckung je Karte (gezählte Sätze)

| Parser | Radiance (unbekannt) | bekannte Sets | Abstand |
|---|---|---|---|
| `d55893b` (vor Runde 1) | 44.3% (101/228) | 45.9% (552/1202) | -1.6 Pkt. |
| `ae8f160` (heute, nach Runde 7) | 55.8% | 65.0% | -9.3 Pkt. |

Radiance liegt heute 9 Punkte unter den übrigen Sets, obwohl die Parser-Runden an Radiance-Turnierlisten gearbeitet haben: Radiance bringt neue Mechaniken (Show Off, DISARM, Bomben-Token gibt es nur dort), die keine der älteren Regeln abdeckt; PREDICT (seit Unleashed) ist ebenfalls nicht umgesetzt.

## Ergebnis 2: Stichprobe 20 Karten (regel-pruefer)

- **Parser `d55893b`: 0 von 20 korrekt ausgeführt, Fehlerquote 100 %.** 16 × nicht erkannt, 4 × falsch ausgeführt.
- Zum Vergleich der heutige Parser: 1 von 20 korrekt (Fehlerquote 95 %).
- **Die Abdeckungszahl überschätzt deutlich.** 8 der 20 Karten gelten beim alten Parser laut Zählung als voll verstanden, beim heutigen 12, und sind trotzdem falsch. Gründe: Sätze werden still verworfen und gar nicht gezählt (Titanic Shrine, Sanctum Conservator, Ability-Zeilen wie bei Invigorating Bloom), ein Muster trifft nur einen Teil des Satzes (Suave Negotiator: nur du ziehst), Bedingungen oder Zusatzkosten fallen weg (Siren's Song, Concert Poster), oder ein statischer Schlüssel wird gesetzt, den die Engine nie abfragt (Hunting Dog, Consult the Heavens).

| Karte | alter Parser | heute | Befund (alter Parser) |
|---|---|---|---|
| Detonation Amplifier | nein | nein | nicht erkannt: Zieht 1 ohne die Kosten „töte eigene Einheit/Ausrüstung“; die DEATHKNELL-Verdopplung wird nicht erkannt |
| Nazuman Ntofo | nein | nein | nicht erkannt: „Equip 1“ nicht erkannt, ohne static "equip" wird die Ausrüstung nie angelegt; SHIELD bleibt wirkungslos |
| The Empyrean | nein | nein | nicht erkannt: Zieht 2 ohne Show-Off-Bedingung; Show Off und PREDICT fehlen |
| Titanic Shrine | nein | nein | nicht erkannt: Skript leer: Auslöser und Ziehen fehlen und werden auch nicht unter nicht_verstanden gemeldet |
| Consult the Heavens | nein | nein | nicht erkannt: SHIELD 2 bis Rundenende nicht erkannt; static "shield" fragt die Engine nirgends ab; PREDICT fehlt |
| Hunting Dog | nein | nein | falsch ausgeführt: Token ohne DEFLECT, weil token_card keine Keywords kennt; static "deflect" fragt die Engine nirgends ab |
| Sanctum Conservator | nein | nein | nicht erkannt: Skript leer, der Auslöser „Karte mit Energiekosten 7+ → mich bereit machen“ fehlt |
| Ziggs - Short-Fused | nein | nein | nicht erkannt: Bomben-Token und Bonusschaden fehlen; nur ein falsches static "deploy" auf der Einheit |
| Suave Negotiator | nein | nein | falsch ausgeführt: Nur der eigene Spieler zieht 1, der Gegner zieht nicht |
| Seraphine - Not Alone | nein | nein | nicht erkannt: Auslöser „wenn ich erschöpft werde“ und +1 Might je erschöpfte Einheit fehlen |
| Invigorating Bloom | nein | nein | nicht erkannt: +3 Might stimmt, aber die Exhaust-Fähigkeit (Draw 1) fehlt ohne Eintrag unter nicht_verstanden |
| Ahri - Confident | nein | nein | nicht erkannt: Skript leer; DISARM kennt die Engine nicht, der Might-Auslöser fehlt |
| Chronobreak | nein | nein | nicht erkannt: resolve ist leer, Verbannen und Neu-Spielen werden nicht erkannt |
| Demacian Standard | nein | ja | nicht erkannt: Angriffs-Buff und Rückkehr auf die Hand fehlen; hold-Auslöser ist leer |
| Lulu - Whimsical | nein | nein | nicht erkannt: move-Auslöser ist leer, „Basis-Might wird 4“ nicht erkannt |
| Concert Poster | nein | nein | falsch ausgeführt: Token ohne Bezahlung von 1, der Conquer-Auslöser fehlt |
| Siren's Song | nein | nein | falsch ausgeführt: displace schickt den stärksten Gegner in die Basis, die Bedingung „hat sich diese Runde bewegt“ fehlt |
| Amateur Demolitionist | nein | nein | nicht erkannt: Bomben-Token nicht erkannt; play ist leer, nur ein falsches static "deploy" auf der Einheit |
| Mysterious Chronomancer | nein | nein | nicht erkannt: PREDICT 2 fehlt (play leer); DISARM 2 kennt die Engine nicht |
| High Note | nein | nein | nicht erkannt: resolve ist leer, „–Might je erschöpfte Einheit“ nicht erkannt |

## Ergebnis 3: Häufigste nicht erkannte Effekttypen (Radiance, alter Parser)

Nur gezählte, nicht verstandene Sätze; still verworfene Sätze fehlen hier (siehe Ergebnis 2). Zuordnung per Stichwort.

| Sätze | Effekttyp | Beispiele |
|---|---|---|
| 16 | Bewegen/Zurückholen | Akali - Brash: The first time I move each turn, ADD 1R; Akali - Brash: The second time I move each turn, banish the top card of your Main Deck. |
| 15 | Keyword vergeben | Banner of Conquest: Friendly units here have ASSAULT; Clanging Sentry: Your Mechs have DISARM |
| 12 | Zielwahl (Satzteil) | Bedeviling Stranger: choose a battlefield.; Demon Shade: Choose a friendly unit |
| 10 | Schaden | Armored Tusker: deal damage equal to my SHIELD to a unit at a battlefield; Avalanche: Deal 3 to all units in bases |
| 10 | Might ändern/Buff | Brawl: Give a unit ASSAULT this turn equal to its Might; Demacian Standard: When one or more friendly units attack here, give one of them +2 Might this turn |
| 9 | Karte aus anderer Zone spielen | Akali - Brash: Until your next Ending Phase, you may play that card; Chronobreak: for each, its owner plays that unit back to the same location or to their base, ignoring its cost |
| 9 | Kosten/Rabatt | Bloodscent Swarm: I cost 2 less for each battlefield you've conquered this turn; Dune Devourer: kill a friendly unit as an additional cost to play me. |
| 6 | Töten/Zerstören | An Offer You Can't Refuse: Kill a gear.; Ephemeral Ward: When you play a unit, kill this |
| 6 | Bereit/Erschöpfen/Betäuben | Angler Wyrm: exhaust: Choose an opponent.; Blade of the Exile: R or exhaust a friendly unit |
| 6 | Punkte/Schlachtfeld | Bushwhack Trap: While you or an ally control this battlefield, that player may hide an additional card here; Evelynn - In Control: score 1 point |
| 6 | Karten ziehen/aufdecken | Drakehound Packmaster: reveal the top card of each opponent's Main Deck.; Mechanical Bandit: draw it. |
| 6 | Runen/Ressourcen | Forbidden Technique: When you play a card with Energy cost 7 or more, you may play this from your trash for 1RR.; Meticulous Restorationist: When you play a card with Energy cost 7 or more, you may play me from your trash for R |
| 5 | Token erzeugen | Amateur Demolitionist: play a Bomb gear token to a battlefield; An Offer You Can't Refuse: Its controller plays a Gold gear token exhausted |
| 4 | Show Off (neue Mechanik) | Battle Preparations: [Show Off] a gear; Gutter Guardian: [Show Off] a card with HIDDEN |
| 4 | Ablage/Recyceln | Coalesced Energy: At the end of your turn, recycle all your runes; Elnuk Herd: recycle me if I was played from face down |
| 3 | Sonstiges | Cataclysm: Opponents can't play spells this turn; Mechanical Bandit: At the start of your Beginning Phase, each player reveals the top card of their Main Deck. |

## Folgerungen

1. Die Abdeckungszahl von `parser_coverage.py` misst nur, ob ein Muster auf einen Satz passt, nicht ob die Karte richtig gespielt wird. Für ein neues Set (Legacy, 29.01.2027) ist sie deshalb kein verlässliches Qualitätsmaß.
2. Vorschlag für die nächste Aufgabe (eigener PR, ändert die Zählung): Sätze, die der Parser verwirft, als nicht verstanden zählen, und statische Schlüssel ohne Abfrage in der Engine melden. Danach eine feste Prüfmenge geprüfter Karten (diese 20 plus weitere) als Testfälle, an der jede Parser-Runde gemessen wird statt nur an der Abdeckung.
3. Neue Mechaniken eines Sets (hier Show Off, DISARM, Bomben-Token) erkennt kein Muster vorab; sie brauchen je eine Engine-Regel. Das ist der Hauptaufwand beim Einlesen eines neuen Sets.
