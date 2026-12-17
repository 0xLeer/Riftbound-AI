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

## 2026-12-17 · Refs #49 · Parser-Runde Schaden (Nachtplan Aufgabe 3)

- **Ziel:** Eine allgemeine Parser-Runde für den Effekttyp Schaden (Kemals Wahl aus #49), gemessen an der Gold-Kennzahl
  und der vollen Lookahead-Messung.
- **Versucht:** Allgemeine Ziel-Grammatik in `effects.py` (Ort: here/in combat/in base/at a battlefield/alle
  Schlachtfelder; Wert: Might/SHIELD/ASSAULT): "deal damage equal to … to all/an enemy unit(s) <Ort>" → `stat_damage`,
  "deal N to all/each (other) enemy units <Ort>" → `damage_all` mit Ort, "(they|each player) burn N" und Keyword-Zeile
  BURN N → `burn`. Engine: `_enemies_where`, `_fx_stat_damage`, `_fx_burn`. 17 Karten ändern ihr Skript (u. a.
  Anivia/Forgefire/Renekton treffen jetzt nur noch "here" statt alle Schlachtfelder). Review-Fixes: `stat_damage` als
  Removal und nutzbarer Zauber (Stormbringer wurde sonst nie gespielt), Burn Out auch beim BURN aus leerem Deck
  (Regel 432.1.b, gemeinsame Hilfsfunktion mit `_draw`), Kampfschaden außerhalb eines Kampfs wird nicht angeboten,
  Einzelziel "at a battlefield" auf jedem Schlachtfeld.
- **Nicht funktioniert:** Gold-Kennzahl unverändert (keine der 60 Gold-Karten hängt allein an diesen Mustern).
  Stormbringer: Quelle "in your base" und "then move your unit there" fehlen noch (zählt ehrlich als Teiltreffer).
  Endless Riches / Forgotten Relic: nur der Burn-Teil verstanden. Blade Twirler und Burn Away nicht erkannt.
  Die Lookahead-Messung brach in der Nacht zweimal durch Container-Neustarts ab; der dritte Lauf wurde nach Kemals
  Kurswechsel (17.12. 09:00: keine Parser-Runden mehr) abgebrochen. Runde wird nicht übernommen.
- **Messwerte:** Gold bekannt 12/40 → 12/40, Radiance 3/20 → 3/20 (`results/gold_889a959.json`). Ehrliche Abdeckung
  Turnierlisten 66,3 % → 66,5 %, je Karte 44,5 % → 45,2 %. Lookahead-Messung: keine (abgebrochen). pytest 176 → 189.
- **Offene Fragen:** Laut #49 ist Bewegen/Zurückholen (16) häufiger als Schaden (10); nächste Runde Bewegen? Größter
  einzelner Hebel danach wohl der Auslöser "attack or defend" (die Engine kennt kein Verteidigen-Ereignis).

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
