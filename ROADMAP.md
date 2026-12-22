# Roadmap

Stand: 22.12.2026 (Kurswechsel Kemal 18.12.2026: vertikal statt breit). Status: **offen** / **in Arbeit** / **erledigt**.
Jede offene Aufgabe hat ein GitHub-Issue mit Label `stufe-1` bis `stufe-4`.
Ein PR, der eine Aufgabe erledigt, schreibt `Closes #<nr>` in die Beschreibung.
Nach jedem gemergten PR wird diese Datei aktualisiert (siehe `CLAUDE.md`).

## Ziel

Ein Trainingspartner und Analysewerkzeug auf Profi-Niveau für das aktuelle Meta (heute Radiance nach dem Bann vom
23.11.2026):

1. Die Engine spielt die **Top-Decks regelgetreu**, Karte für Karte, nur aus Kartentext und den offiziellen
   Core Rules (`docs/regeln/`).
2. Eine **Such-KI** spielt diese Decks stark (ISMCTS, später Self-Play).
3. Man kann gegen sie **üben** (spielbare Oberfläche).
4. Die Simulation darf frühestens dann bei Deck- und Listen-Empfehlungen mitreden, wenn sie die **echten Matchups
   der Top-Decks trifft** (Prüfstein), und erst nach Kemals ausdrücklicher Entscheidung. Bis dahin gilt die
   Arbeitsregel aus `CLAUDE.md`: Empfehlungen kommen nur aus echten Turnierdaten (Meta-Radar).

Realistisch: Ein starker Trainingspartner für die Top-Decks ist in Wochen erreichbar. "Besser als Profis" ist ein
langfristiges Ziel ohne Garantie.

**Warum der Kurswechsel:** Die Übersetzung aller Sets in Effektdaten (#86) hat das Gold-Set kaum bewegt (laut
Effektdaten-Thread bekannte Sets 12/40 unverändert, Radiance 4/20 → 5/20; noch nicht auf `main`): Der Engpass sind
fehlende Engine-Bausteine, nicht der Parser. Die Bots sind Faustregeln mit kurzem
Vorausschauen, damit ist bei Profi-Niveau Schluss. Und die Arbeit in der Breite (rund 1.000 Karten) lohnt nicht,
solange im Meta nur ein paar Dutzend Decks zählen.

**Top-Decks** (`scripts/top_decks.py`, aus echten Daten): S- und A-Tier des Meta-Radars, also erwartete Siegquote
gegen das Feld ab 53 % bei mindestens 200 Partien; mindestens 6, höchstens 8 Decks. Stand der Daten 15.12.2026:
**Sett, Draven, Fiora, Rek'Sai, Vex, Irelia, Rengar**. Prüfgegenstand je Deck: Legende, Champion,
Konsens-Hauptdeck (`consensus_list.py`) und die drei Schlachtfelder, zusammen 44 Kartenplätze je Deck.
Die sieben Konsens-Hauptdecks haben 93 verschiedene Karten (280 Kopien); laut den vorläufigen, noch nicht gemergten
Übersetzungen des Effektdaten-Threads (#86, Stand 18.12.) sind davon 51 Karten (173 Kopien) ohne fehlenden Baustein
ausdrückbar. Mit neuen Turnierdaten oder einem neuen Set werden die
Top-Decks neu bestimmt.

**Übernahmeregeln:** unverändert wie in `CLAUDE.md`. Lücken aus `reports/regel-luecken.md` fallen unter die
Übernahmeregel für Regel-Fixes, alle anderen Änderungen an Engine, Parser und Bot unter die alte Übernahmeregel
(Messung mit Veto). **Entscheidung Kemal (22.12.2026):** Einmalig für die Sett-Deck-Fixes (#101) gilt die
Übernahmeregel für Regel-Fixes (Messung wird berichtet, kein Veto). Für weitere Bausteine, Legenden und Schlachtfelder
der Top-Decks (#89, #90, #91) fragt Claude vorher wieder; bis dahin gilt für sie die alte Übernahmeregel.

**Gold-Set und Top-Decks:** Sieben Top-Deck-Karten stehen auch im Gold-Set, zwei davon im zurückgehaltenen Radiance-Teil
(Battle Preparations und The Good Stuff, zusammen 5 Plätze in Vex und Irelia). Gezielte Arbeit an diesen beiden würde
den zurückgehaltenen Gold-Wert entwerten (`CLAUDE.md`: nicht gezielt für zurückgehaltene Gold-Karten bauen). Bis Kemal
anders entscheidet, bekommen sie Prüfset-Tests, aber keine gezielten Fixes; der Prüfset-Bericht nennt die
Überschneidung.

## Stufe 1: Top-Decks regelgetreu

**Ziel-Messwert:** Prüfset (`scripts/top_decks.py`): jeder der 308 Kartenplätze der sieben Top-Decks hat einen
Verhaltenstest laut Kartentext, und **mindestens 95 % der Plätze bestehen ihn**. Keine offene Lücke aus
`reports/regel-luecken.md` betrifft eine Top-Deck-Karte. Gold-Set (`gold_set.py`) nicht schlechter.
**Stand (Ausgangswert, Engine `d624865`):** 54/308 Plätze korrekt (17,5 %); 51 Tests für alle 23 Karten des
Sett-Decks, von `regel-pruefer` gegen Kartentext, Errata und Core Rules geprüft (93/308 Plätze geprüft). Sett-Deck
24/44, Fiora 13/44, Rengar 16/44 (gemeinsame Karten), übrige 0 bis 1. Am Sett-Deck scheitern: Sett - Kingpin (+1 Might
je gebuffter Einheit fehlt), Trifarian Captain (zieht die oberste Karte statt zu suchen), Rampage (Zusatzkosten nie
bezahlt), Kinkou Initiate (zieht ohne Bedingung), Showstopper (bufft und bewegt auch Einheiten außerhalb der Basis),
Pillaged Armory (DEPLOY-Schlachtfeld wählt die Engine selbst, 830.1.b.1), Fiora - Victorious (GANKING als MIGHTY fehlt
in den legalen Zügen), Rengar - Trophy Hunter (im Showdown nicht an ein Schlachtfeld nur mit Gegnern, Errata und
822.1.d), Portable Portal (als Einheit gespielt, Galerie-Typfehler), Valley of Idols (ohne Wirkung).
**Nach den Regel-Fixes L38 bis L40 und Valley of Idols (#101):** 67/308 Plätze korrekt (21,8 %), Sett-Deck 32/44,
Fiora 17/44, Rengar 17/44. Am Sett-Deck scheitern noch Sett - Kingpin, Showstopper, Trifarian Captain, Rampage, Kinkou
Initiate und Portable Portal, alle sechs fehlende Bausteine (#91).
Bericht: `results/top_decks_<commit>.md`.

| Aufgabe | Status | Issue |
|---|---|---|
| Prüfset: Gerüst, Kennzahl und erstes Deck (Sett), Ausgangswert 54/308 | erledigt (PR #100) | #87 |
| Regel-Fixes aus dem Sett-Deck: L38 MIGHTY, L39 AMBUSH, L40 DEPLOY, Valley of Idols (67/308) | erledigt (PR folgt) | #101 |
| Regel-Lücken L41, L42 prüfen (AMBUSH-Ort im Showdown, Kampf nach Showdown ohne Kampf) | offen | #102 |
| Prüfset: Tests für Draven, Fiora, Rek'Sai, Vex, Irelia, Rengar | offen | #88 |
| Legenden der Top-Decks regelgetreu (7 Legenden) | offen | #89 |
| Schlachtfelder der Top-Decks regelgetreu (13 Schlachtfelder) | offen | #90 |
| Fehlende Bausteine für Top-Deck-Karten nach Kopien (vorläufige Zählung aus den Übersetzungen von #86): Deck oben durchsuchen 10, Zusatzkosten im Effekt 10, optionale Power-Zusatzkosten 7, Auslöser "an ein Schlachtfeld bewegen" 6, Bedingungen 12, Modus 5, verknüpfte Ziele 4 (Effektdaten-Thread) | in Arbeit | #91 |
| XP (728), Hunt (823) und Level (824): Scuttle Crab, Shepherd's Heirloom, Poppy - Paragon | offen | #92 |
| Effektdaten statt Regex für alle Sets (Grundlage der Karten, ein PR je Set) | in Arbeit | #86 |
| Restliche Regel-Lücken L8, L11 (Teil), L12, L29, L32 nach der alten Übernahmeregel; offen bleiben der Rest von L11 (Zielwahl), Auslöser auf der Chain (L1) und mit geringer Wirkung L25, L26, L37 | erledigt (PR #85, #99, #106, #108, #111) | #84 |
| Regel-Lücke L46: ASSAULT- und SHIELD-Bonus zählt zur Might, auch für MIGHTY (807.1.c, 814.1.c, 709) | offen | #112 |
| Neues Set Legacy (ab 29.01.2027): Top-Decks neu bestimmen, Stufe 1 für die neuen Karten | offen, hinten | #36 |

## Stufe 2: Such-KI

**Ziel-Messwert:** Ein ISMCTS-Bot gewinnt über alle Top-Deck-Paarungen (beide Seiten, gleiche Listen, mindestens
400 Partien) **mindestens 65 % gegen den LookaheadBot**, bei höchstens 2 s Rechenzeit je Entscheidung auf einem Kern.
Danach schlägt eine per Self-Play gelernte Bewertung die Handbewertung mit mindestens 55 %.

| Aufgabe | Status | Issue |
|---|---|---|
| Engine-Tempo für die Suche: Playouts je Sekunde messen und beschleunigen | offen | #93 |
| ISMCTS mit Determinisierung verdeckter Information | offen | #94 |
| Self-Play: gelernte Bewertung für die Suche | offen | #95 |
| GreedyBot: Ort für DEPLOY-Ausrüstung bewerten, TANK mit aktuellem MIGHTY-Stand (aus #101) | offen | #103 |

## Stufe 3: Trainingspartner

**Ziel-Messwert:** Kemal spielt mit jedem Top-Deck eine komplette Partie gegen die Such-KI (erst Terminal, später
Browser, lokal), höchstens 5 s je Bot-Zug. Jede Partie wird protokolliert und lässt sich nachspielen; jeder
gemeldete Regelfehler wird ein Test in `tests/`.

| Aufgabe | Status | Issue |
|---|---|---|
| Spielbare Oberfläche gegen den Bot (Terminal, später Browser) | offen | #96 |
| Übungspartien protokollieren, nachspielen, Regelfehler melden | offen | #97 |

## Stufe 4: Prüfstein, Deck-Labor und Meta-Radar

**Ziel-Messwert Prüfstein:** kreuzvalidierte Vorhersage der Matchups mit mindestens einem Top-Deck
(`crossval.py`, echte Partien): Skill "Stärke + Simulation" auf Seed 1 und 2 **mindestens 5 Pkt. über "Stärke"**.
Erst danach, und nur nach Kemals ausdrücklicher Entscheidung, dürfen Simulationsergebnisse Deck- und
Listen-Empfehlungen mitbestimmen (Deck-Optimierer).
**Ziel-Messwert Meta-Radar:** Erwartete Siegquote eines Stands sagt die echten Siegquoten des nächsten Stands mit
Rangkorrelation **≥ 0,6** voraus; ein Update dauert **≤ 30 Min.** inkl. Exporte.
**Stand Prüfstein (alle 165 Matchups, Messbasis `764d573`):** Stärke + Simulation +3,9 % / +2,1 % gegen Stärke
+0,7 % (Teilwert nur für Top-Deck-Matchups folgt mit #98).

| Aufgabe | Status | Issue |
|---|---|---|
| Prüfstein: Kreuzvalidierung auf den Top-Deck-Matchups | offen | #98 |
| Optimierer: Kartentausch-Suche gegen das Meta-Feld (erst nach bestandenem Prüfstein) | offen | #14 |
| Optimierer: Rückwärtstest mit Verlaufsdaten | offen | #15 |
| Sideboard-Vorschläge für kritische Matchups | offen | #16 |
| Prognose-Check: Tierliste gegen Folgewoche | offen | #17 |
| Trendverlauf über mehrere Stände im Meta-Radar | offen | #18 |
| Export-Dateien beim Import prüfen | offen | #19 |
| Set- und Bann-Kalender pflegen | offen | #20 |

## Erledigt bis zum Kurswechsel (16. bis 18.12.2026)

Die bisherigen Stufen (1 Simulation treffsicher, 2 neue Sets einlesen, 3 Deck-Optimierer, 4 Meta-Radar) sind in den
neuen Stufen aufgegangen. Ergebnisse im Einzelnen: `reports/arbeitslog.md`, `PROJEKT_RIFTBOUND_AI.md`.

| Ergebnis | Issue / PR |
|---|---|
| Arbeitsumfeld (CLAUDE.md, Skills, Hooks, CI), reproduzierbare Messbasis, Merge-Sperre | PR #1, PR #23 |
| Kreuzvalidierung `crossval.py`, Messbot LookaheadBot (40 Partien), `messung.py` | #2, #37 |
| Bot-Varianten und Legenden-Mechaniken (reaktive Decks, Bereitmachen, Azir, Orianna, Tausch/Kopie, XP/Level, Equip-Kosten, Evelynn, Showdown-/Konter-Lookahead, Self-Play-Gewichte): nur Azir und Tausch/Kopie übernommen, Matchup-r blieb ~0,2 | #3 bis #9, #42 |
| Core Rules im Repo (`docs/regeln/`), Lückenliste mit 37 Einträgen; ganz oder teilweise behoben: L1 bis L24, L27 bis L36 | #63, #65, #70, #74, #75, #77, #82, #84 (L8, L11, L12, L29, L32) |
| Parser-Abdeckung, Rückwärtstest (Stichprobe 0 von 20 korrekt), ehrliche Zählung, Gold-Set mit 60 Karten | #10 bis #13, #49, #50 |
| Effekt-Inventur, Simulator-Diagnose, Karten-Bewertung und Deck-Baukasten ohne Simulation (schlagen Might/Kosten nicht) | #54, #56, #51, #58 |
| Meta-Radar, Archiv `data/history/`, Skill `meta-update`, Konsens-Listen, Empfehlung Sett | PR #1 |
| Parser-Abdeckung je Karte auf 80 % (#43): abgelöst durch Gold-Set (#50) und Effektdaten (#86) | #43 |

**Messbasis aktuell** (`764d573`, L32 / PR #111, Werte gleich wie `58c7cf7`; LookaheadBot, 40 Partien, Seed 1 / 2): Matchup-r +0,25 / +0,22,
MAE 18,6 / 19,8, Feld-r +0,45 / +0,45, Spearman +0,41 / +0,48, Kreuzvalidierung Simulation +4,6 % / +2,7 %,
Stärke + Simulation +3,9 % / +2,1 % (Stärke +0,7 %). Gold-Set 12/40, 4/20. Die Simulation hat damit weiter keine
belastbare Vorhersagekraft für Matchups.

## Nächster Schritt

**#88: Prüfset für die übrigen sechs Top-Decks** (Draven, Fiora, Rek'Sai, Vex, Irelia, Rengar). Je Karte
Verhaltenstests laut Kartentext und Errata in `pruefset/karten.py`, von `regel-pruefer` geprüft. Fertig, wenn
`python scripts/top_decks.py` 308/308 Plätze geprüft meldet und die CI-Ratsche den neuen Ausgangswert hält.
Die Regel-Fixes aus dem Sett-Deck (#101) sind gebaut; die übrigen Sett-Karten (Sett - Kingpin, Showstopper,
Trifarian Captain, Rampage, Kinkou Initiate, Portable Portal) sind Bausteine aus #91, der im Effektdaten-Thread läuft.
