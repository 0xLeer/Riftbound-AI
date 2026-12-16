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

## 2026-12-17 · #43 / PR #46 · Parser-Runden 8+9

- **Ziel:** Mehr Kartentexte verstehen (Abdeckung je Karte, #43), ohne Sim-Werte zu verschlechtern.
- **Versucht:** Runde 8/8b (Burn, Einheiten bereit, Might verdoppeln, Keyword-Auren, Kostensenkungen,
  Might nach Punkten/Ablage) und Runde 9 (Aufdecken+Ziehen, Team-Auren, Tianna, Karthus, Token-Auren,
  Keyword-Zeilen). Review-Fixes: Ephemeral Ward stirbt auch als Einheit, `enter_ready_turn` wird am
  Zugende zurückgesetzt, neuer Test `test_review_runde8_9`. CI-Ratsche MIN_COVERAGE 0.914.
- **Nicht funktioniert:** Ursprünglich enthielt PR 46 die Runden 8 bis 17 in einem Stück. Nach der
  neuen Regel (höchstens 2 Parser-Runden je PR) zurückgeschnitten; Runden 10 bis 17 liegen auf
  `backup/runden-8-17` und kommen paarweise. Der code-reviewer fand in den späteren Runden echte
  Regelfehler (Fiora ohne Eins-gegen-eins-Bedingung, Bullet Time erschöpft Runen statt Power zu zahlen,
  Stormbringer ohne Bewegungs-Auslöser, EMPOWERED-Effekte immer aktiv, Possession ändert den Besitzer);
  sie werden in den Folge-PRs behoben.
- **Messwerte:** siehe PR-Text (Lookahead, 40 Partien, Seed 1+2, Basis main cf79be0/ae8f160).
  Abdeckung Turnierlisten 90,9 → 91,5 %, je Karte 63,5 → 68,0 %. Tests 169 → 185.
- **Offene Fragen:** keine.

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
