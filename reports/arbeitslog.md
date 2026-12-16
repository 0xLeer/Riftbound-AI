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

## 2026-12-17 · PR #47 · Arbeitslog als feste Regel

- **Ziel:** Jede abgeschlossene Aufgabe nachvollziehbar festhalten, auch Fehlschläge.
- **Versucht:** Regel in `CLAUDE.md` (Arbeitsregeln + Aufbau) aufgenommen, diese Datei mit
  Vorlage angelegt, Schritt "Dokumentieren" im Skill `sim-verbessern` ergänzt.
  CI-Job `arbeitslog` (`scripts/check_arbeitslog.py`, 6 Tests): PR wird rot, wenn er
  `riftbound/` oder `scripts/` ändert, aber keine neue `## `-Überschrift im Arbeitslog hinzufügt.
- **Nicht funktioniert:** nichts.
- **Messwerte:** keine (kein Engine-/Bot-Code berührt); `pytest -q` 163 → 169 passed.
- **Offene Fragen:** Sollen frühere Aufgaben (#37 bis #45) nachgetragen werden?
