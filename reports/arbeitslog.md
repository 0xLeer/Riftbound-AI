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
