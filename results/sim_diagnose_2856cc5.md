# Simulator-Diagnose: Wie viele Karteneffekte wirken?

Commit `2856cc5` · 2026-12-17 · 20 Partien, LookaheadBot, Seed 1 · Decks: Vex (Brazil Showdown (São Paulo, Brazil) #5), Nasus (Convergence V #3), Kai'Sa (Showdown Series #2), Irelia (Budapest Showdown - Main event #2), Lillia (Gold Rush 2026 Saturday #1).

Die Simulation ist ein Forschungswerkzeug ohne Vorhersagekraft für Matchups (kreuzvalidiert). "Ausgelöst" heißt: Die Engine hat einen Effekt mit vorhandenem Handler ausgeführt. Ob er das Richtige tut, misst das Gold-Set (#50); die Quote hier ist also eine **Obergrenze**.

## Gesamt

- Gelegenheiten, bei denen der Kartentext einen Effekt verlangt: **376**
- davon hat die Engine etwas ausgeführt: **359 (95 %)**
- Zauber: 307 von 349 Effekt-Sätzen ausgeführt (88 %)
- ausgeführt, obwohl die Text-Erkennung keinen Auslöser sieht: 14
- 0 von 44 Karten mit erwartetem Effekt haben in keiner Gelegenheit etwas ausgelöst

## Je Ereignis

| Ereignis | Gelegenheiten | ausgelöst | Quote |
|---|---|---|---|
| resolve | 200 | 200 | 100 % |
| play | 105 | 105 | 100 % |
| death | 25 | 8 | 32 % |
| spell_cast | 16 | 16 | 100 % |
| conquer | 16 | 16 | 100 % |
| move_from | 12 | 12 | 100 % |
| hold | 2 | 2 | 100 % |

## Karten mit den meisten verpassten Effekten

| Karte | Typ | Ereignisse laut Text | Gelegenheiten | ausgelöst | Quote |
|---|---|---|---|---|---|
| Scuttle Crab | Einheit | death, play | 40 | 23 | 57 % |
| Back Off | Zauber | resolve | 15 | 15 | 100 % |
| Battle Preparations | Zauber | resolve | 5 | 5 | 100 % |
| Bedeviling Stranger | Einheit | play | 9 | 9 | 100 % |
| Bellows Breath | Zauber | resolve | 13 | 13 | 100 % |
| Bilgewater Tracker | Einheit | play | 7 | 7 | 100 % |
| Blastcone Fae | Einheit | play | 3 | 3 | 100 % |
| Charm | Zauber | resolve | 18 | 18 | 100 % |
| Consult the Past | Zauber | resolve | 1 | 1 | 100 % |
| Discipline | Zauber | resolve | 30 | 30 | 100 % |
| En Garde | Zauber | resolve | 3 | 3 | 100 % |
| Evelynn - Entrancing | Einheit | play | 12 | 12 | 100 % |
| Falling Star | Zauber | resolve | 8 | 8 | 100 % |
| Find Your Center | Zauber | resolve | 19 | 19 | 100 % |
| Gust | Zauber | resolve | 4 | 4 | 100 % |
| Hextech Ray | Zauber | resolve | 5 | 5 | 100 % |
| Hunker Down | Zauber | resolve | 7 | 7 | 100 % |
| Janna - Savior | Einheit | play | 2 | 2 | 100 % |
| Kai'Sa - Survivor | Einheit | conquer | 8 | 8 | 100 % |
| Lecturing Yordle | Einheit | play | 9 | 9 | 100 % |
| Life from Stone | Zauber | resolve | 3 | 3 | 100 % |
| Lillia - Fae Fawn | Einheit | move_from | 12 | 12 | 100 % |
| Lonely Poro | Einheit | death | 7 | 7 | 100 % |
| Nasus - Ascended | Einheit | conquer | 2 | 2 | 100 % |
| Plundering Poro | Einheit | conquer | 6 | 6 | 100 % |

## Was die Messung nicht abdeckt

Effekt-Sätze der 5 Decks nach Art (gewichtet nach Kopien). Gemessen werden nur Auslöser und sofortige Effekte; statische Sätze (Auren, Bedingungen, Kostenänderungen) und Fähigkeiten nicht.

| Satzart | Sätze × Kopien | Anteil |
|---|---|---|
| sofort beim Ausspielen | 170 | 53 % |
| statisch | 80 | 25 % |
| Auslöser | 72 | 22 % |

Karten der Decks, die in 20 Partien nie gespielt wurden: Vex (Brazil Showdown (São Paulo, Brazil) #5): 2; Nasus (Convergence V #3): 2; Kai'Sa (Showdown Series #2): 2; Irelia (Budapest Showdown - Main event #2): 5; Lillia (Gold Rush 2026 Saturday #1): 2

Ausgeführte Effektarten: draw 174, damage 42, pump 38, shrink 36, displace 32, tokens 26, channel 23, shrink_all 21, pump_self 16, bounce 16, stun 15, swap_places 7, ready 7, discard 7, gold 6
