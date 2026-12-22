# Roadmap

Stand: 18.12.2026 (nach Regel-Fix #70: Ausrüstung bleibt, Entfernung trifft Basis; Messbasis `41b11bc`). Status: **offen** / **in Arbeit** / **erledigt**.
Jede offene Aufgabe hat ein GitHub-Issue mit Label `stufe-1` bis `stufe-4`.
Ein PR, der eine Aufgabe erledigt, schreibt `Closes #<nr>` in die Beschreibung.
Nach jedem gemergten PR wird diese Datei aktualisiert (siehe `CLAUDE.md`).

Reihenfolge: Stufe 1 und 4 laufen parallel, Stufe 2 danach, Stufe 3 erst, wenn Stufe 1 ihr Ziel erreicht.

## Stufe 1: Simulation treffsicher machen

**Ziel-Messwert:** kreuzvalidierte Matchup-Vorhersage klar besser als pauschal 50 %
(`crossval.py`: Skill "Stärke + Simulation" auf Seed 1 und 2 mindestens 5 Pkt. über "Stärke"), und
`matchups.py` Matchup-r **≥ +0,40** bei MAE **≤ 15 Pkt.** auf Seed 1 und 2.
**Stand:** Matchup-r +0,20 / +0,15, MAE 23,3 / 23,9; Kreuzvalidierung Skill Simulation +0,8 % / −0,7 %,
"Stärke + Simulation" +0,8 % / −0,6 % gegen "Stärke" +0,7 % (Messbasis in `CLAUDE.md`).

| Aufgabe | Status | Issue |
|---|---|---|
| Effekt-System, Legenden, Showdowns, Hidden, Empower (v0.2–v0.4) | erledigt | – |
| LookaheadBot (66 % gegen GreedyBot) | erledigt | – |
| Matchup-Validierung `matchups.py` | erledigt | – |
| Arbeitsumfeld (CLAUDE.md, Skills, Hooks, CI) und reproduzierbare Messbasis | erledigt | PR #1 |
| Merge-Sperre: nur Kemal merged (Hook + Regel) | erledigt | PR #23 |
| Kreuzvalidierung als Skript (`crossval.py`) | erledigt | #2 |
| Bot: reaktive Decks halten Ressourcen offen (Befund: hilft nicht, Sim hängt an Einheiten-Might) | erledigt | #3 |
| Bot: Mehrfachangriffe durch Bereitmachen (Befund: hilft nicht, zu selten) | erledigt | #4 |
| Mechanik: Sand-Soldaten / WEAPONMASTER (Azir): Azir-Fehler −27 → −12 Pkt. | erledigt | #5 |
| Mechanik: Ausrüstung wird zur Einheit (Orianna): verworfen, Feld-r fällt | erledigt | #6 |
| Mechanik: Tausch- und Kopiereffekte (Vex-Fehler −6 → −1 Pkt.) | erledigt | #7 |
| Mechanik: Equip-Kosten und XP/Level verworfen (schlechter), Show Off schon abgedeckt | erledigt | #8 |
| Bot: LookaheadBot als Messbot (40 Partien): Feld-r +0,39 / +0,41 statt +0,31 / +0,29 | erledigt | #37 |
| Fähigkeiten der restlichen Legenden: Evelynn verworfen, fehlende Legenden schon überschätzt | erledigt | #9 |
| Bot: Showdowns/Konter vorausrechnen, Gewichte per Self-Play (alle verworfen, Matchup-r bleibt ~0,2) | erledigt | #42 |
| Engine gegen offizielle Core Rules prüfen: Regeln in `docs/regeln/`, 26 Lücken in `reports/regel-luecken.md` | erledigt (PR #64) | #63 |
| Regel-Fix L2 + L7: SHIELD/ASSAULT beim Sterben, Kampfsieg nur ohne Patt (Übernahmeregel verletzt: Seed 2 MAE 21,7 → 22,5; von Kemal trotzdem übernommen) | erledigt (PR #68, #69) | #65 |
| Regel-Fix L6 + L3: Ausrüstung bleibt beim Tod, Entfernung trifft Basis-Einheiten (alle Werte gleich oder besser: MAE 22,5 → 21,5 / 21,6, Spearman +0,38 / +0,44 → +0,45 / +0,45) | erledigt (PR #76) | #70 |
| Regel-Fix L9: kein Spielfenster am Zugende (Matchup-r +0,20 → +0,23 beide Seeds, Crossval Simulation +3,7 / +2,3 %) | erledigt (PR #79) | #74 |
| Regel-Fix L4 + L33: Schlachtfeld-Fähigkeiten (22 Schlachtfelder), Schlachtfeld zufällig aus drei (MAE 21,6 / 21,5 → 20,7 / 21,3) | erledigt (PR #80) | #75 |
| Regel-Fix L1 (Teil) + kleine Lücken L5, L10, L13–L24, L27, L28, L30, L31, L34–L36 | erledigt (PR #81) | #77 |
| Regel-Fix L1 Rest: volle Chain mit Priorität | erledigt (PR #83) | #82 |
| Restliche Lücken L8, L11, L12 (Bot), L29, L32 (Parser), alte Übernahmeregel | erledigt (PR #85, #99, #106, #108, #111) | #84 |
| Simulator-Diagnose: 95 % der messbaren Text-Auslöser rufen einen Effekt auf; "Sim zählt nur Might" liegt nicht an fehlenden Auslösern (Lücke: DEATHKNELL, z. B. Scuttle Crab) | erledigt (PR #57) | #56 |

## Stufe 2: Neue Sets automatisch einlesen

**Ziel-Messwert (seit #50):** Gold-Kennzahl `scripts/gold_set.py`: auf dem zurückgehaltenen neuesten Set
**≥ 70 %** der Gold-Karten korrekt ausgeführt, auf den bekannten Sets **≥ 80 %**, und `import_meta.py` meldet
**0 fehlende Karten**, ohne Handarbeit (Zielwerte als Vorschlag, von Kemal zu bestätigen).
**Stand (Ausgangswert, Commit c7a9fca, Code wie main ae8f160 plus Zählung):** bekannte Sets 12/40 (30 %), Radiance 3/20 (15 %).
Nebenwert ehrliche Parser-Abdeckung: Turnierlisten 66,3 %, je Karte 44,5 % (die alte Zählung mit 90,9 % / 63,5 %
überschätzte, siehe Rückwärtstest #49).

| Aufgabe | Status | Issue |
|---|---|---|
| Karten aus Galerie, Riftcodex, GitHub laden | erledigt | – |
| Abdeckungsbericht pro Set und Turnierlisten (`parser_coverage.py`) | erledigt | #10 |
| Text-Parser: Abdeckung der Turnierlisten auf 90 % | erledigt (90,0 %) | #11 |
| Kartendaten-Update ohne Handarbeit (`fetch_data.py`, `sets.json` inkl. Radiance/Legacy) | erledigt | #12 |
| CI-Prüfung: fehlende Karten und Parser-Abdeckung (`parser_coverage.py --check`, Ratsche `MIN_COVERAGE`) | erledigt | #13 |
| Legacy (LGC) einlesen und Abdeckung pro Set prüfen, sobald die Karten in der Galerie stehen (ab 29.01.2027) | offen | #36 |
| Parser: Abdeckung je Karte (alle Karten einmal) auf 80 % für neue Sets | abgelöst durch #50 (Gold-Kennzahl) | #43 |
| Rückwärtstest: Parser vor Radiance gegen Radiance (Stichprobe 0 von 20 korrekt) | erledigt (PR #60 gemergt 17.12.) | #49 |
| Ehrliche Kennzahl: Gold-Set mit 60 geprüften Karten, ehrliche Abdeckungszählung | erledigt (PR #61 gemergt 17.12.) | #50 |
| Effekt-Inventur aller Sets: Reihenfolge für Parser-Runden (1 Buff, 2 Karte aus anderer Zone spielen, 3 Ablage, 4 Schaden) | erledigt (PR #55) | #54 |

## Stufe 3: Deck-Optimierer

**Voraussetzung:** Ziel von Stufe 1 erreicht.
**Ziel-Messwert:** Vorgeschlagene Liste schlägt die Konsens-Liste in der Simulation gegen das
Meta-Feld um **≥ 2 Pkt.** auf zwei Seeds, und der Rückwärtstest findet die Änderungen, mit denen
echte Spieler später besser abgeschnitten haben, häufiger als Zufall.

| Aufgabe | Status | Issue |
|---|---|---|
| Konsens-Liste aus Turnierlisten (`consensus_list.py`) | erledigt | – |
| Kartentausch-Suche gegen das Meta-Feld | offen | #14 |
| Rückwärtstest mit Verlaufsdaten | offen | #15 |
| Sideboard-Vorschläge für kritische Matchups | offen | #16 |
| Karten-Bewertung ohne Simulation (Effizienz-Kurve, Test auf neuestem Set) | erledigt (PR #52): Baseline Might/Kosten nicht klar geschlagen; neue Fassung erst auf Legacy testen | #51 |
| Deck-Baukasten ohne Simulation (Notfallplan Legacy): schlägt Might/Kosten und Zufall nicht (Überlappung 5 % / 5 % / 6 %) | erledigt (PR #59) | #58 |

## Stufe 4: Meta-Radar-Updates

**Ziel-Messwert:** Erwartete Siegquote eines Stands sagt die echten Siegquoten des nächsten
Stands mit Rangkorrelation **≥ 0,6** voraus; ein Update dauert **≤ 30 Min.** inkl. Exporte.

| Aufgabe | Status | Issue |
|---|---|---|
| Meta-Radar (Tierliste, Matchups, Fokus, Konsens-Listen) | erledigt | – |
| Automatisches Archiv in `data/history/` | erledigt | – |
| Skill `meta-update` | erledigt | PR #1 |
| Prognose-Check: Tierliste gegen Folgewoche | offen | #17 |
| Trendverlauf über mehrere Stände im Meta-Radar | offen | #18 |
| Export-Dateien beim Import prüfen | offen | #19 |
| Set- und Bann-Kalender pflegen | offen | #20 |

## Nächster Schritt

**Kurswechsel Kemal (17.12.2026): keine Parser-Runden mehr.** Grundlage ist jetzt die Lückenliste
`reports/regel-luecken.md` (#63, Engine gegen die offiziellen Core Rules in `docs/regeln/`). Gemessen wird
weiter an der Gold-Kennzahl (#50, Ausgangswert bekannte Sets 12/40, Radiance 3/20).

Stufe 1 ist ohne Ziel abgeschlossen: Weder Legenden-Mechaniken noch stärkere Bots (#42) heben die
Matchup-r über ~0,2 (Ziel +0,40). **Entscheidung Kemal (16.12.2026): Stufe 1 pausiert, Parser zuerst.**
Stufe 1 wird wieder aufgenommen, wenn Stufe 2 den Parser weiter ausgebaut hat: dann mit
`scripts/messung.py` (inkl. Kreuzvalidierung) prüfen, ob die Matchup-r steigt. Ein MCTS-Bot bleibt die
letzte Bot-Idee, ist aber teuer (Messung eher lokal über Nacht) und nach #42 wenig aussichtsreich.

**Kurswechsel Kemal (17.12.2026): keine weiteren Parser-Runden, Engine an die offiziellen Regeln
angleichen.** Die Prüfung (#63) fand 26 Abweichungen, darunter keine Chain, SHIELD/ASSAULT ohne Wirkung
aufs Überleben, Entfernung ohne Basis-Ziele und Schlachtfelder ohne Wirkung. Nächster Schritt: #65
(L2 + L7, klein und gut testbar), mit Messung nach der Übernahmeregel. Danach L6 + L3, L9, dann L4 und L1.

**Stand 17.12. abends:** #65 ist gemessen. Der regelrichtige Fix (L2 + L7) verschlechtert den MAE auf Seed 2
um 0,8 Pkt. (Grenze +0,5), vermutlich weil andere Lücken die fehlende SHIELD-Wirkung bisher ausgleichen.
**Kemal hat ihn bewusst übernommen (PR #68)**; neue Messbasis `7a10aeb` (`results/messung_7a10aeb.json`).
**Entscheidung Kemal (17.12.2026):** Für alle Regel-Fixes aus `reports/regel-luecken.md` gilt eine eigene
Übernahmeregel (Regelzitat, Tests schlagen auf altem Code fehl, Gold-Set nicht schlechter, Messung
berichtet, aber kein Veto; siehe `CLAUDE.md`). **Nächster Schritt: #70 (L6 + L3)**: Ausrüstung bleibt beim
Tod der Einheit in der Basis (719.5, 459.1), Entfernung trifft auch Einheiten in der Basis (191.3.a).
Fertig, wenn der PR die vier Bedingungen erfüllt.

**Stand 18.12. nachts:** #70 erledigt (PR #76). Erstmals verbessert ein Regel-Fix alle Gesamtzahlen (MAE
22,5 → 21,5 / 21,6, Spearman +0,38 / +0,44 → +0,45 / +0,45, Crossval-Skill Simulation +1,2 % → +1,5 % / +1,6 %);
neue Messbasis `41b11bc`. **Nächster Schritt: #74 (L9)**: kein Spielfenster für den nicht aktiven Spieler am
Zugende (316.5.b, 335). Danach #75 (L4 Schlachtfeld-Fähigkeiten, dann L1 Chain).

**Stand 18.12. früh:** #74 erledigt (PR #79), neue Messbasis `7f23cce`. Kemal (18.12.): erst das ganze Regelwerk
lernen, Regel-Fixes haben Vorrang, bis alle Lücken zu sind. **Nächster Schritt: #75 (L4 + L33)**: Schlachtfeld-
Fähigkeiten (22 Schlachtfelder) und zufällige Wahl aus den drei Schlachtfeldern des Decks (487.5); Messung läuft.
Danach #77 (L1 Chain) und die kleinen Lücken.

**Stand 18.12. morgens:** #75 erledigt (PR #80), neue Messbasis `10a0bd6`. **Nächster Schritt: #77**: Regel-Paket
(L1 Reaktionsfenster und 18 weitere Lücken, Branch `claude/regel-fix-klein`); Messung läuft. Danach offen: L8, L11, L12
(Bot-Entscheidungen), L29, L32 (Parser).

**Stand 18.12. vormittags:** #77 erledigt (PR #81), neue Messbasis `cb68c46`. Das Paket verbessert fast alle Werte
(MAE 20,7 / 21,3 → 19,0 / 19,2, Crossval-Skill Simulation +3,6 / +1,9 % → +4,8 / +4,3 %), Gold-Set Radiance 3/20 → 4/20.
**Nächster Schritt: #82 (L1 Rest)**: volle Chain mit Priorität (325–340), damit jeder Zauber und jede Fähigkeit
beantwortet werden kann, nicht nur Entfernungszauber. Danach offen: L8, L11, L12 (Bot-Entscheidungen), L29, L32 (Parser).

**Stand 18.12. abends:** #82 erledigt (PR #83), neue Messbasis `ab45687` (MAE 18,7 / 19,4, Crossval-Skill Simulation
+4,4 / +3,6 %). **Nächster Schritt: #84**: die restlichen Lücken L8 (Schadensverteilung), L11 (Abwerfen), L12 (Bewegung
von mehreren Orten), L29 (Phasen-Auslöser), L32 (Besitzer/Kontrolleur), je eigener PR mit Messung nach der alten
Übernahmeregel (Branches liegen bereit).

**Stand 18.12./19.12.:** L8 erledigt (PR #85), neue Messbasis `58f041f`. **Nächster Schritt: #84** (restliche Lücken).

**Stand 18.12./19.12.:** L11 erledigt (PR #99), neue Messbasis `d624865`. **Nächster Schritt: #84** (restliche Lücken).

**Stand 18.12./19.12.:** L12 erledigt (PR #106), neue Messbasis `99d94dc`. **Nächster Schritt: #84** (restliche Lücken).

**Stand 18.12./19.12.:** L29 erledigt (PR #108), neue Messbasis `58c7cf7`. **Nächster Schritt: #84** (restliche Lücken).

**Stand 22.12.:** L32 erledigt (PR #111), neue Messbasis `764d573`; damit ist #84 abgeschlossen (L8, L11 Teil, L12, L29, L32). Offen aus der Lückenliste: L46 (ASSAULT/SHIELD zählen nicht zur Might) und die als gering eingestuften L25, L26, L37.
