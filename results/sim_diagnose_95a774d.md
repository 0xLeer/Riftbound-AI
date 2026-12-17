# Simulator-Diagnose: Wie viele Karteneffekte wirken?

Commit `95a774d` · 2026-12-17 · 20 Partien, LookaheadBot, Seed 1 · Decks: Vex (Brazil Showdown (São Paulo, Brazil) #5), Nasus (Convergence V #3), Kai'Sa (Showdown Series #2), Irelia (Budapest Showdown - Main event #2), Lillia (Gold Rush 2026 Saturday #1).

Die Simulation ist ein Forschungswerkzeug ohne Vorhersagekraft für Matchups (kreuzvalidiert). "Ausgelöst" heißt: Beim Abarbeiten der Karte wurde mindestens ein Effekt-Handler der Engine wirklich aufgerufen. Ob er das Richtige tut, misst das Gold-Set (#50); die Quote ist also eine **Obergrenze**. Auslöser, die die Engine nicht als Ereignis kennt, fehlen im Nenner (siehe unten).

## Gesamt

- Gelegenheiten, bei denen der Kartentext einen Effekt verlangt: **344**
- davon hat die Engine etwas ausgeführt: **326 (95 %)**
- Zauber: 258 von 291 Effekt-Sätzen ausgeführt (89 %)
- ausgeführt, obwohl die Text-Erkennung keinen Auslöser sieht: 14
- gekonterte Zauber (nicht gezählt): 32
- Karte/Ereignis-Paare ohne eine einzige Auslösung: 1 (Scuttle Crab (death, 0/17))

## Je Ereignis

| Ereignis | Gelegenheiten | ausgelöst | Quote |
|---|---|---|---|
| resolve | 168 | 168 | 100 % |
| play | 105 | 105 | 100 % |
| death | 25 | 8 | 32 % |
| spell_cast | 16 | 16 | 100 % |
| conquer | 16 | 15 | 94 % |
| move_from | 12 | 12 | 100 % |
| hold | 2 | 2 | 100 % |

## Karten mit den meisten verpassten Effekten

| Karte | Typ | Ereignisse laut Text | Gelegenheiten | ausgelöst | Quote |
|---|---|---|---|---|---|
| Scuttle Crab | Einheit | death, play | 40 | 23 | 57 % |
| Nasus - Ascended | Einheit | conquer | 2 | 1 | 50 % |
| Back Off | Zauber | resolve | 11 | 11 | 100 % |
| Battle Preparations | Zauber | resolve | 3 | 3 | 100 % |
| Bedeviling Stranger | Einheit | play | 9 | 9 | 100 % |
| Bellows Breath | Zauber | resolve | 10 | 10 | 100 % |
| Bilgewater Tracker | Einheit | play | 7 | 7 | 100 % |
| Blastcone Fae | Einheit | play | 3 | 3 | 100 % |
| Charm | Zauber | resolve | 14 | 14 | 100 % |
| Consult the Past | Zauber | resolve | 1 | 1 | 100 % |
| Discipline | Zauber | resolve | 23 | 23 | 100 % |
| En Garde | Zauber | resolve | 3 | 3 | 100 % |
| Evelynn - Entrancing | Einheit | play | 12 | 12 | 100 % |
| Falling Star | Zauber | resolve | 8 | 8 | 100 % |
| Find Your Center | Zauber | resolve | 17 | 17 | 100 % |
| Gust | Zauber | resolve | 4 | 4 | 100 % |
| Hextech Ray | Zauber | resolve | 4 | 4 | 100 % |
| Hunker Down | Zauber | resolve | 7 | 7 | 100 % |
| Janna - Savior | Einheit | play | 2 | 2 | 100 % |
| Kai'Sa - Survivor | Einheit | conquer | 8 | 8 | 100 % |
| Lecturing Yordle | Einheit | play | 9 | 9 | 100 % |
| Life from Stone | Zauber | resolve | 3 | 3 | 100 % |
| Lillia - Fae Fawn | Einheit | move_from | 12 | 12 | 100 % |
| Lonely Poro | Einheit | death | 7 | 7 | 100 % |
| Plundering Poro | Einheit | conquer | 6 | 6 | 100 % |

## Was die Messung nicht abdeckt

Effekt-Sätze der 5 Decks nach Art (gewichtet nach Kopien). Gemessen werden nur Auslöser und sofortige Effekte; statische Sätze (Auren, Bedingungen, Kostenänderungen) und Fähigkeiten nicht.

| Satzart | Sätze × Kopien | Anteil |
|---|---|---|
| sofort beim Ausspielen | 170 | 53 % |
| statisch | 80 | 25 % |
| Auslöser (gemessen) | 60 | 19 % |
| Auslöser ohne Engine-Ereignis (nicht messbar) | 12 | 4 % |

Nicht messbare Auslöser: Astral Heron: When you play your first card each turn, if I'm at a battlefield, your next card costs 2RR less · Irelia - Fervent: When you choose or ready me, give me +1 Might this turn · Mask of Foresight: When a friendly unit attacks or defends alone, give it +1 Might this turn · Reckless Innovator: When I become exhausted, choose one Play a Gold gear token exhausted · Vex - Apathetic: When an opponent plays a unit while I'm at a battlefield, STUN it

Karten der Decks, die in 20 Partien nie gespielt wurden: Vex (Brazil Showdown (São Paulo, Brazil) #5): 2; Nasus (Convergence V #3): 2; Kai'Sa (Showdown Series #2): 2; Irelia (Budapest Showdown - Main event #2): 5; Lillia (Gold Rush 2026 Saturday #1): 2

Ausgeführte Effektarten: draw 157, damage 36, shrink 32, tokens 32, pump 29, displace 28, shrink_all 21, channel 21, pump_self 16, bounce 16, stun 11, swap_places 7, ready 7, discard 7, gold 6
