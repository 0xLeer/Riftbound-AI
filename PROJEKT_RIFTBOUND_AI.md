# Riftbound AI – Projekt-Übergabe

Stand: 15.12.2026 · Besitzer: Kemal (GitHub: 0xLeer) · Lokaler Ordner: `Dokumente\riftbound-ai`

Diese Datei hat zwei Teile:
- **Teil A** kommt in die Projekt-Anweisungen („Set project instructions“).
- **Teil B** kommt als Datei ins Projektwissen. Am einfachsten lädst du diese ganze Datei hoch.

---

## TEIL A – Projekt-Anweisungen (in „Set project instructions“ kopieren)

```
Du unterstützt mich bei "Riftbound AI": einem Python-Werkzeug, mit dem ich im
Riftbound-TCG (Riot Games) kompetitiv so gut wie möglich aufgestellt sein will –
für das aktuelle und alle kommenden Sets.

Arbeitsweise:
- Antworte auf Deutsch. Erkläre bei jedem Schritt kurz, was er bewirkt und warum.
- Den kompletten Projektstand findest du in PROJEKT_RIFTBOUND_AI.md im Projektwissen.
  Lies ihn, bevor du Code änderst oder Empfehlungen gibst.
- Entscheidungen (welches Deck, welche Liste) stützen wir auf ECHTE Turnierdaten
  (Meta-Radar). Die eigene Spielsimulation ist ein Forschungswerkzeug: Sie hat
  laut Kreuzvalidierung noch keine Vorhersagekraft für Matchups. Sage das offen,
  wenn Simulationsergebnisse zitiert werden.
- Jede Änderung an Engine/Bot wird gemessen (scripts/matchups.py bzw.
  scripts/validate.py) – Verbesserung nur behaupten, wenn die Zahl steigt.
- Aktuelle Infos (Sets, Banns, Turniere, Siegquoten) immer frisch nachschlagen,
  nicht aus dem Gedächtnis.
- Datenquellen: playriftbound.com (Kartengalerie, Regeln), riftdecks.com
  (Turnierlisten, Winrate-Matrix), riftbound.zone (Turnierberichte).
```

---

## TEIL B – Projektwissen

### 1. Ziel

Ein Werkzeug, das zu jedem Set beantwortet:
1. Welche Legende/welches Deck hat gegen das aktuelle Meta die höchste Siegchance?
2. Welche Liste genau, und welche Matchups sind kritisch?
3. Langfristig: eine Simulation, mit der man Decks testen kann, bevor es echte Daten gibt.

### 2. Aktuelles Ergebnis (Radiance, nach dem Bann vom 23.11.2026)

Grundlage: 19.532 echte Partien aus 180 Turnieren (riftdecks.com-Winrate-Matrix).

| Tier | Legende | Erwartete Siegquote vs. Feld | Platz-1-Chance |
|---|---|---|---|
| S | Sett – The Boss | 56,6 % | 60 % |
| S | Draven | 56,2 % | 40 % |
| A | Fiora | 54,8 % | 0 % |
| A | Rek'Sai | 54,2 % | 0 % |
| A | Vex | 53,5 % | 0 % |
| A | Irelia | 53,2 % | 0 % |

**Empfehlung: Sett – The Boss.** Gegenprobe mit den Platzierungen bestätigt das: beste
Durchschnittsplatzierung, 7 Top-8 aus 100 Decks, Platz 2 beim RC Las Vegas.
Kritische Matchups: Vex 40 %, Diana 43 %, Nasus/Evelynn 47 %. Stark gegen Ornn 78 %, Lillia 70 %.

**Empfohlene Liste** (Collin K, Platz 2, RC Las Vegas, 390 Spieler, 11-1-2):
Legende Sett, The Boss · Champion Sett, Kingpin ·
3 Irresistible Faefolk, 3 Pit Rookie, 3 Trifarian Captain, 3 First Mate, 3 Fiora, Victorious,
2 Kayle, Justified, 2 Rengar, Trophy Hunter, 2 Vi, Peacekeeper, 2 Ruin Runner,
1 Kinkou Initiate, 1 Nidalee, Cat Form, 3 Pillaged Armory, 3 Punch First, 3 Showstopper,
3 Call to Glory, 2 Rampage ·
Schlachtfelder: Amateur Recital, Monastery of Hirana, Valley of Idols · Runen: 6 Body, 6 Order ·
Sideboard: 3 Decree of Strength, 2 Repulse, 2 Stalwart Goatherd, 1 Rampage, 1 Vi, Peacekeeper,
1 Mordekaiser, Dominating.

Einschränkungen: Sett wird selten gespielt (3 % Meta-Anteil), auch von Profis. Ein Teil des
Vorsprungs kann an den Spielern liegen. Die Top 5 liegen nur 3 Prozentpunkte auseinander.

### 3. Projektaufbau

```
riftbound-ai/
  riftbound/
    cards.py     Karten laden (offizielle Galerie > Riftcodex > GitHub > extra-cards.json),
                 Keywords erkennen, Namen abgleichen
    decks.py     Decklisten (39 Karten + Champion = 40), Auto-Deckbauer
    meta.py      Turnierlisten importieren
    effects.py   Text-Parser: Kartentext -> Effekte, Auslöser, aktivierbare Fähigkeiten,
                 Konter, Empower
    legends.py   Fähigkeiten der 26 meistgespielten Legenden
    engine.py    Regel-Engine (Phasen, Runen, Kampf, Showdowns, Hidden, Ausrüstung, Token,
                 Punkte, clone() für Vorausschau)
    bots.py      RandomBot, GreedyBot (Heuristik), LookaheadBot (spielt Züge voraus)
    sim.py       Matches und Rundenturniere
  scripts/
    browser/1_karten.js          Kartengalerie exportieren
    browser/2_turnierlisten.js   Turniere + Top-3-Listen pro Legende sammeln
    browser/3_siegquoten.js      Winrate-Matrix exportieren
    import_meta.py               meta_top3.json -> meta_decks.json + meta_rows.json
    meta_radar.py                ★ Hauptwerkzeug: Tierliste, Trend, Matchups, Fokus, Listen
    best_deck.py                 Rangliste (erwartete Siegquote vs. Feld)
    consensus_list.py            Konsens-Liste einer Legende
    matchups.py                  Simulation auf Matchup-Ebene gegen echte Daten prüfen
    validate.py                  Simulation auf Legenden-Ebene prüfen
    run_meta.py / run_tournament.py   Simulations-Turniere
  data/          Karten, Turnierlisten, Platzierungen, Winrate-Matrix, history/ (Verlauf)
  results/       meta_radar.html/.md, empfehlung.md, Validierungsberichte
  tests/         18 Tests (pytest)
```

Python 3, Abhängigkeiten: pytest (Tests), numpy (nur für Analysen). Keine weiteren Pakete nötig.

### 4. Meta-Update (jedes neue Set / jede Turnierwoche)

1. **Karten:** https://playriftbound.com/en-us/card-gallery/ → F12 → Konsole →
   `scripts/browser/1_karten.js` einfügen → `data/playriftbound-cards.json`
2. **Turnierlisten:** https://riftdecks.com/riftbound-tournaments → in
   `2_turnierlisten.js` oben `SINCE` (Set-Start/Bann-Datum) und `META_TAG` anpassen →
   ausführen (10–20 Min.) → `data/meta_top3.json` → `python scripts/import_meta.py`
3. **Siegquoten:** https://riftdecks.com/stats/winrate (Metagame wählen) →
   `3_siegquoten.js` → `data/winrate_matrix.json`
4. **Auswerten:** `python scripts/meta_radar.py --legend <Legende>` →
   `results/meta_radar.html` öffnen
5. Optional: `python scripts/matchups.py`, um zu prüfen, wie gut die Simulation das neue Set trifft

Hinweise: Chrome einmal erlauben, dass riftdecks.com mehrere Dateien herunterladen darf.
Fehlen Karten, meldet `import_meta.py` die Namen. Dann Schritt 1 wiederholen oder die Karte
in `data/extra-cards.json` nachtragen.

### 5. Stand der Simulation (ehrliche Bewertung)

| Prüfung | Ergebnis |
|---|---|
| Echte Daten in sich (Platzierung vs. Siegquote) | 0,94; Zuverlässigkeit 0,87 |
| Simulation: Legenden-Rangfolge vs. echte Siegquoten | +0,35 |
| Simulation: 165 Matchups vs. echte Matchups | r = +0,16, mittlerer Fehler 24 Punkte (Rauschen der echten Daten: 6) |
| Kreuzvalidierte Matchup-Vorhersage (`scripts/crossval.py`, 16.12.2026) | nicht besser als pauschal 50 % (Skill +0,8 % / −0,7 % auf Seed 1 / 2) |
| LookaheadBot vs. GreedyBot | 66 % Siege; macht die Simulation aber nicht realistischer |

Verlauf: v0.1 nur Einheiten (+0,09) → v0.2 Effekt-System + Legenden (+0,27 auf Platzierungen)
→ v0.3 Fähigkeiten, Ressourcen-Ausrüstung, Empower, Hidden, Showdowns auf leeren Feldern,
Reaktionsfenster, Ressourcen zurückhalten → v0.4 Todesschutz, Wählen-Auslöser, Mighty-Keywords,
Matchup-Validierung, Meta-Radar.

**#3 Reaktive Decks halten Ressourcen offen (16.12.2026): hilft nicht.** Vier Bot-Varianten
gemessen (Seed 1 / 2, `matchups.py` 100 Partien, 24 Legenden), alle im Seed-Rauschen:

| Variante | Matchup-r | MAE | Feld-r |
|---|---|---|---|
| Ausgangswert (main) | +0,20 / +0,15 | 23,3 / 23,9 | +0,25 / +0,21 |
| Kampftricks nur so weit, wie bezahlbar | +0,20 / +0,15 | 23,1 / 23,9 | +0,25 / +0,21 |
| Showdown-Schwelle 0,3 statt 0,8, Kosten halbiert | +0,20 / +0,15 | 23,4 / 23,6 | +0,27 / +0,25 |
| Reserve 0 bzw. 2 Karten statt 1 | +0,19–0,20 / +0,15–0,16 | 23,4–23,6 / 23,6–24,0 | +0,23–0,24 / +0,20–0,24 |
| Reaktive Entfernung am Ende des gegnerischen Zugs | +0,20 / +0,15 | 23,3 / 23,9 | +0,25 / +0,21 |

Fehleranalyse (`scripts/sim_bias.py`): Die simulierte Siegquote gegen das Feld hängt fast nur an
der Summe der Einheiten-Might im Deck (r = +0,78; echt nur +0,13). Reaktionen (−0,55) und
Ausrüstung (−0,59) drücken die simulierte Siegquote, echt kaum. Die Simulation unterschätzt also
nicht das Zurückhalten von Ressourcen, sondern den Wert von Zaubern und Ausrüstung insgesamt.

**#4 Mehrfachangriffe durch Bereitmachen (16.12.2026): hilft nicht.** Bereitmach-Zauber
(Ride the Wind, On the Hunt, Perfect Execution …) im eigenen Zug spielbar gemacht, wenn eine
erschöpfte Einheit in der Basis steht; der Bot spielt sie nur, wenn die Einheit danach erobern oder
einen gewinnbaren Kampf führen kann. Ergebnis Seed 1 / 2: Matchup-r +0,20 / +0,15 (vorher gleich),
MAE 23,1 / 23,8 (vorher 23,3 / 23,9), Spearman +0,31 / +0,33 (vorher +0,32 / +0,32). Im Rauschen,
nicht übernommen. Solche Karten sind in den Turnierlisten selten (Irelia: 1× Ride the Wind).

**#5 Azir: Sand-Soldaten mit WEAPONMASTER (16.12.2026).** Sand-Soldaten (Legende, Guards!, Arise!)
holen sich beim Erscheinen eine Ausrüstung (lose zuerst, sonst von einer Einheit mit mehreren);
Arise! erzeugt einen Soldaten je Ausrüstung und macht zwei bereit; der Bot spielt bei Azir
Ausrüstung auch ohne Einheit und nutzt danach sofort die Legende. Seed 1 / 2: Matchup-r +0,21 / +0,16
(vorher +0,20 / +0,15), MAE 22,6 / 23,3 (vorher 23,3 / 23,9), Feld-r +0,27 / +0,22 (vorher +0,25 / +0,21),
Spearman +0,34 / +0,34 (vorher +0,32 / +0,32). Azir gegen das Feld: Simulation 24 % → 39–40 %, echt 51 %.
Alle Werte auf beiden Seeds besser, die Matchup-r aber unter der 0,05-Schwelle.
Nach Parser-Runde 1 (PR #25) neu gemessen: Ausgangswert r +0,20 / +0,16, MAE 22,8 / 23,7,
Feld-r +0,29 / +0,25, Spearman +0,33 / +0,32 → mit Azir r +0,22 / +0,17, MAE 22,1 / 22,8,
Feld-r +0,30 / +0,26, Spearman +0,36 / +0,34; Azir 22–23 % → 37–39 % (echt 51 %). Übernommen nach
dem Zusatzkriterium für Legenden-Mechaniken.

**#6 Orianna-Legende (16.12.2026): verworfen.** Ausrüstung wird zu Beginn der Hauptphase für 1 Energie
zur Einheit (Might = Energiekosten). Orianna 20–26 % → 36–40 % (echt 34 %), Feld-r fiel von
+0,27 / +0,22 auf +0,16 / +0,13. Mit dem Nachteil von "Orianna - Exquisite" (kein Kampfschaden ohne
eigene Ausrüstung am Schlachtfeld) Orianna 28 / 32 %, aber Feld-r +0,21 / +0,18 und MAE schlechter.
Patch: Projektdateien `stufe1-patches/orianna.patch`.

**#7 Tausch- und Kopiereffekte (16.12.2026).** Switcheroo (Mights tauschen), Tideturner (verdeckt am
Schlachtfeld: stärkere Einheit aus der Basis hereintauschen), Mirror Image (bereite Kopie mit TEMPORARY).
Gegen main nach #5: Matchup-r +0,22 / +0,17 (gleich), MAE 21,9 / 22,6 (vorher 22,1 / 22,8), Feld-r
+0,32 / +0,29 (vorher +0,30 / +0,26), Spearman +0,35 / +0,35 (vorher +0,36 / +0,34), Kreuzvalidierung
Stärke + Simulation +1,1 % / −0,4 % (vorher +0,9 % / −0,5 %). Vex (47 Switcheroo in den Listen):
47–48 % → 52 % (echt 53 %).
Nach Parser-Runden 2–4 (PR #32–#34) erneut gemessen: main r +0,20 / +0,16, MAE 22,3 / 22,9, Feld-r
+0,28 / +0,26, Spearman +0,35 / +0,36 → mit #7 r +0,20 / +0,17, MAE 22,1 / 22,6, Feld-r +0,30 / +0,28,
Spearman +0,38 / +0,37, Kreuzvalidierung Stärke + Simulation +0,8 % / −0,4 % (vorher +0,5 % / −0,6 %).
Keine Zahl schlechter, Vex-Fehler −6 / −5 → −3 / −2 Pkt. Übernommen.
Nach PR #35 (DEPLOY, Empower) ein drittes Mal: main r +0,21 / +0,17, MAE 22,4 / 22,6, Feld-r +0,30 / +0,26,
Spearman +0,34 / +0,37 → mit #7 r +0,21 / +0,17, MAE 22,3 / 22,3, Feld-r +0,32 / +0,29, Spearman +0,36 / +0,39,
Kreuzvalidierung +0,8 % / −0,3 % (vorher +0,6 % / −0,4 %); Vex 46 / 48 % → 50 / 52 % (echt 53 %).

**#8 Rest: XP/Level und Show Off (16.12.2026): verworfen bzw. nicht nötig.** XP umgesetzt (HUNT beim
Erobern/Halten, "gain N XP", LEVEL-Might auf Einheiten und Ausrüstung, LEVEL-Rabatte, Legende
Master Yi - Wuju Master). Gegen main nach #7: Matchup-r +0,21 / +0,17 (gleich), MAE 22,3 / 22,3 (gleich),
Feld-r +0,31 / +0,29 (vorher +0,32 / +0,29), Spearman +0,32 / +0,36 (vorher +0,36 / +0,39). Schlechter,
nicht übernommen (Patch: `stufe1-patches/xp_level.patch`). Show Off: Die häufigen Karten (The Empyrean,
Battle Preparations) liest der Parser schon ohne die Bedingung, also so, als würde immer gezeigt; das
ist fast immer möglich, daher keine Änderung. Flow und Predict wurden nicht einzeln umgesetzt.

**#37 LookaheadBot als Messbot (16.12.2026, Entscheidung Kemal: 40 Partien).** Auf Code 32e6466:
Matchup-r +0,20 / +0,17 (Greedy +0,21 / +0,18), MAE 23,3 / 22,9 (Greedy mit 100 Partien 22,4 / 22,2;
40 Partien rauschen stärker), Feld-r +0,39 / +0,41 (Greedy +0,31 / +0,29), Spearman +0,35 / +0,42
(Greedy +0,36 / +0,41), Kreuzvalidierung Stärke + Simulation +1,4 % / +0,4 % (Greedy +0,6 % / −0,5 %),
Stärke allein +0,7 %. Die Rangfolge gegen das Feld wird deutlich besser, die Matchup-Vorhersage nur
wenig. Dauer der vollen Messung gut 2,5 Stunden (`scripts/messung.py`).

**#42 Stärkere Bots (16.12.2026): drei Varianten, alle verworfen.** Gemessen auf Code 089bb67 gegen die
Lookahead-Messbasis (40 Partien, Seed 1 / 2).
1. *Showdown-Reaktionen vorausrechnen* (jede Option plus Passen auf Kopien durchspielen, Showdown mit
   GreedyBots zu Ende, Kampf auflösen, bewerten): MAE 21,2 / 22,2 (vorher 23,3 / 22,9), Spearman +0,41 / +0,44
   (+0,35 / +0,42), Feld-r +0,41 / +0,39 (+0,39 / +0,41), aber Matchup-r +0,19 / +0,14 (+0,20 / +0,17) und
   Kreuzvalidierung Stärke + Simulation +1,3 % / −0,2 % (+1,4 % / +0,4 %). Gemischt, Matchup-Vorhersage nicht
   besser, daher nicht übernommen. Messung dauert mit dieser Variante gut 3,5 Stunden.
   Patch: `stufe1-patches/42_showdown_lookahead.patch`.
2. *Konter vorausrechnen* (Kontern und Nicht-Kontern auf Kopien durchspielen, ca. 0,65 Konter je Partie):
   Feld-r Seed 1 +0,29 statt +0,39 (über dem Rauschen), Seed 2 +0,41 (gleich), Matchup-r +0,18 / +0,18,
   MAE 22,2 / 22,6. Nach den Matchups abgebrochen. Patch: `stufe1-patches/42_konter_lookahead.patch`.
3. *Bewertungsgewichte per Self-Play* (`scripts/tune_weights.py`, jedes Gewicht halbiert und verdoppelt,
   400 Partien Lookahead gegen Lookahead): keine Änderung gewinnt mehr als 52,2 %, Might halbieren
   verliert klar (43 %). Die Gewichte liegen schon in einem lokalen Optimum, nichts zu messen.

Folgerung: Besseres Spiel der Bots bewegt die Matchup-Korrelation nicht über ~0,2. Die Lücke liegt
eher darin, was die Engine von den Karten versteht (Stufe 2), als darin, wie die Bots spielen.

**#8 EQUIP-Kosten (16.12.2026): verworfen.** Anlegen kostet 1 Power der Domäne (eine Rune recyceln),
QUICK-DRAW kostenlos, lose Ausrüstung wird zu Beginn der Hauptphase angelegt. Matchup-r −0,01, MAE
+0,5 / +0,3, Spearman −0,02 / −0,03. Patch: `stufe1-patches/equip.patch`.

**#9 Fehlende Legenden (16.12.2026): verworfen.** Im gemessenen Feld fehlen Evelynn, Akali und Pyke;
alle drei werden schon überschätzt (Sim 50–57 %, echt 41–47 %). Evelynn umgesetzt (Karte verdeckt
ausgespielt → 1 ziehen): Gesamtwerte unverändert, Evelynn 57 % → 59–61 %. Patch: `stufe1-patches/evelynn.patch`.

**LookaheadBot statt GreedyBot (20 Partien je Matchup):** Feld-r +0,41 / +0,40 statt +0,23 / +0,28,
MAE 23,4 / 23,1 statt 24,0 / 25,0, Matchup-r gleich; Kreuzvalidierung Stärke + Simulation +2,6 % / +0,2 %
statt +1,6 % / 0,0 %. Größter Hebel bisher, kostet aber ~20× Rechenzeit.

**Bekannte systematische Fehler:** Simulierte Matchups streuen ~3× so stark wie echte.
Aggro-Decks mit vielen Einheiten werden überschätzt (Rengar, Fiora, Kai'Sa, Mordekaiser).
Reaktive Decks und Decks mit Spezialmechaniken werden unterschätzt (Irelia, Azir, Lillia, Ornn).
Textabdeckung erklärt das nicht (Korrelation 0,16). Vermutete Ursachen: Spielweise der Bots
und fehlende Spezialmechaniken.

**Offene Baustellen (vermutete Wirkung absteigend):**
1. Bot-Spielweise reaktiver Decks: Ressourcen offen halten, Mehrfachangriffe durch Bereitmachen
2. Spezialmechaniken: Sand-Soldaten/WEAPONMASTER (Azir), Ausrüstung → Einheit (Orianna),
   Tausch-/Kopiereffekte (Switcheroo, Tideturner, Temporal Breach, Mirror Image)
3. XP/Level, Flow, Show Off, Predict, Equip-Kosten
4. Fähigkeiten der übrigen Legenden
5. Später: MCTS bzw. Self-Play-Reinforcement-Learning (gymnasium, stable-baselines3);
   Deck-Optimierer erst, wenn die Matchup-Validierung klar über 50:50 liegt

### 6. Wichtige Regeln (wie in der Engine umgesetzt)

- 1v1: 8 Punkte gewinnen. Erobern und Halten geben je 1 Punkt, jedes Schlachtfeld kann pro Zug
  einmal gewertet werden. Final-Point-Regel: Der letzte Punkt durch Erobern zählt nur, wenn man
  in diesem Zug jedes Schlachtfeld gewertet hat, sonst zieht man eine Karte.
- Deck: Legende, 40 Karten (inkl. gewähltem Champion, max. 3 Kopien), 12 Runen,
  3 Schlachtfelder (1 pro Partie aktiv)
- Ablauf: 4 Startkarten, Mulligan bis zu 2. Pro Zug 2 Runen kanalisieren (zweiter Spieler im ersten
  Zug 3), 1 Karte ziehen. Leeres Deck: Burn Out (Ablage mischen, Gegner bekommt 1 Punkt).
- Rune erschöpfen = 1 Energie, recyceln = 1 Power ihrer Domäne
- Einheiten kommen erschöpft ins Spiel (außer ACCELERATE). Bewegen erschöpft die Einheit.
- Jede Bewegung auf ein nicht eigenes Schlachtfeld löst einen Showdown aus: Beide spielen
  abwechselnd ACTION-/REACTION-Karten, dann folgt der Kampf. Überleben beide Seiten, gehen die
  Angreifer zur Basis zurück.

### 7. Datenquellen

- Karten: https://playriftbound.com/en-us/card-gallery/ (offiziell, inkl. Radiance), Riftcodex,
  github.com/apitcg/riftbound-tcg-data
- Regeln: https://playriftbound.com/en-us/rules-hub/
- Turniere und Siegquoten: https://riftdecks.com (Tournaments, Stats → Winrate)
- Berichte: https://riftbound.zone
