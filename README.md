# riftbound-ai

Simulationsumgebung für Riftbound: Decks spielen tausende Partien gegeneinander,
um Matchups, Tierlisten und später optimale Spielweisen zu finden.

## Stand v0.3

| Bereich | Status |
|---|---|
| Kartendaten | ca. 1.200 Karten aus allen Sets inkl. Radiance: offizielle Kartengalerie (playriftbound.com), ergänzt durch Riftcodex, GitHub und riftdecks.com |
| Metadecks | 249 echte Turnierlisten aus 51 Legenden: pro Legende die 3 am besten platzierten Listen (Platz/Teilnehmer) aus Radiance-Turnieren seit dem Bann am 23.11.2026, dazu RC Las Vegas und Qingdao Regional. Feld-Statistik aus 33 Events mit 64+ Spielern (data/meta_rows.json) |
| Regelgerüst | Phasen, Runen (Energie/Power), Bewegung, Kampf, Erobern/Halten, 8 Punkte, Final-Point-Regel, Burn Out, Mulligan |
| Effekt-System | Text-Parser übersetzt Kartentexte in Effekte (Ziehen, Schaden, ±Might, Stun, Töten, Zurück auf die Hand, Token, Runen, Konter, Zusatzzug ...) und Auslöser (Ausspielen, Angriff, Erobern, Halten, Bewegen, Tod). Versteht ca. 90 % der Kartentexte in den Turnierlisten (`scripts/parser_coverage.py`) |
| Zauber & Kampf | Zauber (normal/ACTION/REACTION), Ausrüstung, Token, Showdowns mit abwechselnden Kampftricks, AMBUSH, Konter im fremden Zug, TANK/BACKLINE, Stun, Buffs |
| Legenden | Fähigkeiten von 26 meistgespielten Legenden (`riftbound/legends.py`) |
| Realitätscheck | `scripts/validate.py` vergleicht die simulierte Siegquote pro Legende mit echten Daten. Gegen echte Siegquoten aus 19.532 Partien: Rangkorrelation **+0,35**. Gegen Platzierungen: +0,20 (v0.1: +0,09). Die Simulation ist damit noch **nicht** genau genug für Deck-Entscheidungen |
| Neu in v0.3 | Aktivierbare Fähigkeiten, Ressourcen-Ausrüstung (Seal of Focus, Gold ...), Empower, HIDDEN, Showdowns auch auf leeren Schlachtfeldern, Reaktions-Fenster am Zugende, Ressourcen für Reaktionen zurückhalten |
| **Deck-Empfehlung** | `scripts/best_deck.py` (erwartete Siegquote gegen das Meta-Feld aus echten Matchup-Daten) und `scripts/consensus_list.py` → `results/empfehlung.md` |
| Noch offen | HIDDEN, XP/Level, Empower, Kopier-/Tausch-Effekte, restliche Legenden, viele Sonderfälle; Bots sind noch einfache Heuristiken |
| Bots | RandomBot, GreedyBot (Heuristik), **LookaheadBot**: spielt pro Zug die 6 besten Kandidaten je 3-mal mit neu gemischten verdeckten Karten bis zum eigenen nächsten Zug durch (gewinnt ca. 66 % gegen GreedyBot) |
| Tempo | ca. 400 Partien pro Sekunde mit echten Turnierdecks |

**Wichtig:** Die Simulation stimmt bisher nur mäßig mit echten Ergebnissen überein.
Die Deck-Empfehlung in `results/empfehlung.md` beruht deshalb auf echten Partien
(Winrate-Matrix), nicht auf der Simulation.

## Meta-Update in 5 Schritten (für jedes neue Set oder neue Turnierwoche)

1. **Karten:** https://playriftbound.com/en-us/card-gallery/ öffnen, F12 → Konsole,
   `scripts/browser/1_karten.js` einfügen → Datei nach `data/playriftbound-cards.json`
2. **Turnierlisten:** https://riftdecks.com/riftbound-tournaments öffnen, in
   `scripts/browser/2_turnierlisten.js` oben `SINCE` (Set-Start oder letzter Bann) und
   `META_TAG` anpassen, in der Konsole ausführen (10–20 Min.) → `data/meta_top3.json`,
   danach `python scripts/import_meta.py` (meldet fehlende Karten)
3. **Siegquoten:** https://riftdecks.com/stats/winrate öffnen (aktuelles Metagame wählen),
   `scripts/browser/3_siegquoten.js` ausführen → `data/winrate_matrix.json`
4. **Auswerten:** `python scripts/meta_radar.py --legend <deine Legende>`
   → `results/meta_radar.html` im Browser öffnen (Tierliste, Trend seit letztem Update,
   Matchups, Fokus auf deine Legende, Konsens-Listen der Top-Legenden)
5. **Optional – Simulation prüfen:** `python scripts/matchups.py` zeigt, wie gut die
   Simulation das neue Set trifft

Jede neue Siegquoten-Datei wird automatisch in `data/history/` archiviert, so
entstehen über die Zeit Trendlinien.

## Wie weit kann man der Simulation trauen? (Stand 15.12.2026)

| Prüfung | Ergebnis |
|---|---|
| Legenden-Rangfolge vs. echte Siegquoten (31 Legenden) | Rangkorrelation +0,35 |
| Einzelne Matchups vs. echte Matchups (165 Paarungen) | Korrelation +0,16, mittlerer Fehler 24 Punkte (Rauschen der echten Daten: 6) |
| Kreuzvalidierte Vorhersage einzelner Matchups | nicht besser als pauschal 50 % |

Fazit: Die Simulation ist ein **Forschungswerkzeug**, keine Entscheidungsgrundlage.
Sie ist deutlich zu extrem (simulierte Matchups streuen fast dreimal so stark wie
echte) und überschätzt einheitenlastige Aggro-Decks, während sie Decks mit vielen
Reaktionen, Ausrüstung und Spezialmechaniken (Irelia, Azir, Lillia, Ornn)
unterschätzt. Entscheidungen trifft der Meta-Radar auf Basis echter Partien.

Größte bekannte Lücken (Reihenfolge = vermutete Wirkung):
1. Bot-Spielweise reaktiver Decks (Ressourcen offen halten, Mehrfachangriffe durch Bereitmachen)
2. Deck-spezifische Mechaniken: Sand-Soldaten/WEAPONMASTER (Azir), Ausrüstung → Einheit (Orianna),
   Tausch-/Kopiereffekte (Switcheroo, Tideturner, Temporal Breach, Mirror Image)
3. XP/Level, Flow, Show Off, Predict
4. Fähigkeiten der restlichen Legenden

## Starten

```bash
pip install -r requirements.txt
python -m pytest -q                         # Regeltests
python scripts/run_tournament.py --games 40 # Auto-Decks aller Legenden
python scripts/run_meta.py --games 4        # alle Turnierdecks gegeneinander -> results/meta_report.md (ca. 5 Min.)
python scripts/validate.py --games 40       # schneller Realitätscheck (ca. 30 Sek.)
python scripts/meta_radar.py --legend Sett  # Meta-Radar (Markdown + HTML)
python scripts/matchups.py                  # Simulation auf Matchup-Ebene prüfen
python scripts/best_deck.py                 # Rangliste: erwartete Siegquote gegen das Meta-Feld
python scripts/consensus_list.py Sett       # Konsens-Liste aus den bestplatzierten Listen
python scripts/validate.py --games 16 --bot lookahead  # mit vorausschauendem Bot (ca. 15 Min.)
```

## Aufbau

```
riftbound/
  cards.py    Karten laden, Keywords erkennen, Abdeckung messen
  decks.py    Decklisten + Auto-Deckbauer pro Legende
  engine.py   Regel-Engine (Zustand, legale Aktionen, Showdowns, Kampf, Punkte)
  effects.py  Kartentext -> Effekte und Auslöser
  legends.py  Fähigkeiten der Legenden
  bots.py     Spieler-Bots
  sim.py      Matches und Rundenturnier
  meta.py     Turnier-Decklisten importieren
scripts/      Turnier, Datenupdate
tests/        Regeltests
data/         Kartendaten und Turnierdecks (Quellen in data/SOURCES.md)
```

## Roadmap

1. Kartendaten regelmässig aktualisieren (Riftcodex, Download über den Browser)
2. ~~Effekt-System~~ (v0.2) – weiter ausbauen: HIDDEN, XP, Empower, restliche Legenden
3. ~~Echte Metadeck-Listen importieren~~ (erledigt, `riftbound/meta.py`)
4. ~~Vorausschauender Bot~~ (LookaheadBot) – als Nächstes: MCTS, danach Self-Play mit Reinforcement Learning
   (gymnasium + stable-baselines3)
5. Deck-Optimierung: Karten tauschen und gegen das Meta-Feld testen
