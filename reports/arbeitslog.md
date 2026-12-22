# Arbeitslog

Ein Eintrag je abgeschlossener Aufgabe, neueste oben. Kurz und sachlich, auch bei
Fehlschlägen. Der Eintrag kommt in denselben PR wie die Änderung (Regel in `CLAUDE.md`).

Vorlage:

```markdown
## JJJJ-MM-TT · #<Issue> / PR #<nr> · <Kurztitel>

- **Ziel:** was erreicht werden sollte
- **Versucht:** was gemacht wurde
- **Nicht funktioniert:** was scheiterte und warum (sonst "nichts")
- **Messwerte:** vorher → nachher (Seed, Partien, Bot); "keine" bei reinen Doku-Änderungen
- **Offene Fragen:** was noch unklar ist (sonst "keine")
```

---

## 2026-12-22 · #84 / PR #111 · L32: Besitzer und Kontrolleur getrennt (Kontrollwechsel)

- **Ziel:** Lücke L32 (127, 182, 191.2): Die Engine kannte nur einen Eigentümer je Einheit. Karten, die die Kontrolle
  übernehmen (Possession, Hostile Takeover), waren nicht ausführbar, und eine Einheit ginge sonst beim Tod in den
  falschen Abfall.
- **Versucht:** `Unit.besitzer` (nur gesetzt, wenn Besitzer ≠ Kontrolleur) und Property `eigner`; Tod, Bounce,
  Tuck, Rückkehr, Bounce-all und Blink nutzen den Besitzer. Neuer Effekt `take_control` (recall in die eigene Basis
  oder bereit am Schlachtfeld; "bis Zugende" gibt am Zugende an den vorigen Kontrolleur zurück, `_kontrolle_zurueck`
  in `end_turn` nach den Zugende-Auslösern aus L29). Parser-Muster für Possession und Hostile Takeover (eine
  Parser-Runde). 4 Tests in `tests/test_parser_kontrollwechsel.py`. Alte Übernahmeregel.
- **Nicht funktioniert:** nichts. Merge-Konflikt mit L29 in `end_turn` aufgelöst (beide Aufrufe bleiben).
- **Messwerte:** `58c7cf7` → `764d573` (LookaheadBot, 40 Partien): Matchup-r +0,25 / +0,22 → +0,25 / +0,22, MAE 18,6 / 19,8 → 18,6 / 19,8,
  Feld-r +0,45 / +0,45 → +0,45 / +0,45, Spearman +0,41 / +0,48 → +0,41 / +0,48, Crossval-Skill Simulation +4,6 % / +2,7 % → +4,6 % / +2,7 %,
  Stärke + Simulation +3,9 % / +2,1 % → +3,9 % / +2,1 %.
- **Offene Fragen:** keine.
## 2026-12-22 · #84 / PR #108 · L29: Phasen-Auslöser (Beginning Phase, Zugende)

- **Ziel:** Lücke L29 (315.2.a, 317.1.a): Auslöser "at the start of your Beginning Phase" und "at the end of your turn"
  wurden weder erkannt noch ausgeführt.
- **Versucht:** Parser: TRIGGERS für "when you play me or at the start of your beginning phase", "at the start of your
  beginning phase" und "at the end of your turn" (Ereignisse `beginning`, `end_turn`); Muster "ready N runes" und
  "recycle N from your trash". Phasen-Effekte werden verworfen, wenn ein Satz der Zeile nicht verstanden wurde (kein
  Teil-Effekt ohne Bedingung). Engine: `_phasen_ausloeser` in `start_turn` (nach den Schlachtfeldern) und am Anfang von
  `end_turn`. Betroffen: Sprite Queen, Annie (2 Fassungen), Dr. Mundo; Coalesced Energy verliert einen falschen Effekt.
  5 Tests in `tests/test_parser_phasen_ausloeser.py`. Eine Parser-Runde, alte Übernahmeregel.
- **Nicht funktioniert:** Karten mit Bedingung im Phasen-Auslöser bleiben unausgeführt (siehe oben, bewusst).
- **Messwerte:** `99d94dc` → `58c7cf7` (LookaheadBot, 40 Partien): Matchup-r +0,26 / +0,22 → +0,25 / +0,22, MAE 18,6 / 19,8 → 18,6 / 19,8,
  Feld-r +0,46 / +0,45 → +0,45 / +0,45, Spearman +0,42 / +0,48 → +0,41 / +0,48, Crossval-Skill Simulation +4,7 % / +2,8 % → +4,6 % / +2,7 %,
  Stärke + Simulation +4,0 % / +2,1 % → +3,9 % / +2,1 %.
- **Offene Fragen:** keine.
## 2026-12-22 · #84 / PR #106 · L12: Bewegung mehrerer Einheiten von verschiedenen Orten

- **Ziel:** Lücke L12 (144.3, 144.3.b): Eine Bewegung mehrerer Einheiten zum selben Ziel darf von verschiedenen
  Orten ausgehen. Basis-Einheiten und GANKING-Einheiten anderer Schlachtfelder konnten nicht gemeinsam angreifen.
- **Versucht:** Neue Aktion `Move(..., src=MIXED, dst)` je Schlachtfeld: alle bereiten Basis-Einheiten plus alle
  GANKING-Einheiten anderer Schlachtfelder; `_move` bestimmt die Herkunft je Einheit. 2 Tests in
  `tests/test_bot_bewegung_mehrere_orte.py`. Nur der LookaheadBot nutzt die neue Aktion (GreedyBot betrachtet nur
  Bewegungen aus der Basis). Alte Übernahmeregel.
- **Nicht funktioniert:** nichts. Teilmengen (nur einige Einheiten je Ort) werden nicht angeboten.
- **Messwerte:** `d624865` → `99d94dc` (LookaheadBot, 40 Partien): Matchup-r +0,26 / +0,21 → +0,26 / +0,22, MAE 18,3 / 19,8 → 18,6 / 19,8,
  Feld-r +0,46 / +0,45 → +0,46 / +0,45, Spearman +0,43 / +0,48 → +0,42 / +0,48, Crossval-Skill Simulation +5,4 % / +2,3 % → +4,7 % / +2,8 %,
  Stärke + Simulation +4,6 % / +1,7 % → +4,0 % / +2,1 %.
- **Offene Fragen:** keine.

## 2026-12-19 · #101 / PR folgt · Regel-Fixes aus dem Sett-Deck: MIGHTY, AMBUSH, DEPLOY, Valley of Idols

- **Ziel:** die Engine-Fehler beheben, an denen Karten des Sett-Decks im Prüfset (#87) scheiterten, ohne Bausteine
  aus #91 vorwegzunehmen.
- **Versucht:** L38 (478.4, 708, 710): `legal_actions` fragt GANKING über `Game._kw` ab, das die Might vorher berechnet
  (MIGHTY und Auren von Ausrüstung am Ort waren zwischengespeichert). L39 (822.1.d, Errata Rengar, Trophy Hunter):
  `showdown_options` bietet AMBUSH auch an Schlachtfeldern mit Gegnern an, wenn die Karte das erlaubt. L40 (830.1.b,
  830.1.b.1): DEPLOY-Ausrüstung bekommt eine Option je Schlachtfeld. L4 (Rest): Valley of Idols in `battlefields.py`
  (1 Energie für den Buff, 427.1.b), auch für Token "here" (350.2), nach den Auslösern mit Bedingung beim Ausspielen.
  14 Tests in `tests/test_regel_sett_deck.py`, 9 davon schlagen auf dem alten Code fehl (die übrigen sind
  Kontrollfälle). Prüfset-Ratsche `MIN_KORREKT` 54 → 67, vier Karten mehr in `PRUEF_KORREKT`.
- **Nicht funktioniert:** DEFLECT als MIGHTY sah zuerst nach demselben Fehler aus; ein Test auf altem Code zeigte,
  dass die Zielwahl die Might schon vorher berechnet. Die Änderung dort wurde zurückgenommen, der Test bleibt als
  Absicherung. Die erste Fassung von Valley of Idols bufft vor dem Legenden-Haken, so zählte Volibear eine 4er-Einheit
  als MIGHTY gespielt, und Token lösten nicht aus (Befunde von `code-reviewer` und `regel-pruefer`); behoben vor der
  Messung, die erste Messung auf `5a8c4c3` wurde dafür abgebrochen, bevor sie Werte lieferte. Offen und als Issues
  angelegt: L41/L42 (#102), Bot-Ortswahl für DEPLOY-Ausrüstung und TANK-Zwischenspeicher im Bot (#103).
- **Messwerte:** Prüfset 54/308 → 67/308 (Sett 24/44 → 32/44, Fiora 13/44 → 17/44, Rengar 16/44 → 17/44). Gold-Set
  12/40, 4/20 unverändert. `messung.py` (LookaheadBot, 40 Partien) `d624865` → `0eccfaf`, Seed 1 / Seed 2:
  Matchup-r +0,26 → +0,24 / +0,21 → +0,23, MAE 18,3 → 18,5 / 19,8 → 19,7, Feld-r +0,46 → +0,44 / +0,45 → +0,46,
  Spearman +0,43 → +0,49 / +0,48 → +0,49, Kreuzvalidierung Simulation +5,4 → +4,2 % / +2,3 → +3,8 %, Stärke +
  Simulation +4,6 → +3,4 % / +1,7 → +3,1 % (Stärke +0,7 %). Alles im Rauschen zwischen den Seeds (~0,05); die alte
  Übernahmeregel wäre ebenfalls erfüllt. Die Simulation hat weiter keine Vorhersagekraft für Matchups.
- **Nach dem Merge mit `main` (22.12.):** L12, L29 und L32 (PR #106, #108, #111) ohne Konflikt im Code; Tests,
  Prüfset (67/308), Gold-Set (12/40, 4/20) und Abdeckung (66,8 % / 45,1 %) wie vorher. Die Messung oben ist die erste
  und zählt (Stand vor L12); der zusammengeführte Stand ist nicht gemessen, die Messbasis bleibt `764d573`. Die Messung
  auf `5a8c4c3` wurde abgebrochen, bevor sie Werte lieferte (Code danach geändert, siehe oben), also kein Nachmessen.
- **Review auf dem zusammengeführten Stand:** kein Fehler im Code von #101. Ergänzt: 3 Tests (L39 im Ablauf eines
  Showdowns statt nur der Optionen, Valley of Idols zahlt nicht für gebuffte und nicht für verschwundene Einheiten),
  jetzt 17 Tests, 11 davon rot auf dem alten Code (einer davon, weil die Valley-Funktion dort fehlt). In die Lückenliste:
  Rest von L38 (DEFLECT in `_waehlbar` ohne Might-Filter, GANKING im L12-Mischzug über `u.kw`), Valley beim
  Neu-Ausspielen (`_fx_blink`), L42 als klare Abweichung (466.1, 466.2.c.3). Die DEFLECT-Korrektur kommt mit #112, damit
  der gemessene Code von #101 (`0eccfaf`) unverändert bleibt.
- **Offene Fragen:** keine. Kemal hat am 22.12. entschieden, dass für diese Sett-Deck-Fixes einmalig die Übernahmeregel
  für Regel-Fixes gilt (Messung ohne Veto); für weitere Bausteine, Legenden und Schlachtfelder fragt Claude vorher.

## 2026-12-19 · #87 / PR #100 · Kurswechsel: Ziel, ROADMAP und Prüfset der Top-Decks
- **Ziel:** Kemals Kurswechsel vom 18.12. umsetzen: Ziel und `ROADMAP.md` auf einen Trainingspartner auf
  Profi-Niveau umstellen (Top-Decks regelgetreu, Such-KI, spielbare Oberfläche, Prüfstein echte Matchups) und eine
  Kennzahl für die Regeltreue der Top-Decks schaffen (#87), zuerst für das Sett-Deck.
- **Versucht:** Top-Decks aus dem Meta-Radar bestimmt (Tier S/A, mindestens 200 echte Partien): Sett, Draven, Fiora,
  Rek'Sai, Vex, Irelia, Rengar; je Konsens-Liste 44 Kartenplätze (Legende, Champion, 39 Hauptdeck, 3 Schlachtfelder),
  zusammen 308. Fehlende Bausteine aus den vorläufigen Übersetzungen von #86 nach Kopien in diesen Decks gewichtet und
  mit dem Effektdaten-Thread aufgeteilt (Bausteine dort als #91; Legenden #89, Schlachtfelder #90, XP/Level #92 und
  das Prüfset hier). `pruefset/` (Tisch auf Basis von `gold/harness.py`, Legenden und Schlachtfelder einschaltbar) mit
  51 Verhaltenstests für alle 23 Karten des Sett-Decks; `scripts/top_decks.py` zählt korrekte Kartenplätze und
  schreibt `results/top_decks_<commit>.md/.json`, `--check` läuft in der CI (Ratsche `MIN_KORREKT` für den Datenstand
  `RATSCHE_STAND`, `PRUEF_KORREKT` immer, Zeitgrenze je Test). `ROADMAP.md` neu gegliedert, Issues #87 bis #98,
  Labels der Stufen umbenannt, #43 abgelöst.
- **Nicht funktioniert:** Der erste Entwurf stellte Bausteine für Top-Deck-Karten unter die Übernahmeregel für
  Regel-Fixes (Messung ohne Veto). Die automatische Rechteprüfung hat diese Änderung einer Prüfregel ohne Kemals
  ausdrücklichen Auftrag blockiert; sie steht jetzt als offene Frage in `ROADMAP.md`, bis dahin gilt die alte
  Übernahmeregel. `regel-pruefer` fand einen falsch aufgebauten Test (Call to Glory: mit 18 Runen ist Buff-Ausgeben
  keine erzwungene Wahl, jetzt 2 Runen), veraltete Kartentexte (Errata für Sett - The Boss und Rengar - Trophy Hunter)
  und zu schwache Tests (Kosten nicht geprüft, Kontrollfälle fehlten); alles eingearbeitet. `code-reviewer` fand,
  dass die erste Ratsche am Datenstand hing (ein Meta-Import hätte die CI rot gemacht) und fehlende Top-Decks still
  übersprungen wurden; behoben und getestet. Die Galerie schreibt jedes Power-Symbol als "R" und führt Portable
  Portal als Einheit; echte Symbole stehen in `data/playriftbound-cards.json`.
- **Messwerte:** keine Änderung an `riftbound/`, deshalb keine Simulationsmessung. Prüfset-Ausgangswert (Engine
  `d624865`, Datenstand `c90b96218b79`): 54/308 Kartenplätze korrekt (17,5 %), 93/308 mit Test, Sett-Deck 24/44.
  Vor der Schärfung durch die Regelprüfung waren es 62/308; der Unterschied sind zwei Karten, deren neue Tests echte
  Engine-Fehler zeigen (Showstopper, Pillaged Armory). Gold-Set unverändert 12/40, 4/20.
- **Offene Fragen:** Übernahmeregel für Bausteine von Top-Deck-Karten (Kemal). Umgang mit den zwei Top-Deck-Karten,
  die zurückgehaltene Gold-Karten sind (Battle Preparations, The Good Stuff); bis zur Entscheidung keine gezielten
  Fixes. Am Sett-Deck scheitern zehn Karten: Trifarian Captain, Rampage, Kinkou Initiate und Portable Portal
  (Bausteine im Effektdaten-Thread, #91), Fiora - Victorious (MIGHTY-Schlüsselwörter fehlen in den legalen Zügen,
  708), Rengar - Trophy Hunter (Ambush an ein Schlachtfeld nur mit Gegnern, Errata und 822.1.d), Sett - Kingpin,
  Showstopper ("in your base" ignoriert), Pillaged Armory (DEPLOY-Schlachtfeld wählt die Engine selbst statt des
  Spielers, 830.1.b.1, ähnlich L11) und Valley of Idols (L4).

## 2026-12-19 · #84 / PR #99 · L11 (Teil): Abwerfen wählt der Abwerfende

- **Ziel:** Lücke L11 teilweise schließen: Nach 423.1.a wählt der Spieler, der abwirft, die Karten selbst.
  "Each opponent discards" warf bisher eine zufällige Karte des Gegners ab.
- **Versucht:** `_fx_opp_discard` wirft die günstigste Karte des Gegners ab, wie `_fx_discard` beim eigenen
  Abwerfen. Test `tests/test_bot_abwerfen_waehlt_selbst.py` (schlägt auf altem Code fehl). Alte Übernahmeregel.
- **Nicht funktioniert:** nichts. Der Rest von L11 (Zielwahl per Faustregel, "you may" immer ausgeführt) bleibt
  offen, weil er echte Bot-Entscheidungen braucht.
- **Messwerte:** `58f041f` → `d624865` (LookaheadBot, 40 Partien): Matchup-r +0,26 / +0,21 → +0,26 / +0,21, MAE 18,4 / 19,7 → 18,3 / 19,8,
  Feld-r +0,46 / +0,45 → +0,46 / +0,45, Spearman +0,45 / +0,49 → +0,43 / +0,48, Crossval-Skill Simulation +5,3 % / +2,4 % → +5,4 % / +2,3 %,
  Stärke + Simulation +4,5 % / +1,8 % → +4,6 % / +1,7 %. Alte Übernahmeregel erfüllt. Messung mit
  `messung_fortsetzbar.py` (Teilschritte nach Umgebungs-Neustarts fortgesetzt, deterministisch, kein Nachmessen).
- **Offene Fragen:** übrige Zielwahl (L11 Rest).

## 2026-12-18 · #84 / PR #85 · L8: Kampfschaden auf die wertvollsten Einheiten

- **Ziel:** Lücke L8 (467.2.c): Der Spieler verteilt Kampfschaden selbst. Die Engine tötete immer möglichst viele
  Einheiten, nie gezielt die wertvollste.
- **Versucht:** `_assign` hält die Regelreihenfolge (TANK zuerst, Backline/"last" zuletzt, volle tödliche Menge vor
  der nächsten Einheit, 467.2.c.3/4) und wählt innerhalb einer Gruppe die Teilmenge mit dem größten Gesamtwert
  (bis 8 Einheiten exakt, sonst wie bisher). 3 Tests in `tests/test_bot_schadensverteilung.py`. Alte Übernahmeregel.
- **Nicht funktioniert:** nichts.
- **Messwerte:** `ab45687` → `58f041f` (LookaheadBot, 40 Partien): Matchup-r +0,24 / +0,23 → +0,26 / +0,21, MAE 18,7 / 19,4 → 18,4 / 19,7,
  Feld-r +0,45 / +0,44 → +0,46 / +0,45, Spearman +0,45 / +0,48 → +0,45 / +0,49, Crossval-Skill Simulation +4,4 % / +3,6 % → +5,3 % / +2,4 %,
  Stärke + Simulation +3,7 % / +3,0 % → +4,5 % / +1,8 %. Alte Übernahmeregel erfüllt. Gold-Set unverändert 12/40, 4/20. Die Simulation hat weiter
  keine belastbare Vorhersagekraft für Matchups.
- **Offene Fragen:** keine.

## 2026-12-18 · #82 / PR #83 · Regel-Fix L1 Rest: volle Chain mit Priorität

- **Ziel:** Lücke L1 schließen (327–340): Zauber und aktivierte Fähigkeiten kommen auf die Chain, der Gegner
  bekommt vor der Auflösung Priorität, Antworten lösen zuerst auf, auf jede Antwort darf wieder geantwortet werden.
- **Versucht:** `_reaction_window` verallgemeinert: Fenster auch im Showdown und für aktivierte Fähigkeiten;
  neben der Schutz-Antwort (#77) eine Stör-Antwort (REACTION-Entfernung, die eine gestärkte Einheit nur vor der
  Auflösung tötet); Rekursion über `play_card` bildet mehrstufige Chains mit wechselnder Priorität ab
  (Schutzgrenze 4 Stufen). Feste Ziele (191.3.a) gelten jetzt auch für eigene Einheiten, inklusive reiner
  Quellen ("equal to its Might"). 10 Tests in `tests/test_regel_chain_voll.py`, 6 schlagen auf altem Code fehl.
- **Nicht funktioniert:** Erste Fassung verlor nach einer Schutz-Antwort die eigene Quelle von
  `might_damage` (Review gefunden, behoben, Test ergänzt).
- **Messwerte:** `cb68c46` → `ab45687` (LookaheadBot, 40 Partien): Matchup-r +0,25 / +0,24 → +0,24 / +0,23,
  MAE 19,0 / 19,2 → 18,7 / 19,4, Feld-r +0,44 / +0,45 → +0,45 / +0,44, Spearman +0,44 / +0,48 → +0,45 / +0,48,
  Crossval-Skill Simulation +4,8 / +4,3 % → +4,4 / +3,6 %, Stärke + Simulation +4,1 / +3,6 % → +3,7 / +3,0 %.
  Alte Übernahmeregel ebenfalls erfüllt (für Regel-Fixes nur berichtet). Gold-Set unverändert 12/40, 4/20.
  Die Simulation hat weiter keine belastbare Vorhersagekraft für Matchups.
- **Offene Fragen:** Zauber mit Entfernung und Stärkung zugleich bekommen nur die Schutz-Antwort; ausgelöste
  Fähigkeiten gehen nicht auf die Chain; die Antwortwahl ist eine Mindestentscheidung (keine Bot-Logik).

## 2026-12-18 · #77 / PR #81 · Regel-Fix L1 (Teil) und Paket kleiner Regel-Fixes

- **Ziel:** Kemals Auftrag vom 18.12. nachts: Regel-Fixes haben Vorrang, bis die Lückenliste abgearbeitet ist.
  Dieser PR schließt L1 teilweise und die kleineren Lücken L5, L10, L13–L24 (Teile), L27, L28, L30, L31, L34–L36.
- **Versucht:** L1: Reaktionsfenster auf Entfernungszauber mit Konter des Zaubernden, Ziele beim Spielen fest
  (327–340, 813). L10: Auslöser "when I defend" und "when I attack or defend" (466.2.c). L5/L30: ACTION/REACTION-
  Fähigkeiten und QUICK-DRAW-Ausrüstung im Showdown. L13–L22: Kosten verdeckter Karten, Heilung und Kontrolle nach
  dem Kampf, Zähler je Zug, Burn-out-Schleife, Sieg nur mit mehr Punkten. L23/L24/L27/L28/L31/L34–L36: SHIELD/ASSAULT
  addieren, Stun ohne Bewegungsverbot, REPEAT, Untergrenze bei −X Might, umkämpft durch Effekt-Ankunft, kein Cleanup
  während der Auflösung, Zielort verdeckter Zauber, Token-Eigenschaften, DISARM. Gemeinsam gemessen, um ~3 h
  Rechenzeit zu sparen. 49 neue Tests in vier Dateien, die Regeltests schlagen auf dem alten Code fehl.
  Kleine nötige Begleitänderungen außerhalb der Engine: Parser-Auslöser "defend"/"attack or defend" in
  `effects.py` (ohne sie wirkt L10 nicht), Flag `min1` an den Shrink-Mustern (L27) und `GreedyBot.showdown` kann Fähigkeiten und QUICK-DRAW wählen
  (ohne sie wirken L5/L30 nicht).
- **Nicht funktioniert:** L29 (Phasen-Auslöser) verworfen: nur 2 von 13 Karten bekämen Effekte, beide ohne ihre
  Bedingung, das wäre falscher als vorher. Ein Absturz in vollen Partien (DEFLECT wurde in Nutzbarkeitsprüfungen
  bezahlt) wurde im Review gefunden und behoben.
- **Messwerte:** `10a0bd6` → `cb68c46` (LookaheadBot, 40 Partien): Matchup-r +0,23 / +0,23 → +0,25 / +0,24,
  MAE 20,7 / 21,3 → 19,0 / 19,2, Feld-r +0,41 / +0,43 → +0,44 / +0,45, Spearman +0,38 / +0,51 → +0,44 / +0,48,
  Crossval-Skill Simulation +3,6 / +1,9 % → +4,8 / +4,3 %, Stärke + Simulation +2,9 / +1,4 % → +4,1 / +3,6 %.
  Alte Übernahmeregel ebenfalls erfüllt. Gold-Set 12/40, 3/20 → 12/40, 4/20. Die Simulation bleibt kreuzvalidiert
  nur knapp über 50 % und hat keine belastbare Vorhersagekraft für Matchups.
- **Offene Fragen:** volle Chain mit Priorität (L1 Rest, #82), Schadensverteilung und Zielwahl (L8, L11, L12: Bot),
  Phasen-Auslöser und Besitzer/Kontrolleur (L29, L32: Parser), L25/L26/L37 gering.

## 2026-12-18 · #75 / PR #80 · Regel-Fix L4 + L33: Schlachtfeld-Fähigkeiten, Schlachtfeld zufällig aus drei

- **Ziel:** Lücke L4 (170.8–170.10, 190.6: Schlachtfelder haben Fähigkeiten, `Battlefield.card` war wirkungslos)
  und L33 (487.5: jeder Spieler spielt ein zufälliges seiner drei Schlachtfelder, vorher immer das erste).
- **Versucht:** `riftbound/battlefields.py` mit 22 Schlachtfeldern (Kartentexte wörtlich hinterlegt) und Haken in
  `engine.py`; `Deck.battlefields` aus den Turnierlisten. 30 Tests in `tests/test_regel_schlachtfelder.py`
  (schlagen auf altem Code fehl). Zwei Code-Reviews eingearbeitet (u. a. Fortified Position beim Verteidigen und nur
  "this combat", Zugende-Haken für beide Spieler).
- **Nicht funktioniert:** Die erste Messung wurde vor der Kreuzvalidierung durch einen Neustart des Containers
  abgebrochen (keine Datei geschrieben) und neu gestartet; die Seed-Werte waren identisch.
- **Messwerte:** `7f23cce` → `10a0bd6` (LookaheadBot, 40 Partien): Matchup-r +0,23 / +0,23 unverändert, MAE 21,6 / 21,5 →
  20,7 / 21,3, Feld-r +0,39 / +0,42 → +0,41 / +0,43, Spearman +0,42 / +0,46 → +0,38 / +0,51, Crossval-Skill Simulation
  +3,7 / +2,3 % → +3,6 / +1,9 %. Gold-Set unverändert 12/40, 3/20. Alte Übernahmeregel verletzt (Seed 1 Spearman
  −0,04), nach der Regel für Regel-Fixes kein Veto. L33 ändert die Schlachtfeld-Auswahl und damit auch den Zufall je
  Seed; die Wirkung von L4 und L33 ist nicht getrennt gemessen. Die Simulation hat weiter keine belastbare
  Vorhersagekraft für Matchups.
- **Offene Fragen:** Die übrigen Schlachtfelder (ca. 1/3 der Plätze in Turnierlisten) haben noch keine Wirkung.

## 2026-12-18 · #74 / PR #79 · Regel-Fix L9: kein Spielfenster am Zugende

- **Ziel:** Lücke L9 beheben: Im Neutral Open spielt nur der aktive Spieler (316.5.b), außerhalb der Main Phase
  läuft das Spiel ohne Chain weiter (335). Die Engine gab dem nicht aktiven Spieler am Zugende ein eigenes
  Fenster, in dem er REACTION-Zauber (vor allem Ziehzauber) gratis spielen konnte.
- **Versucht:** Fenster in `end_turn` entfernt, dazu die nur dafür genutzten `end_of_turn_options` und
  `GreedyBot.end_of_turn`. Test `tests/test_regel_zugende.py` (schlägt auf altem Code fehl).
- **Nicht funktioniert:** nichts.
- **Messwerte:** `41b11bc` → `7f23cce` (LookaheadBot, 40 Partien): Matchup-r +0,20 / +0,20 → +0,23 / +0,23,
  MAE 21,5 / 21,6 → 21,6 / 21,5, Feld-r +0,40 / +0,42 → +0,39 / +0,42, Spearman +0,45 / +0,45 → +0,42 / +0,46,
  Crossval-Skill Simulation +1,5 / +1,6 % → +3,7 / +2,3 %, Stärke + Simulation +1,0 / +1,0 % → +3,1 / +1,7 %.
  Gold-Set unverändert 12/40, 3/20. Alte Übernahmeregel ebenfalls erfüllt. Die Simulation hat weiter keine
  belastbare Vorhersagekraft für Matchups.
- **Offene Fragen:** keine.

## 2026-12-18 · #63 · Abdeckungsprüfung der Lückenliste gegen das ganze Regelwerk

- **Ziel:** Kemals Auftrag "die gesamten Riftbound-Regeln lernen und verstehen": prüfen, ob die Lückenliste
  alle Kapitel der Core Rules abdeckt.
- **Versucht:** `regel-pruefer` hat alle Kapitel (000–832) mit Liste und Code abgeglichen; Rules Hub zeigt
  weiter die Fassung vom 2026-10-09.
- **Nicht funktioniert:** nichts; Zeilennummern der alten Einträge sind veraltet (vermerkt).
- **Messwerte:** keine (nur Doku).
- **Offene Fragen:** Pflicht-Zusatzkosten (356.2.a) und Regelprüfung je Legende noch offen.

## 2026-12-18 · #70 / PR #76 · Regel-Fix: Ausrüstung bleibt, Entfernung trifft Basis-Einheiten (L6 + L3)

- **Ziel:** Lücken L6 und L3 aus `reports/regel-luecken.md` nach der Übernahmeregel für Regel-Fixes beheben.
  L6: Verlässt eine Einheit das Spielfeld, lösen sich angehängte Karten und bleiben im Spiel (719.5), nicht-DEPLOY-
  Ausrüstung geht zur Basis (459.1), Zustand bleibt (460). L3: "a unit" ist nicht auf Schlachtfelder beschränkt (191.3.a).
- **Versucht:** `_detach_gear` in allen Wegen vom Spielfeld (Tod, Rückhand, Verbannen, ins Deck, Blink); DEATHKNELL-
  Text angehängter Ausrüstung wirkt beim Tod der Einheit weiter (136). Entfernung ohne Ortsangabe (kill, damage,
  bounce, banish, tuck, damage_split, might_damage) erreicht die Basis, wenn an Schlachtfeldern kein Ziel steht;
  Parser setzt nur Ortsflags (`bf_only` für "at a battlefield"/"here"/"there", `base_only` für "in a base"),
  Parser-Ausgabe sonst identisch (1164 Karten geprüft). 20 Tests, 17 davon schlagen auf dem alten Code fehl.
  code-reviewer: "there" im Treffer, Angebotsprüfung mit Might-Grenze und DEATHKNELL nachgebessert.
- **Nicht funktioniert:** erster Messlauf brach durch einen Neustart der Cloud-Umgebung ohne Ergebnis ab, neu
  gestartet (keine Wiederholung einer fertigen Messung). `_fx_damage_all` bleibt auf Schlachtfeldern: alle Karten
  mit "all enemy units" sind ortsbeschränkt.
- **Messwerte:** Ausgang `7a10aeb` → `41b11bc` (LookaheadBot, 40 Partien): Seed 1 Matchup-r +0,19 → +0,20, MAE
  22,5 → 21,5, Feld-r +0,39 → +0,40, Spearman +0,38 → +0,45; Seed 2 Matchup-r +0,19 → +0,20, MAE 22,5 → 21,6,
  Feld-r +0,43 → +0,42, Spearman +0,44 → +0,45; Crossval-Skill Simulation +1,2 % / +1,2 % → +1,5 % / +1,6 %,
  Stärke + Simulation +0,8 % / +0,7 % → +1,0 % / +1,0 %. Auch die alte Übernahmeregel wäre erfüllt.
  Gold-Set unverändert 12/40 und 3/20.
- **Offene Fragen:** Zielwahl bleibt Faustregel (Schlachtfeld zuerst, L11). Gelöste Ausrüstung kann mangels
  Equip-Aktivierung kaum neu angelegt werden (nur WEAPONMASTER).

## 2026-12-17 · #65 / PR #73 · Eigene Übernahmeregel für Regel-Fixes

- **Ziel:** Kemals Entscheidung festhalten: Regel-Fixes aus `reports/regel-luecken.md` werden nach Regeltreue
  übernommen (Regelzitat, fehlschlagende Tests auf altem Code, Gold-Set nicht schlechter, Messung berichtet
  ohne Veto). Alte Übernahmeregel bleibt für Bot, Parser und Heuristiken.
- **Versucht:** Regel in `CLAUDE.md` und Skill `sim-verbessern` eingetragen, `ROADMAP.md` (Kopfzeile,
  Nächster Schritt #70) aktualisiert. Den Code aus PR #68 (L2 + L7) neu zu übernehmen entfiel: PR #68 ist
  seit 17.12. 20:39 schon auf `main` (Messbasis `7a10aeb`), ebenso ROADMAP-PR #66; beide lassen sich daher
  nicht mehr als überholt schließen.
- **Nicht funktioniert:** nichts.
- **Messwerte:** keine neue Messung; für L2 + L7 gilt `results/messung_7a10aeb.json` (#68). Gold-Set auf
  `main` unverändert 12/40 / 3/20.
- **Offene Fragen:** keine.

## 2026-12-17 · #65 / PR #68 · Regel-Fix SHIELD/ASSAULT beim Sterben, Kampfsieg nur ohne Patt (verworfen)

- **Ziel:** Lücken L2 und L7 aus `reports/regel-luecken.md` beheben: SHIELD/ASSAULT und Legenden-Kampfboni
  zählen auch dafür, ob eine Einheit stirbt (807.1.c, 814.1.c, 467.2.c.2); "When I win a combat" nur,
  wenn eine Seite allein übrig ist (468.3.a/d).
- **Versucht:** `combat_might()` in `engine.py`, genutzt von `combat_power`, `_assign` und `_lethal` im
  Kampf; `win_combat` nur bei alleinigem Überleben. 9 Tests in `tests/test_regel_kampf.py` (5 schlagen
  auf dem alten Code fehl). code-reviewer: Code korrekt, empfohlene Tests ergänzt. Erste Messdatei für
  `main` (`a34a18b`) erstellt; Werte identisch mit der Messbasis `cf79be0`.
- **Nicht funktioniert:** Übernahmeregel verletzt, Änderung verworfen. Die regelrichtige Kampflogik
  verschlechtert den MAE auf Seed 2 um 0,8 Pkt. Vermutung: andere Lücken (keine Chain, Entfernung ohne
  Basis-Ziele) gleichen die fehlende SHIELD-Wirkung bisher aus. Beide Messungen liefen parallel in der
  Cloud (je ca. 6,5 h statt 2,5 h).
- **Messwerte:** Ausgang `a34a18b` → Fix `7a10aeb` (LookaheadBot, 40 Partien):
  Seed 1 Matchup-r +0,22 → +0,19, MAE 22,2 → 22,5, Feld-r +0,41 → +0,39, Spearman +0,39 → +0,38;
  Seed 2 Matchup-r +0,21 → +0,19, MAE 21,7 → **22,5**, Feld-r +0,43 → +0,43, Spearman +0,44 → +0,44;
  Crossval-Skill Simulation +2,4 % / +1,3 % → +1,2 % / +1,2 %, Stärke + Simulation +1,8 % / +0,7 % → +0,8 % / +0,7 %.
- **Offene Fragen:** Die Übernahmeregel verwirft hier eine nachweislich regelrichtige Änderung. Ob
  Regel-Fixes künftig gebündelt gemessen oder nach Regeltreue statt Messwert übernommen werden,
  entscheidet Kemal.

## 2026-12-17 · #50 · Ehrliche Parser-Kennzahl: Gold-Set (60 Karten)

- **Ziel:** Die Abdeckungszahl durch eine Kennzahl ersetzen, die misst, ob Karten richtig gespielt werden (Kemals Auftrag nach #49).
- **Versucht:** Gold-Set aus je 20 Karten Origins, Vendetta und Radiance (zurückgehalten), reproduzierbar nach
  Effekttypen gestreut (`gold/auswahl.py`). Je Karte ein Verhaltenstest laut Kartentext (`gold/karten.py`, Spieltisch
  ohne Legenden-Fähigkeiten in `gold/harness.py`). `regel-pruefer` prüfte alle 60 Tests: 55 sofort ok, 5 korrigiert
  (Gegner-Zauber im fremden Zug nur mit REACTION, Equip als eigene Fähigkeit, eindeutig vorteilhafter Abwurf bei Zed,
  Treasure Trove exakte Runenzahl) und nachgeprüft. `scripts/gold_set.py` mit CI-Ratsche (Anzahl je Gruppe und Namen
  der korrekten Karten). Ehrliche Zählung in `parser_coverage.py`: Teiltreffer, weggelassene "if"-Bedingungen,
  Platzhalter, verworfene Wirkungen und Effekte ohne Engine-Handler zählen nicht; Keyword-Zeilen zählen mit.
  In `effects.py` nur Zählung ergänzt (`Script.saetze`); Parse-Ergebnisse für alle Karten nachweislich unverändert.
- **Nicht funktioniert:** Der Push auf eigene Branches für die Nacht-PRs ist vom Auto-Modus gesperrt, bis Kemal ihn im
  Thread freigibt; Commits liegen lokal und als Patches in den Projektdateien. Command: Attack ist in den Kartendaten
  als Gear geführt, laut riftboundfaq.com ein Spell (Datenfehler, nicht korrigiert).
- **Messwerte:** Gold-Kennzahl (Ausgangswert, `results/gold_c7a9fca.json`): bekannte Sets 12/40 (30 %),
  Radiance 3/20 (15 %). Ehrliche Abdeckung Turnierlisten 66,3 % (alte Zählung 90,9 %), je Karte 44,5 % (63,5 %).
  Keine Engine-Änderung, deshalb keine Lookahead-Messung. pytest 169 → 176.
- **Offene Fragen:** Zielwerte für Stufe 2 (Vorschlag: Radiance ≥ 70 %, bekannte ≥ 80 %) bestätigen. Kartentyp von
  Command: Attack in den Daten korrigieren (eigenes Issue)?

## 2026-12-17 · #49 · Rückwärtstest Stufe 2 (Parser auf unbekanntem Set)

- **Ziel:** Prüfen, wie gut der Parser ein Set versteht, das er nie gesehen hat (Kemals Auftrag, vor weiteren Parser-Runden).
- **Versucht:** Radiance herausgenommen, `effects.py` auf `d55893b` (vor Parser-Runde 1) zurückgesetzt, nur im lokalen
  Branch `rueckwaertstest-stufe2` (`bbd45d8`). Neues Skript `scripts/rueckwaertstest.py` lädt den alten Parser aus Git,
  misst die Abdeckung je Karte, ordnet nicht erkannte Sätze Effekttypen zu und zieht 20 Karten (Seed 2026), die
  `regel-pruefer` gegen die Kartentexte prüfte. Keine Änderung an `engine.py`.
- **Nicht funktioniert:** Einen Stand ganz ohne Radiance gibt es im Repo nicht (Übergabe-Commit stammt aus der Radiance-Zeit);
  `d55893b` ist die beste Näherung. Die Abdeckungszahl erwies sich als unzuverlässig: Sätze werden still verworfen,
  Teiltreffer zählen als verstanden.
- **Messwerte:** Abdeckung je Karte Radiance 44,3 % gegen bekannte Sets 45,9 % (alter Parser); heute 55,8 % gegen 65,0 %.
  Stichprobe: 0 von 20 korrekt ausgeführt (alter Parser), 1 von 20 (heute). 8 bzw. 12 der 20 gelten laut Zählung als voll
  verstanden und sind trotzdem falsch. Häufigste nicht erkannte Typen: Bewegen/Zurückholen 16, Keyword vergeben 15,
  Zielwahl 12, Schaden 10, Might/Buff 10. Bericht: `results/rueckwaertstest_stufe2.md`.
- **Offene Fragen:** Zählung so ändern, dass verworfene Sätze und nie abgefragte statische Schlüssel als Lücke zählen
  (eigener PR)? Feste Prüfmenge geprüfter Karten als Maßstab für Parser-Runden statt der Abdeckung?
## 2026-12-17 · #63 / PR #64 · Engine gegen offizielle Core Rules prüfen

- **Ziel:** Offizielle Core Rules als verbindliche Quelle ins Repo, dann die ganze `engine.py` dagegen
  prüfen und eine Lückenliste anlegen (Kurswechsel Kemal: keine Parser-Runden mehr). Nur Analyse.
- **Versucht:** Aktuelles Core-Rules-PDF aus dem Rules Hub (Stand 2026-10-09, 142 Seiten) unverändert
  plus Textfassung nach `docs/regeln/`, Verweis in `CLAUDE.md`, `regel-pruefer` liest jetzt die lokale
  Fassung. Zwei `regel-pruefer`-Durchgänge über die ganze `engine.py` (Ablauf/Chain/Scoring und
  Kampf/Einheiten/Keywords), Kernbefunde von Hand im Code und Regeltext nachgesehen.
  Ergebnis: `reports/regel-luecken.md`, 26 Einträge. Alle fünf Kandidaten bestätigt (Chain/Priorität,
  Zielwahl, Schadensverteilung, `Battlefield.card`, win_combat bei Patt `engine.py:1906`). Neu und
  vermutlich gewichtig: SHIELD/ASSAULT zählen beim Sterben nicht mit, Entfernung trifft nie Einheiten
  in der Basis, angelegte Ausrüstung geht beim Tod in den Abfall, Spielfenster am Zugende für den
  nicht aktiven Spieler.
- **Nicht funktioniert:** Der PDF-Host war im Cloud-Netzwerk gesperrt; nach Kemals Freigabe
  (`cmsassets.rgpub.io`, `playriftbound.com`) ging der Download.
- **Messwerte:** keine (reine Doku, kein Engine-Code).
- **Offene Fragen:** Auswirkungen sind Vermutungen; jede Behebung braucht eigene Messung nach der
  Übernahmeregel. Ob `card.power` nach Domänen aufgeteilt vorliegt (L26), ist ungeprüft.

## 2026-12-17 · #58 / PR #59 · Deck-Baukasten ohne Simulation

- **Ziel:** Notfallplan für Legacy (Januar): Karten mit der Effizienz-Kurve (#51) bewerten und je
  Legende ein Deck vorschlagen; Rückwärtstest auf Radiance gegen echte Turnierdecks.
- **Versucht:** `scripts/deck_baukasten.py`: Wert = Effizienz-Überschuss (Kurve ohne Radiance
  gelernt). Deckregeln: 39 + Champion, max. 3 Kopien, nur Domänen der Legende, Signature nur
  eigener Champion und max. 3, Bannliste. Kostenkurve vorab festgelegt (0–2: 12, 3: 9, 4: 8, 5: 5,
  6+: 5, mind. 16 Einheiten), gieriger Bau mit je 3 Kopien. Rückwärtstest für 52 Legenden mit
  mind. 3 Decks: Überlappung mit den mittleren Kopien der echten Decks, dazu Trefferquote und
  Abdeckung der Radiance-Karten (echt = in mind. 25 % der Decks). Baselines mit gleichem Bau:
  Might/Kosten und Zufall (20 Decks, Seed 1). Einmal ausgewertet, danach nichts nachgestellt.
- **Nicht funktioniert:** Der Baukasten schlägt die Baselines **nicht**. Mittel über 52 Legenden:
  Überlappung Effizienz 5 %, Might/Kosten 5 %, Zufall 6 %; Radiance-Trefferquote 11 % / 21 % / 11 %;
  Radiance-Abdeckung 7 % / 9 % / 6 %. Effizienz liegt nur bei 11 von 52 Legenden in der Überlappung
  vor beiden Baselines (Gleichstand zählt nicht als besser). Die Trefferquote hat kleine Nenner
  (im Mittel 2 bzw. 3,7 vorgeschlagene Radiance-Karten), der Abstand 21 % zu 11 % ist also verrauscht. Gründe (vermutet): Der Effizienz-Überschuss sagt die Spielrate kaum voraus
  (#51: Spearman +0,18 auf Radiance), der Pool je Legende ist groß (~290 Karten), echte Decks bauen
  um Synergien und Legenden-Mechaniken, die die Kurve nicht sieht.
- **Messwerte:** `results/deck_baukasten_2062773.{json,md}`. Keine Simulation, keine Engine-Messung.
- **Offene Fragen:** Als Notfallplan für Legacy taugt der Baukasten so nicht; besser wäre, ab dem
  ersten Turnierwochenende die echten Listen per Meta-Radar zu nutzen. Ein Baukasten müsste von
  der Konsens-Liste der Legende ausgehen und nur einzelne neue Karten tauschen (Stufe 3, #14),
  statt ein Deck von null zu bauen.

---

## 2026-12-17 · #56 / PR #57 · Simulator-Diagnose: Wie viele Karteneffekte wirken?

- **Ziel:** In 20 simulierten Partien mit Top-Decks zählen, wie oft ein Karteneffekt laut Text
  hätte auslösen müssen und wie oft die Engine ihn ausführt; prüfen, ob das den Befund
  "Sim zählt nur Might" erklärt. Nur Analyse, `engine.py` unverändert.
- **Versucht:** `scripts/sim_diagnose.py`: LookaheadBot, die 5 meistgespielten Legenden
  (Vex, Nasus, Kai'Sa, Irelia, Lillia) mit ihrem bestplatzierten Turnierdeck, jedes Paar zweimal
  mit getauschten Plätzen (Seed 1). Zählwerk per Monkeypatch nur in der echten Partie, nicht in
  den Vorausrechnungen des Bots. "Erwartet" kommt aus einer eigenen Text-Erkennung der Auslöser
  (unabhängig vom Parser); "ausgelöst" heißt: beim Abarbeiten der Karte wurde mindestens ein
  Effekt-Handler der Engine wirklich aufgerufen.
- **Nicht funktioniert:** Erste Fassung (`2856cc5`, verworfen; Funde von code-reviewer) zählte
  gekonterte Zauber als ausgelöst (32 Konter), wertete nur aus, ob der Parser einen Effekt
  liefert (nicht, ob er aufgerufen wird), und verwechselte "When I move from" mit "When I move".
  Grenzen der jetzigen Fassung: "ausgelöst" sagt nicht, ob der Effekt richtig wirkt (Gold-Set
  #50: 12/40 bekannte und 3/20 Radiance-Karten korrekt). Statische Sätze (25 % der Effekt-Sätze
  der Decks), Fähigkeiten und Auslöser ohne Engine-Ereignis (4 %, z. B. "When I become
  exhausted"; teils über Sonderregeln abgebildet) sind nicht im Nenner.
- **Messwerte:** `results/sim_diagnose_95a774d.{json,md}`. 344 Gelegenheiten, 326 ausgelöst (95 %);
  Zauber 258 von 291 Effekt-Sätzen (89 %). Einzige deutliche Lücke: Tod-Auslöser 8 von 25
  (Scuttle Crab: DEATHKNELL-Satz wird still verworfen, 0 von 17). Häufigste aufgerufene Effekte:
  Ziehen 157, Schaden 36, Might − 32, Token 32, Might + 29. Keine Engine-Messung (nichts in `riftbound/`).
  Die Simulation hat weiterhin keine Vorhersagekraft für Matchups (kreuzvalidiert).
- **Offene Fragen:** "Sim zählt nur Might" lässt sich **nicht** mit Effekten erklären, die gar
  nicht auslösen: Fast alle gemessenen Auslöser werden aufgerufen. Wahrscheinlicher: Effekte
  wirken falsch oder zu schwach (Gold-Set: ein Viertel korrekt), statische Effekte fehlen, und
  der Bot bewertet Stellungen vor allem nach Might. Nächster Schritt dazu: Gold-Fehler nach
  Effektart auswerten. 20 Partien mit 5 Decks sind eine kleine Stichprobe.

---

## 2026-12-17 · #54 / PR #55 · Effekt-Inventur aller Sets

- **Ziel:** Alle Kartentexte Effekttypen zuordnen; Häufigkeit, Anteil im neuesten Set,
  Gold-Abdeckung; daraus eine Reihenfolge für künftige Parser-Runden. Nur Analyse.
- **Versucht:** `scripts/effekt_inventur.py`: 963 spielbare Karten (ohne Promo, Runen,
  Schlachtfelder, Legenden), Sätze ohne Erinnerungstext und Keyword-Zeilen, 25 Effekttypen per
  Stichwort auf den Effektteil (Auslöser "When I move, ..." und Kosten "exhaust: ..." abgetrennt;
  ein Satz kann mehrere Typen haben). Lücke = Sätze, die der Parser selbst als nicht verstanden
  meldet. Priorität = Mittel aus Anteil der Karten mit Lücke über alle Sets und im neuesten Set.
  Gold-Liste (#50) aus dem Stufe-2-Thread (`/mnt/project-files/nachtplan/gold_karten.json`,
  60/60 Karten gefunden; liegt noch nicht im Repo).
- **Nicht funktioniert:** Erste Fassung (`90cbf08`, verworfen) zählte jedes "Might" als Buff
  und Auslöser/Kosten als Effekt (Fund von code-reviewer); Bewegen und Erschöpfen waren dadurch
  überschätzt. Die Lücke bleibt eine Untergrenze (laut #49 erkennt die Zählung viele falsch
  ausgeführte Sätze nicht). 183 Karten (19 %) haben einen Satz ohne Typ ("Sonstiges", ohne Rang),
  meist Regelausnahmen einzelner Karten.
- **Messwerte:** `results/effekt_inventur_cd29346.{json,md}`. Reihenfolge: 1 Might/Buff
  (53 Karten mit Lücke, davon 7 RAD), 2 Karte aus anderer Zone spielen (26/10),
  3 Ablage/Recyceln/Abwerfen (39/7), 4 Schaden (39/6), 5 Bewegen (35/6), 6 Zielwahl (38/5).
  Gold-Abdeckung: Buff 10, Ablage 11, Schaden 5, Bewegen 5, aus anderer Zone spielen 4,
  Kopieren/Tauschen und Konter 0. Keine Engine-Messung (nichts in `riftbound/` geändert).
- **Offene Fragen:** Aufgabe 3 zielt auf Schaden (in #49 häufigster Typ, dort nach erstem
  Treffer gezählt). Hier liegt Schaden auf Rang 4, knapp hinter Buff, "aus anderer Zone spielen"
  und Ablage (Prioritäten 5,2 / 4,9 / 4,5 / 4,2 %, also eng beieinander). Schaden bleibt eine
  vertretbare Wahl; danach Buff. "Aus anderer Zone spielen" ist im Gold-Set mit 4 Karten dünn.

---

## 2026-12-17 · #51 / PR #52 · Karten-Bewertung ohne Simulation

- **Ziel:** Neue Karten ohne Engine einschätzen: Effizienz-Kurve aus älteren Sets, Bewertungsmodell
  auf Turnierdecks, Test auf dem neuesten Set (Radiance) gegen die Baseline Might/Kosten.
- **Versucht:** `scripts/karten_bewertung.py` (nur Python-Standardbibliothek, kein `riftbound/`).
  Merkmale per Regex aus dem Galerie-Text (33 Schlüsselwörter, 18 Effekte wie Ziehen, Schaden,
  Töten, Rückhand, Token, Konter). Effizienz-Kurve: Ridge-Regression Kosten (Energie + Power) auf
  Effekte, je Kartentyp; Überschuss = erwartete − echte Kosten. Zielgröße: Spielrate = Anteil der
  249 Turnierdecks mit passenden Domänen (Signature nur eigener Champion), die die Karte führen;
  mindestens 5 mögliche Decks, Bannliste ausgelassen. Modell: Ridge auf Überschuss, Kosten,
  Might/Kosten, Seltenheit und allen Merkmalen; λ per Leave-one-set-out über OGN/SFD/UNL/VEN.
  Kriterium "klar geschlagen" vorab festgelegt (Bootstrap-95-%-KI der Spearman-Differenz > 0 für
  alle Karten und für Einheiten), Radiance erst nach Festlegung einmal ausgewertet.
- **Nicht funktioniert:** Die Baseline wird **nicht klar geschlagen**. Auf Radiance: alle Karten
  Modell +0,07 vs. Baseline +0,14 (KI der Differenz −0,35 bis +0,20); nur Einheiten +0,28 vs. +0,14
  (KI −0,17 bis +0,44). Auf den älteren Sets (Leave-one-set-out) lag das Modell überall vorn
  (+0,12 bis +0,32 vs. −0,16 bis −0,05), auf Radiance hält das nicht. Gründe (vermutet):
  Signature-Karten und Domänenzahl dominieren das Modell (Last Caress Platz 1, 0 von 7 Decks);
  die meistgespielten Radiance-Karten (Bedeviling Stranger, The Empyrean, Trifarian Captain,
  The Good Stuff) haben Effekte, die die Regex-Merkmale nicht erfassen. Die Spell-Kurve ist schwach
  (r = +0,56 zu echten Kosten; Einheiten +0,92, Ausrüstung +0,82), einige Preise sind unplausibel
  (Reaction billiger, Ziehen bei Zaubern fast gratis), weil Merkmale kollinear sind. Datenlage:
  Turnierlisten gibt es nur aus dem Radiance-Meta, also "ältere Karten im aktuellen Meta", nicht
  Decks aus früheren Meta-Phasen.
  Datenfehler (Review, nach der Auswertung): 11 Radiance-Karten haben im Galerie-Export keine
  Domänen, galten als für alle Decks spielbar und landeten beim Modell ganz unten. Das begünstigte
  das Modell: ohne sie +0,00 gegen +0,13 (Baseline). Code lässt solche Karten jetzt aus; Radiance
  wird damit nicht neu ausgewertet (erste Auswertung zählt). Ebenfalls nicht erfasst: das
  `effect`-Feld von Ausrüstung (verliehene Schlüsselwörter).
- **Messwerte:** Ergebnisdatei `results/karten_bewertung_5a78ce5.{json,md}` (Commit `5a78ce5`).
  Effizienz-Überschuss allein: Radiance +0,18 (alle) / +0,22 (Einheiten), besser als das volle
  Modell auf allen Karten, aber ebenfalls ohne gesicherten Abstand. Keine Engine-Messung nötig
  (kein `riftbound/` geändert). `pytest -q` 180 → 194 passed.
- **Offene Fragen:** Lohnt eine zweite Runde mit Merkmalen aus dem Parser (`effects.py`) statt
  Regex und mit Spielraten aus früheren Meta-Phasen (Browser-Export älterer riftdecks-Turniere,
  lokal bei Kemal)? Die erste Auswertung zählt; eine neue Fassung muss auf dem nächsten Set
  (Legacy, ab 29.01.2027) getestet werden, nicht noch einmal auf Radiance.

---

## 2026-12-17 · PR #48 · Übernahmeregel, Messdateien, Review-Pflicht

- **Ziel:** Engine-/Parser-Änderungen strenger und nachvollziehbar übernehmen (Vorgaben Kemal).
- **Versucht:** `CLAUDE.md`: Übernahmeregel (Lookahead, Seed 1+2, Korrelationen max. −0,03,
  MAE max. +0,5, erste Messung zählt), Messdateien, Review-Pflicht, max. 2 Parser-Runden je PR,
  Stand-Tabelle durch eine Messbasis mit Hash `cf79be0` ersetzt. `scripts/messung.py` schreibt
  `results/messung_<hash>.json`, verweigert Nachmessen und ungespeicherten Code, prüft mit
  `--basis` die Übernahmeregel. CI-Workflow `PR-Regeln` mit `scripts/check_pr_review.py`.
  Skill `sim-verbessern` und Subagent `code-reviewer` angepasst. Teil A aus
  `PROJEKT_RIFTBOUND_AI.md` entfernt.
- **Nicht funktioniert:** Erste Fassung von `messung.py` lud `--basis` erst nach der 2,5-h-Messung;
  bei falscher Basis wäre die Prüfung wegen der Nachmess-Sperre verloren gewesen (Fund von
  code-reviewer). Behoben: Basis wird vorher geprüft, `--vergleiche` vergleicht zwei Dateien. Für `cf79be0` gibt es noch keine Messdatei: Der nächste
  Engine-PR misst den Ausgangswert auf `main` neu und committet ihn.
- **Messwerte:** keine Engine-Änderung. Probelauf `messung.py --schnell --ohne-crossval`
  liefert dieselben Greedy-Werte wie bisher dokumentiert (Seed 1: +0,22 / 22,0 / +0,34 / +0,37; Seed 2: +0,20 / 21,6 / +0,34 / +0,38).
- **Offene Fragen:** Die Toleranz −0,03 gilt hier auch für Feld-r, Spearman und den
  Crossval-Skill (Lesart von "keine Gesamtzahl"). `## Review` ist Pflicht nur für PRs, die
  `riftbound/` oder `scripts/` ändern (wie beim Arbeitslog).

---

## 2026-12-17 · PR #47 · Arbeitslog als feste Regel

- **Ziel:** Jede abgeschlossene Aufgabe nachvollziehbar festhalten, auch Fehlschläge.
- **Versucht:** Regel in `CLAUDE.md` (Arbeitsregeln + Aufbau) aufgenommen, diese Datei mit
  Vorlage angelegt, Schritt "Dokumentieren" im Skill `sim-verbessern` ergänzt.
  CI-Job `arbeitslog` (`scripts/check_arbeitslog.py`, 6 Tests): PR wird rot, wenn er
  `riftbound/` oder `scripts/` ändert, aber keine neue `## `-Überschrift im Arbeitslog hinzufügt.
- **Nicht funktioniert:** nichts.
- **Messwerte:** keine (kein Engine-/Bot-Code berührt); `pytest -q` 163 → 169 passed.
- **Offene Fragen:** keine. Frühere Aufgaben (#38 bis #45) unten nachgetragen, aus den PR-Texten.

---

*Nachgetragene Einträge (16.12.2026, aus den PR-Beschreibungen zusammengefasst).*

## 2026-12-16 · #42 / PR #44 · Stärkere Bots (alle verworfen)

- **Ziel:** Bessere Bot-Spielweise soll die Matchup-Vorhersage heben.
- **Versucht:** 1. Showdown-Reaktionen vorausrechnen, 2. Konter vorausrechnen, 3. Bewertungsgewichte per Self-Play (`scripts/tune_weights.py`, 400 Partien je Test).
- **Nicht funktioniert:** Alle drei. 1: Matchup-r S2 schlechter, Crossval S2 negativ. 2: Feld-r S1 bricht ein. 3: Keine Halbierung/Verdopplung gewinnt über 52,2 %, Gewichte lokal optimal. Folgerung: Bot-Spiel hebt die Matchup-r nicht über ~0,2.
- **Messwerte** (Lookahead, 40 Partien, S1 / S2): Basis Matchup-r +0,20 / +0,17, Feld-r +0,39 / +0,41; Var. 1 +0,19 / +0,14; Var. 2 +0,18 / +0,18, Feld-r +0,29 / +0,41. Patches in `stufe1-patches/42_*.patch`.
- **Offene Fragen:** Wo liegt der Hebel, wenn nicht im Bot? (Regeln/Parser oder Datenrauschen)

## 2026-12-16 · #43 / PR #45 · Parser-Runde 7

- **Ziel:** Neue Sets ohne Turnierlisten besser verstehen (Abdeckung je Karte).
- **Versucht:** Kartentypen/Tags, Stammes-Effekte, Empowered-Keywords nur im Empowered-Zustand, Kampfregeln (Ezreal, Caitlyn), bedingte Might, weitere Varianten.
- **Nicht funktioniert:** Fehler gefunden und behoben: "I enter ready if …" galt immer. Kreuzvalidierung aus Zeitgründen nicht neu gemessen.
- **Messwerte** (Lookahead, 40 Partien, S1 / S2): Matchup-r +0,21 → +0,22 / +0,20 → +0,21; Spearman +0,35 → +0,39 / +0,46 → +0,44. Abdeckung je Karte 62,1 → 63,5 %, Turnierlisten 90,5 → 90,9 %. Im Rauschen.
- **Offene Fragen:** Weg zu 80 % Abdeckung je Karte (#43 offen).

## 2026-12-16 · #11 / PR #40 · Ausrüstungs-Effekte beim Verlassen des Spielfelds

- **Ziel:** Regelgetreue DEATHKNELL-Effekte von Ausrüstung (Kemals Entscheidung).
- **Versucht:** `_remove_gear` löst `death`-Effekte aus, Sprite Fountain `repeat_play`.
- **Nicht funktioniert:** Fehler gefunden und behoben: zerstörte gegnerische Ausrüstung lag doppelt im Ablagestapel.
- **Messwerte** (Greedy, S1 / S2): MAE 22,4 → 21,5 / 22,2 → 21,2; Feld-r +0,31 → +0,30 / +0,29 → +0,27 (Rauschen). Abdeckung 90,0 → 90,5 %.
- **Offene Fragen:** keine.

## 2026-12-16 · #37 / PR #41 · LookaheadBot als Messbot

- **Ziel:** Messbasis mit stärkerem Bot.
- **Versucht:** Messung auf LookaheadBot, 40 Partien umgestellt; `scripts/messung.py`.
- **Nicht funktioniert:** Matchup-Vorhersage kaum besser; volle Messung dauert gut 2,5 h statt geschätzt 15 Min. je Seed.
- **Messwerte** (Greedy 100 → Lookahead 40, S1 / S2): Feld-r +0,31 → +0,39 / +0,29 → +0,41; Matchup-r +0,21 → +0,20 / +0,18 → +0,17; Crossval Stärke+Sim +0,6 → +1,4 % / −0,5 → +0,4 %.
- **Offene Fragen:** keine.

## 2026-12-16 · #11 / PR #39 · Parser-Runde 6

- **Ziel:** Stufe-2-Ziel 90 % Abdeckung der Turnierlisten.
- **Versucht:** Schadensschutz, Imperial Decree, Deathtouch, Basis-Might, Empower-Varianten, Auslöser `empowered`/`combat_end`, offene Schlachtfelder.
- **Nicht funktioniert:** nichts; Messwerte unverändert.
- **Messwerte** (Greedy, S1 / S2): Abdeckung 86,1 → 90,0 %; Matchup-r +0,21 → +0,21 / +0,17 → +0,18; Spearman +0,36 → +0,36 / +0,39 → +0,41.
- **Offene Fragen:** Legacy-Set einlesen (#36).

## 2026-12-16 · #8 / PR #38 · XP/Level und Show Off (verworfen)

- **Ziel:** XP/Level-Mechanik in die Engine.
- **Versucht:** HUNT, "gain N XP", LEVEL-Might und -Rabatte, Master Yi.
- **Nicht funktioniert:** Spearman auf beiden Seeds schlechter, deshalb verworfen (Patch `stufe1-patches/xp_level.patch`). Show Off: Parser behandelt es schon passend, keine Änderung.
- **Messwerte** (Greedy, S1 / S2): Spearman +0,36 → +0,32 / +0,39 → +0,36; Matchup-r unverändert +0,21 / +0,17.
- **Offene Fragen:** keine.
