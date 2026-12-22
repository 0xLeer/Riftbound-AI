# Riftbound AI

Python-Werkzeug, um im Riftbound-TCG (Riot Games) kompetitiv optimal aufgestellt zu sein,
für das aktuelle und alle kommenden Sets. Es beantwortet pro Set aus echten Turnierdaten: Welche Legende hat
gegen das Meta die höchste Siegchance, welche Liste genau, welche Matchups sind kritisch?
**Ziel seit dem Kurswechsel (Kemal, 18.12.2026):** ein Trainingspartner auf Profi-Niveau für das aktuelle Meta.
Die Engine spielt die Top-Decks regelgetreu (nur Kartentext und Core Rules), eine Such-KI spielt sie stark, und man
kann gegen sie üben. Bei Deck-Empfehlungen redet die Simulation frühestens mit, wenn sie die echten Matchups der
Top-Decks trifft, und erst nach Kemals ausdrücklicher Entscheidung; bis dahin gilt "Echte Daten entscheiden" (unten).
Stufen, Aufgaben und Ziel-Messwerte: `ROADMAP.md`.

Ausführlicher Projektstand: `PROJEKT_RIFTBOUND_AI.md`. Vor Code-Änderungen oder Empfehlungen lesen.

**Verbindliche Regelquelle:** die offiziellen Core Rules in `docs/regeln/`
(`riftbound-core-rules-2026-10-09.pdf`, durchsuchbar als `.txt`, Herkunft in `docs/regeln/README.md`).
Engine-Regeln richten sich nach dieser Fassung, nicht nach Gedächtnis oder Sekundärquellen.
Bekannte Abweichungen der Engine: `reports/regel-luecken.md`.

## Arbeitsregeln

- Antworten auf Deutsch. Jeden Schritt kurz erklären: was er bewirkt und warum.
- **Echte Daten entscheiden.** Deck- und Listen-Empfehlungen kommen aus dem Meta-Radar
  (echte Turnierpartien), nie aus der Simulation.
- Die Simulation ist ein Forschungswerkzeug ohne Vorhersagekraft für Matchups
  (kreuzvalidiert). Das offen sagen, wenn Simulationszahlen zitiert werden.
- **Übernahmeregel für Änderungen an Engine, Parser und Bot** (`riftbound/`, Kemal 17.12.2026; Ausnahme: Regel-Fixes, siehe unten):
  Messung mit `scripts/messung.py` (LookaheadBot, 40 Partien, Seed 1 und 2) vorher und nachher.
  Keine Gesamtzahl darf auf einem Seed schlechter werden als: Korrelationen (Matchup-r, Feld-r,
  Spearman, Kreuzvalidierungs-Skill) −0,03, MAE +0,5 Pkt. Sonst wird die Änderung verworfen.
  **Die erste Messung zählt, kein Nachmessen** (kein anderer Seed, keine weitere Wiederholung).
  `python scripts/messung.py --basis results/messung_<ausgangshash>.json` prüft die Regel.
- **Übernahmeregel für Regel-Fixes** (Kemal 17.12.2026, gilt im Voraus für alle Lücken aus
  `reports/regel-luecken.md`): Ein Regel-Fix wird übernommen, wenn (1) er die Regelstelle aus
  `docs/regeln/` zitiert (Regelnummer im PR-Text), (2) Tests in `tests/` die Regel festhalten und auf dem
  alten Code fehlschlagen, (3) das Gold-Set (`scripts/gold_set.py`) nicht schlechter wird und (4)
  `scripts/messung.py` auf Seed 1 und 2 gelaufen ist und die Werte im PR stehen. Die Messwerte werden
  nur berichtet, für Regel-Fixes sind sie **kein Veto**. "Gold-Set nicht schlechter" gilt für beide
  Teilwerte (bekannte Sets und zurückgehaltenes Set). Regel-Fixes kommen in eigene PRs ohne Bot-, Parser-
  oder Heuristik-Änderungen; für diese gilt weiter die Übernahmeregel oben.
- **Verbesserung nur mit Messwert.** Als Verbesserung gilt eine Änderung nur, wenn die Zahl
  zusätzlich steigt (gleicher Seed, gleiche Partienzahl). Ablauf: Skill `sim-verbessern`.
  Mechaniken einzelner Legenden: Zusatzkriterium im Skill (Fehler der Legende sinkt klar, keine Gesamtzahl schlechter).
- **Messdateien committen.** `scripts/messung.py` schreibt Werte plus Commit-Hash nach
  `results/messung_<hash>.json` (nur bei committetem, sauberem Stand; vorhandene Datei = schon
  gemessen, Abbruch). Jeder Engine-PR committet die Messdatei(en) und nennt in der Messtabelle
  den Hash des Ausgangswerts (z. B. "Ausgang `cf79be0` → dieser PR `abc1234`"). Der Ausgangswert
  wird gemessen, bevor die Änderung beginnt (auf dem unveränderten Commit); fehlt für ihn eine
  Messdatei, ist das der erste Schritt des PRs. Commits nicht ändern oder neu erzeugen, um eine
  Messung zu wiederholen.
- **Review-Pflicht.** Jeder PR, der `riftbound/` oder `scripts/` ändert, hat im PR-Text einen
  Abschnitt `## Review` mit dem Ergebnis des Subagenten `code-reviewer`. Die CI
  (`scripts/check_pr_review.py`, Workflow `PR-Regeln`) markiert ihn sonst rot.
- **Höchstens 2 Parser-Runden pro PR.** Änderungen an der Definition der Abdeckungszählung
  (`scripts/parser_coverage.py`: was als Satz, Karte oder "verstanden" zählt) kommen in einen
  eigenen PR ohne Parser-Muster, damit Abdeckungssprünge eindeutig zuzuordnen sind.
- Aktuelle Infos (Sets, Banns, Turniere, Siegquoten) immer frisch nachschlagen.
- `data/history/` und die echten Turnierdaten (`data/meta_top3.json`, `meta_decks.json`,
  `meta_rows.json`, `meta_field.json`, `winrate_matrix.json`) nie von Hand ändern oder löschen.
  Sie entstehen nur aus Browser-Exporten und `scripts/import_meta.py`. Ein Hook blockiert das.
- Neue Engine-Regeln bekommen einen Test in `tests/`.
- **Regeltreue der Top-Decks misst das Prüfset** (`pruefset/`, `scripts/top_decks.py`, #87, Hauptkennzahl Stufe 1):
  je Karte der Top-Decks Verhaltenstests laut Kartentext und `docs/regeln/`, von `regel-pruefer` gegen den
  Kartentext geprüft. Kennzahl ist der Anteil korrekter Kartenplätze (Kopien), je Deck und gesamt; Plätze ohne
  Test zählen als nicht korrekt. Prüfset-Tests werden nie an die Engine angepasst. CI-Ratsche `MIN_KORREKT` und
  `PRUEF_KORREKT` nach Verbesserungen anheben; `MIN_KORREKT` gilt für den Datenstand `RATSCHE_STAND` (nach einem
  Meta-Import, der die Top-Decks verschiebt, Ausgangswert neu bestimmen).
- **Parser-Qualität misst das Gold-Set** (`gold/`, `scripts/gold_set.py`, #50): 60 Karten mit Verhaltenstest laut
  Kartentext, von `regel-pruefer` geprüft. Kennzahl ist der Anteil korrekt ausgeführter Gold-Karten,
  getrennt nach bekannten Sets und dem zurückgehaltenen neuesten Set. Parser-Runden dürfen nicht gezielt für
  die zurückgehaltenen Gold-Karten gebaut werden, und Gold-Tests werden nicht an die Engine angepasst.
  Top-Deck-Karten, die zugleich Gold-Karten sind, nennt der Prüfset-Bericht. Die Abdeckung aus
  `parser_coverage.py` ist nur Nebenwert.
- **Merges macht nur Kemal.** Claude merged nie nach `main`: kein `git merge`/`git pull`
  auf `main`, kein `git push` auf `main`, kein `gh pr merge`, keine Merge- oder
  Auto-Merge-Aufrufe über die GitHub-API oder GitHub-Werkzeuge. Stattdessen den PR fertig
  machen und melden, dass er bereit ist. Erlaubt bleibt, `main` in den eigenen Feature-Branch zu holen.
  Begründung: `main` ist die Quelle der Wahrheit für Code, Messbasis und echte Turnierdaten.
  Was dort landet, soll Kemal vorher selbst gesehen und freigegeben haben, damit keine
  ungeprüfte Engine-Änderung oder Datenänderung die Empfehlungen verfälscht.
  Der Hook `.claude/hooks/merge_sperre.py` blockiert solche Befehle (Test: `tests/test_merge_sperre.py`).
- **Arbeitslog führen: `reports/arbeitslog.md`.** Nach jeder abgeschlossenen Aufgabe ein
  Eintrag (neueste oben) mit Datum, Issue-/PR-Nummer, Ziel, was versucht wurde, was nicht
  funktioniert hat (und warum), Messwerte vorher/nachher und offenen Fragen. Kurz und
  sachlich, auch bei Fehlschlägen. Der Eintrag gehört in denselben PR wie die Änderung.
  Vorlage steht oben in der Datei.
  Die CI (`scripts/check_arbeitslog.py`) markiert PRs rot, die `riftbound/` oder `scripts/`
  ändern, aber keinen neuen Eintrag (`## ...`) im Arbeitslog haben.
- **Lokal statt Cloud, wenn es besser passt.** Sollte eine Aufgabe besser lokal auf Kemals PC
  in Claude Code laufen (lange Simulationen, Browser-Exporte, lokale Dateien), das **vorher**
  sagen: mit Begründung und einer Schritt-für-Schritt-Anleitung für die Einrichtung.

## Roadmap und nächster Schritt

- `ROADMAP.md` ist das Tracking: vier Stufen, Aufgaben mit Status, Ziel-Messwert je Stufe.
  Jede offene Aufgabe hat ein GitHub-Issue (Label `stufe-1` bis `stufe-4`).
- PRs, die eine Aufgabe erledigen, schreiben `Closes #<nr>` in die Beschreibung.
- **Nach jedem gemergten PR `ROADMAP.md` aktualisieren:** Status, erreichte Messwerte,
  Abschnitt "Nächster Schritt". Neue Aufgaben bekommen ein Issue mit Label.
- Auf die Frage **"Was ist als Nächstes zu tun?"** anhand von `ROADMAP.md` mit genau
  **einem** konkreten nächsten Schritt antworten (Issue-Nummer, was zu tun ist, woran man
  erkennt, dass es fertig ist). Keine Liste von Optionen.

## Aufbau

```
riftbound/   cards.py (Karten laden), decks.py, meta.py (Turnierlisten), effects.py (Text -> Effekte),
             legends.py (26 Legenden), engine.py (Regel-Engine), bots.py (Random/Greedy/Lookahead), sim.py
scripts/     meta_radar.py (Hauptwerkzeug), best_deck.py, consensus_list.py, import_meta.py,
             matchups.py, validate.py, run_meta.py, run_tournament.py, browser/1-3_*.js (Exporte)
data/        Karten, Turnierlisten, Platzierungen, Winrate-Matrix, history/ (archivierte Matrizen)
results/     meta_radar.html/.md, empfehlung.md, matchup_validation.md, messung_<hash>.json, Berichte
tests/       pytest (Engine-Regeln, Daten-Schutz, Merge-Sperre, CI-Prüfungen)
pruefset/    Verhaltenstests je Karte der Top-Decks (Kennzahl Stufe 1, scripts/top_decks.py); gold/ = Gold-Set
reports/     arbeitslog.md (ein Eintrag je abgeschlossener Aufgabe), regel-luecken.md (Engine vs. Core Rules)
docs/regeln/ offizielle Core Rules (PDF + Text), verbindliche Regelquelle
ROADMAP.md   Stufen, Aufgaben, Status, Ziel-Messwerte
.claude/     Skills, Subagents, Hooks
```

Python 3, einzige Abhängigkeit: `pytest`.

## Befehle

```bash
python -m pytest -q                          # Regeltests (ca. 2 s)
python scripts/meta_radar.py --legend Sett   # Tierliste, Trend, Matchups, Fokus -> results/meta_radar.*
python scripts/consensus_list.py Sett        # Konsens-Liste einer Legende
python scripts/best_deck.py                  # erwartete Siegquote gegen das Feld
python scripts/fetch_data.py                 # Kartendaten (Galerie, Riftcodex) + data/sets.json aktualisieren
python scripts/import_meta.py                # meta_top3.json übernehmen, meldet fehlende Karten
python scripts/messung.py                    # komplette Messung (LookaheadBot, Seed 1+2, crossval), gut 2,5 h -> results/messung_<hash>.json
python scripts/messung.py --basis results/messung_<hash>.json   # zusätzlich Übernahmeregel gegen den Ausgangswert prüfen
python scripts/messung.py --schnell          # Vorprüfung mit GreedyBot (ca. 2 Min.), entscheidet nicht
python scripts/matchups.py --games 40 --legends 24 --seed 1 --procs 4 --bot lookahead   # Sim vs. echte Matchups (ca. 20 Min.)
python scripts/validate.py --games 40 --seed 1 --procs 4 --bot lookahead                # Sim vs. echte Legenden-Siegquoten (ca. 30 Min.)
python scripts/crossval.py --games 40 --legends 24 --seed 1 2 --procs 4 --bot lookahead # kreuzvalidierte Matchup-Vorhersage (ca. 40 Min.)
python scripts/tune_weights.py --games 400  # Bewertungsgewichte des LookaheadBots per Self-Play prüfen (ca. 20 Min.)
python scripts/top_decks.py -v              # Hauptkennzahl Stufe 1: Kartenplätze der Top-Decks korrekt -> results/top_decks_<commit>.md/.json
python scripts/top_decks.py --check          # wie in der CI: keine korrekte Prüfset-Karte verloren (Ratsche MIN_KORREKT)
python scripts/gold_set.py -v               # Gold-Kennzahl (#50): Gold-Karten korrekt ausgeführt -> results/gold_<commit>.json
python scripts/gold_set.py --check           # wie in der CI: keine Gold-Karte verloren (Ratsche MIN_GOLD, nach Verbesserungen anheben)
python scripts/parser_coverage.py            # Nebenwert: ehrliche Parser-Abdeckung + nicht verstandene Texte -> results/parser_coverage.md
python scripts/parser_coverage.py --check    # wie in der CI: 0 fehlende Karten, ehrliche Abdeckung >= MIN_STRENG / MIN_STRENG_ALL
python scripts/rueckwaertstest.py            # Parser-Stand vor einem Set gegen dieses Set (#49)
```

## Messbasis

Einzige Referenz für Vergleiche: **Commit `764d573`** (Kontrollwechsel L32, #84 / PR #111, alte Übernahmeregel erfüllt). Messdatei `results/messung_764d573.json`; Vorgänger `58c7cf7`
(#84 L29 / PR #108), `99d94dc`
(#84 L12 / PR #106), `d624865`
(#84 L11 / PR #99), `58f041f`
(#84 L8 / PR #85), `ab45687`
(#82 / PR #83), `cb68c46`
(#77 / PR #81), `10a0bd6`
(#75 / PR #80), `7f23cce`
(#74 / PR #79), `41b11bc`
(#70 / PR #76), `7a10aeb` (#65 / PR #68) und `a34a18b` (= Werte von `cf79be0`) in `results/messung_<hash>.json`. Daneben gemessen, aber nie Messbasis: `0eccfaf` (#101, Regel-Fix, `d624865` →
`0eccfaf` auf dem Stand vor L12); der Stand nach dem Merge von #101 ist ungemessen, der nächste Engine-PR misst zuerst
seinen Ausgangswert auf `main`. LookaheadBot, 40 Partien, 24 Legenden, reproduzierbar mit
`python scripts/messung.py`. Wird eine Änderung übernommen, ersetzt ihr Messwert diese Tabelle
(neuer Hash, Messdatei `results/messung_<hash>.json`). `--schnell` (GreedyBot) ist nur Vorprüfung
und entscheidet nichts.

| Messung (LookaheadBot, 40 Partien, Commit `764d573`) | Seed 1 | Seed 2 |
|---|---|---|
| `matchups.py`: Matchup-r / MAE / Feld-r | +0,25 / 18,6 / +0,45 | +0,22 / 19,8 / +0,45 |
| `validate.py`: Spearman vs. echte Siegquoten | +0,41 | +0,48 |
| `crossval.py`: Skill Simulation / Stärke / Stärke + Simulation | +4,6 % / +0,7 % / +3,9 % | +2,7 % / +0,7 % / +2,1 % |
| `top_decks.py` (Hauptkennzahl Stufe 1, #87, Stand `main` mit #101): korrekte Kartenplätze der sieben Top-Decks (Tests bisher fürs Sett-Deck) | 67/308 (21,8 %), Sett 32/44; 93/308 mit Test (51 Tests) | |
| `gold_set.py` (#50): Gold-Karten korrekt, bekannte Sets / Radiance (zurückgehalten) | 12/40 (30 %) / 4/20 (20 %) | |
| `parser_coverage.py` (Nebenwert, ehrliche Zählung): Turnierlisten / je Karte | 66,8 % / 45,1 % (alte Zählung bei der Umstellung 90,9 % / 63,5 %) | |

Die Simulation hat keine Vorhersagekraft für Matchups: kreuzvalidiert kaum besser als pauschal 50 %.

Der MAE ist mit 40 Partien je Matchup durch Stichprobenrauschen etwas höher als mit 100; Vergleiche
deshalb immer mit gleicher Partienzahl.

Skill = 1 − Fehler(Modell) / Fehler(pauschal 50 %), Leave-one-out über die 165 Matchups.
Skill > 0 heißt besser als 50 %; das Rauschen der echten Daten lässt höchstens +65 % zu.
Die Simulation hilft erst, wenn "Stärke + Simulation" auf beiden Seeds klar über "Stärke" liegt.

Gleicher Seed liefert exakt gleiche Zahlen. Zwischen Seeds schwankt die Matchup-r um ~0,05:
Verbesserungen unter diesem Wert sind Rauschen.

Bekannte Fehler: simulierte Matchups streuen ~3x so stark wie echte. Aggro-Decks
(Rengar, Fiora, Kai'Sa, Mordekaiser) werden überschätzt, reaktive Decks und Spezialmechaniken
(Irelia, Azir, Lillia, Ornn) unterschätzt.

Arbeitsplan seit dem Kurswechsel (18.12.2026, Einzelheiten in `ROADMAP.md`): 1. Top-Decks regelgetreu (Prüfset,
Legenden, Schlachtfelder, fehlende Bausteine nach Kopien), 2. Such-KI (ISMCTS, später Self-Play),
3. Trainingspartner (spielbar gegen den Bot), 4. Prüfstein auf den Top-Deck-Matchups, erst danach Deck-Optimierer.

## Aktuelle Empfehlung (Radiance, nach Bann vom 23.11.2026)

Sett – The Boss, 56,6 % erwartete Siegquote gegen das Feld (19.532 echte Partien).
Details: `results/empfehlung.md`.
