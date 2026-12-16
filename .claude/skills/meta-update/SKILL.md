---
name: meta-update
description: Riftbound-Meta-Daten aktualisieren (Karten, Turnierlisten, Siegquoten) und den Meta-Radar neu erzeugen. Nutzen bei neuem Set, neuem Bann oder neuer Turnierwoche.
---

# Meta-Update

Ziel: frische echte Daten einspielen, auswerten und fehlende Karten melden.
Jeden Schritt dem Nutzer kurz auf Deutsch erklären (was und warum).

## 0. Vorab klären

- Aktuelles Set, letzter Bann, gewünschte Fokus-Legende. Set-Start und Bann-Datum
  frisch nachschlagen (playriftbound.com, riftbound.zone), nicht aus dem Gedächtnis.
- Stand vorher merken: `ls data/history/` und die Top 8 aus `results/meta_radar.md`.

## 1. Browser-Exporte (macht der Nutzer in Chrome)

Die drei Skripte laufen in der Browser-Konsole (F12 -> Konsole -> Skript einfügen).
Chrome muss riftdecks.com erlauben, mehrere Dateien herunterzuladen.

1. **Karten:** zuerst automatisch: `python scripts/fetch_data.py` (lädt Galerie und Riftcodex,
   baut `data/sets.json` neu, meldet neue Karten und Parser-Abdeckung je Set). Nur wenn
   playriftbound.com nicht erreichbar ist: https://playriftbound.com/en-us/card-gallery/ ->
   `scripts/browser/1_karten.js` -> Datei, dann `python scripts/fetch_data.py --gallery-file <Datei>`
2. **Turnierlisten:** https://riftdecks.com/riftbound-tournaments -> in
   `scripts/browser/2_turnierlisten.js` oben `SINCE` (Set-Start/Bann-Datum) und `META_TAG`
   anpassen -> ausführen (10-20 Min.) -> `data/meta_top3.json`
3. **Siegquoten:** https://riftdecks.com/stats/winrate (aktuelles Metagame wählen) ->
   `scripts/browser/3_siegquoten.js` -> `data/winrate_matrix.json`

Claude ändert diese Dateien nie selbst (Hook-Schutz). Nur die SINCE/META_TAG-Zeilen im
Browser-Skript darf Claude anpassen.

## 2. Importieren

```bash
python scripts/import_meta.py
```
Schreibt `data/meta_decks.json` und `data/meta_rows.json`. Die Zeile
`Fehlende Kartennamen: ...` dem Nutzer vollständig melden. Abhilfe: Schritt 1.1 wiederholen,
oder die Karte (Daten von playriftbound.com bzw. riftdecks.com) in `data/extra-cards.json`
nachtragen und den Import erneut ausführen, bis nichts mehr fehlt.

## 3. Auswerten

```bash
python scripts/meta_radar.py --legend <Legende>
python -m pytest -q
```
Der Radar archiviert die neue Winrate-Matrix automatisch in `data/history/` (Trend).
Ergebnis: `results/meta_radar.md` und `results/meta_radar.html`.

## 4. Optional: Simulation gegen das neue Set prüfen

```bash
python scripts/matchups.py --games 100 --legends 24 --seed 1 --procs 4
```
Ergebnis als Forschungswert berichten, nicht als Entscheidungsgrundlage.

## 5. Bericht an den Nutzer

- Anzahl Partien, Turniere, Listen; fehlende Karten (oder "keine")
- Top 8 der Tierliste und Veränderung gegenüber dem vorherigen Stand
- Fokus-Legende: erwartete Siegquote, kritische Matchups
- Hinweis: Unterschiede unter ~2 Prozentpunkten liegen oft im Rauschen
- Änderungen auf einem Branch committen und als PR vorschlagen
