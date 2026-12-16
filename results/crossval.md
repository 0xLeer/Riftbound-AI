# Kreuzvalidierte Matchup-Vorhersage

165 echte Matchups der 24 meistgespielten Legenden (11758 echte Partien), 100 simulierte Partien pro Matchup (greedy). Jedes Matchup wird ohne seine eigenen echten Daten vorhergesagt (Leave-one-out).

Skill = 1 − Fehler(Modell) / Fehler(pauschal 50 %), Fehler nach Partien gewichtet. **Skill > 0 heißt besser als 50 %.** "Erreichbar" ist die Grenze, die das Zufallsrauschen der echten Siegquoten zulässt.

| Modell | Skill Seed 1 | Skill Seed 2 | Fehler Seed 1 | Fehler Seed 2 | Favorit richtig |
|---|---|---|---|---|---|
| 50 % | +0.0% | +0.0% | 9.8 Pkt. | 9.8 Pkt. | 50% / 50% |
| Stärke | +0.7% | +0.7% | 9.8 Pkt. | 9.8 Pkt. | 59% / 59% |
| Simulation | +1.0% | -0.5% | 9.8 Pkt. | 9.8 Pkt. | 56% / 55% |
| Stärke + Simulation | +0.8% | -0.5% | 9.8 Pkt. | 9.8 Pkt. | 59% / 61% |
| (erreichbar) | +65.2% | +65.2% | 5.8 Pkt. | 5.8 Pkt. | |

## Lesart

* **Simulation** gegen **50 %**: Hat die Simulation allein Vorhersagekraft?
* **Stärke + Simulation** gegen **Stärke**: Trägt die Simulation etwas bei, das die echten Gesamt-Siegquoten nicht schon wissen? Erst dann ist sie für Matchup-Fragen nützlich.
* Unterschiede zwischen den Seeds zeigen das Rauschen der Simulation.
