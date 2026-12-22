# Regel-Lücken: engine.py gegen die Core Rules

Stand: 2026-12-17, Abdeckungsprüfung 2026-12-18, Prüfset der Top-Decks 2026-12-19 · Issue #63 · Regelfassung: `docs/regeln/riftbound-core-rules-2026-10-09.txt`
(offizielle Core Rules, "Last Updated: 2026-10-09") · Code: `riftbound/engine.py` auf `13f4ffe`

Geprüft vom Subagenten `regel-pruefer` in zwei Durchgängen (A: Aufbau, Runen, Zug, Chain/Showdown,
Scoring; B: Kampf, Einheiten, Ausrüstung, Aktionen, Keywords), jeweils die ganze `engine.py`.
Die Kernbefunde (L1–L4, L6, L7, L9) wurden zusätzlich von Hand im Code und im Regeltext nachgesehen.
Nur Analyse, kein Engine-Code geändert.

**Art:** *falsch* = Regel verletzt, *fehlt* = Regel nicht umgesetzt, *vereinfacht* = bewusst oder
strukturell vereinfacht. **Auswirkung** ist eine Vermutung, nicht gemessen. Jede Behebung ist eine
Engine-Änderung und läuft über die Übernahmeregel für Regel-Fixes (`CLAUDE.md`, Skill `sim-verbessern`):
Regelzitat, fehlschlagender Test, Gold-Set nicht schlechter, Messwerte berichtet (kein Veto).

## Übersicht

| # | Regel | engine.py | Art | Auswirkung (vermutet) |
|---|---|---|---|---|
| L1 | 325–340 Chains, Priorität | 986–1030 (`_offer_counter`), 991, 1057–1062 | ~~fehlt~~ behoben | **behoben** (#77 PR #81, #82 PR #83): Chain für Zauber und aktivierte Fähigkeiten, auch im Showdown, Antworten in mehreren Stufen, Ziele fest. Rest: ausgelöste Fähigkeiten nicht auf der Chain, Antwortwahl als Mindestentscheidung |
| L2 | 814.1.c Shield / 807.1.c Assault bei der Tödlichkeit | 1754–1759 (`_lethal`), 1858–1868 (`_assign`), 1870–1877 | ~~falsch~~ behoben | **behoben** in PR #68 (#65), von Kemal trotz Übernahmeregel übernommen |
| L3 | 191.3.a Zielwahl; Ziele auch in der Basis | 1075–1083 (`_enemy_targets`), 1176–1178, 806–825 | ~~falsch~~ behoben | **behoben** in #70 (Regel-Fix-PR) |
| L4 | 170.8–170.10, 190.6 Schlachtfeld-Fähigkeiten | 166–172, 257, 291 (`Battlefield.card` nie gelesen) | ~~fehlt~~ Teil behoben | **teilweise behoben** in PR #80 (#75): 22 Schlachtfelder (ca. 2/3 der Schlachtfeld-Plätze in Turnierlisten) in `riftbound/battlefields.py`, dazu Valley of Idols aus dem Sett-Deck (#87, 19.12.2026); übrige ohne Wirkung |
| L5 | 806.1.c.2 / 813.1.c.2 Fähigkeiten mit ACTION/REACTION im Showdown | 739–754 (`ability_actions`), 1839–1856 | ~~fehlt~~ behoben | **behoben** in PR #81 (#77); Wirkung gering, weil der Parser kaum ACTION/REACTION-Fähigkeiten mit Effekt erkennt (nur Azir) |
| L6 | 719.5, 459.1 Ausrüstung bleibt beim Tod der Einheit | 1751 (`_kill`), 1198, 1486, 1496, 1513, 1619 | ~~falsch~~ behoben | **behoben** in #70 (Regel-Fix-PR) |
| L7 | 468.3.a/d Kampf gewonnen nur bei alleinigem Überleben | 1904–1907 | ~~falsch~~ behoben | **behoben** in PR #68 (#65), von Kemal trotz Übernahmeregel übernommen |
| L8 | 467.2.c Schadensverteilung durch den Spieler | 1858–1868 (`_assign`) | ~~vereinfacht~~ behoben | **behoben: Teilmenge mit größtem Wert innerhalb der Regelreihenfolge** (PR #85, #84) |
| L9 | 316.5.b, 335 kein Spielfenster am Zugende | 499–508 (`end_turn`), 1829–1837 | ~~falsch~~ behoben | **behoben** in PR #79 (#74) |
| L10 | Verteidigungs-Auslöser ("when I defend") | 1805–1808; `effects.py:501` | ~~fehlt~~ behoben | **behoben**: "When I (attack or) defend" lösen aus, Verteidiger-Auslöser vor Angreifer-Auslösern (466.2.d.1, 340.1) |
| L11 | 191.3.a / 191.5.c übrige Zielwahl per Faustregel | 1085–1089, 1110, 1171–1194, 1238, 1310, 1489 | ~~vereinfacht~~ teilweise behoben | **teilweise behoben: Abwerfen wählt der Abwerfende (423.1.a); übrige Zielwahl weiter per Faustregel** (PR #99, #84) |
| L12 | 144.3.b Bewegung mehrerer Einheiten von verschiedenen Orten | 716–729 | ~~vereinfacht~~ behoben | **behoben: Bewegung mehrerer Einheiten von verschiedenen Orten (144.3.b)** (PR #106, #84) |
| L13 | 811.1.b Hidden ignoriert die Grundkosten (auch Power) | 900–904, 707, 852 | ~~falsch~~ behoben | **behoben** |
| L14 | 809.1.c Deflect = Zusatzkosten | 1082–1083 | ~~falsch~~ behoben | **behoben**: DEFLECT-Ziel nur gegen X Power, bezahlt beim Auflösen (vereinfacht: nicht beim Ausspielen) |
| L15 | 468.1.a.1 Combat Cleanup heilt alle Einheiten | 1902–1903 | ~~falsch~~ behoben | **behoben** |
| L16 | 468.3.a Sieg, wenn eine Seite im Showdown verschwindet | 1883–1893 | ~~falsch~~ behoben | **behoben** |
| L17 | 473.2.c Erobern höchstens einmal je Zug | 552–553, 1886–1892, 1912–1918 | ~~falsch~~ behoben | **behoben** (auch Hold-Auslöser nur beim Werten) |
| L18 | 812.1.c Legion zählt nur Karten des laufenden Zugs | 469–471, 631–643, 1020–1023 | ~~falsch~~ behoben | **behoben** |
| L19 | 811.1.b Hidden erst ab dem Folgezug, auch im Showdown | 1851–1855 | ~~falsch~~ behoben | **behoben** |
| L20 | 190.4.b, 323.5 Kontrolle ändert sich nicht im Showdown | 1793–1798 (`_check_deaths`) | ~~falsch~~ behoben | **behoben** |
| L21 | 432.3 Burn Out wiederholt sich bei leerem Deck und Abfall | 534–541 | ~~falsch~~ behoben | **behoben** |
| L22 | 194.2, 323.1 Sieg erst im Cleanup, mehr Punkte als der Gegner | 546–549 (`_gain_points`) | ~~vereinfacht~~ behoben | **behoben**: Sieg nur mit mehr Punkten als der Gegner (474) |
| L23 | Randfälle Keywords und Ausrüstung | 134–135, 482, 952, 1572, 1082, 1635, 1682, 1861–1868 | ~~falsch~~ Teil behoben | **teilweise behoben**: SHIELD/ASSAULT addiert, TEMPORARY an angehängter Ausrüstung inaktiv, Stun verbietet Bewegen nicht. Kein Fehler: "can't be chosen" (Kartentext nennt Fähigkeiten) und Vex `cant_move` (Kartentext) |
| L24 | 712–715 Bonus Damage, 820 Repeat | nicht vorhanden | ~~fehlt~~ Teil behoben | **teilweise behoben**: REPEAT mit Energie/Power-Kosten (bezahlt, wenn möglich und sinnvoll); Bonus Damage, "REPEAT — Discard" und mehrfache REPEAT-Kosten fehlen |
| L25 | 347.2.a Showdown endet erst nach allen Pässen | 39, 1812 (`MAX_SHOWDOWN_STEPS = 8`) | vereinfacht | gering (Schutzgrenze) |
| L26 | 356.4.e Spieler wählt Reihenfolge der Rabatte | 622–657 (`cost`) | vereinfacht | gering |
| L27 | 143.2.c Might darf auf 0 fallen (Verkleinern ohne Untergrenze 1) | 1343–1352 (`_fx_shrink`, `_fx_shrink_all`) | ~~falsch~~ behoben | **behoben** (Might nicht unter 0 geführt, 143.2.c.1 vereinfacht) |
| L28 | 190.3.a, 452 Kampf auch durch Ziehen, Token "here", Tausch, Blink | 1727–1736, 1391–1407, 1437–1455, 1769–1777 | ~~fehlt~~ behoben | **behoben**: nach jeder Aktion und der Beginning Phase umkämpfte Felder prüfen |
| L29 | 315.2.a, 316.4, 317.1.a, 390 Phasen- und verzögerte Auslöser | 476–536, `effects.py:540–556` | ~~fehlt~~ behoben | **behoben: Auslöser zu Beginn der Beginning Phase und am Zugende (315.2.a, 317.1.a)** (PR #108, #84) |
| L30 | 819.1.b–d Quick-Draw im Showdown | 1892–1909, `effects.py:22` | ~~fehlt~~ behoben | **behoben** (auch Jax); Reaction-Timing außerhalb von Showdowns fehlt |
| L31 | 321, 158.3 kein Cleanup während der Auflösung | 1105, 1221, 1705 | ~~falsch~~ behoben | **behoben**: Tode und Showdowns erst nach der vollständigen Auflösung |
| L32 | 127, 182, 191.2 Besitzer ≠ Kontrolleur | `Unit.owner` (108) | ~~fehlt~~ behoben | **behoben: Besitzer und Kontrolleur getrennt, Possession und Hostile Takeover (127, 182, 191.2)** (PR #111, #84) |
| L33 | 487.5 Schlachtfeld zufällig aus drei | `meta.py:63`, 257 | ~~falsch~~ behoben | **behoben** in PR #80 (#75) |
| L34 | 811.1.d.2 verdeckter Zauber zielt nur am eigenen Schlachtfeld | 717–723, 1016–1023 | ~~falsch~~ behoben | **behoben** |
| L35 | 187 Token-Eigenschaften (Bird DEFLECT, Tags) | 46–54, `effects.py:342–344` | ~~falsch~~ behoben | **behoben** |
| L36 | 831 Disarm | `effects.py:23–24` | ~~fehlt~~ behoben | **behoben**; verliehenes DISARM ("Your Mechs have DISARM") fehlt (Parser) |
| L37 | 107.3.f, 128 verdeckte Karten privat (Bot-Ebene) | `determinize` 306–313 | falsch | gering |
| L38 | 478.4, 708, 710 MIGHTY-Schlüsselwörter nach aktueller Might | `Unit.kw` (`mighty` zwischengespeichert), `legal_actions` (Ganker), `_waehlbar` (DEFLECT) | ~~falsch~~ teilweise behoben | **teilweise behoben** (Prüfset Sett-Deck, #87, #101): GANKING aus "While I'm MIGHTY" gilt sofort und endet sofort (Fiora, Victorious), ebenso GANKING aus "Friendly units here have" an Ausrüstung (Portable Portal); offen: DEFLECT bei der Zielwahl ohne Might-Filter (Schaden, Stun), Ausbau mit #112 |
| L39 | 822.1.d AMBUSH als Verb (Errata Rengar, Trophy Hunter) | `showdown_options` | ~~falsch~~ behoben | **behoben** (#87): im Showdown an ein Schlachtfeld mit Gegnern, auch ohne eigene Einheiten |
| L40 | 830.1.b, 830.1.b.1 DEPLOY an jedes Schlachtfeld, Wahl des Spielers | `legal_actions` (eine Option, Ort wählte `_deploy_spot`) | ~~vereinfacht~~ behoben | **behoben** (#87): je Schlachtfeld eine Option |
| L41 | 822.1.b AMBUSH im Showdown an andere Schlachtfelder mit eigenen Einheiten | `showdown_options` (nur das Showdown-Feld) | unklar | zu prüfen (#102) |
| L42 | 466.1, 466.2.c.3 Kampf nach einem Showdown ohne Kampf (Einheit per AMBUSH hineingespielt) | `_showdown_ablauf`, `_combat` (`kampf=False`) | falsch | offen (#102): Kampfschaden ohne Bezeichnungen und ohne attack/defend-Auslöser; betrifft Rengar - Trophy Hunter |
| L46 | 807.1.c, 814.1.c, 709 ASSAULT/SHIELD-Bonus zählt nicht zur Might | `might()` 450–478, `combat_might` 2387 | falsch | offen: Bonus nur in `combat_might`; Einheit wird dadurch nicht MIGHTY, "becomes Mighty" und "While I'm MIGHTY" (Fiora) greifen nicht (gemeldet aus #89) |

## Details

### L1 · Keine Chain und keine Priorität (Kandidat bestätigt)
- **Regel:** 327–340: Auf jeden Zauber und jede Fähigkeit können alle Spieler reihum mit Reactions
  antworten, aufgelöst wird von oben.
- **engine.py:** Zauber lösen sofort auf (991). Einzige Antwort ist `_offer_counter` (996–1030): nur der
  Gegner, nur einmal, nur Konter-Karten, kein Zurückkontern. Ausgelöste Fähigkeiten laufen ohne
  Antwortfenster (`_trigger`, 1057–1062). Nur indirekt im Docstring (15–18) erwähnt.
- **Auswirkung:** Schutz-, Pump- und Rettungs-Reactions gegen Entfernung sind außerhalb von Showdowns
  unmöglich. Passt zum bekannten Fehlerbild "reaktive Decks (Irelia, Lillia) unterschätzt".
- **Test:** Gegner wirkt "Kill a unit"; mit einer REACTION "give a unit SHIELD/prevent" auf der Hand
  muss vor der Auflösung eine Antwort möglich sein.

### L2 · SHIELD/ASSAULT zählen beim Sterben nicht mit (neu)
- **Regel:** 814.1.c: Shield ist kurz für "While I am a defender, I have +X [M]"; 807.1.c entsprechend
  für Assault. Die Might steigt also auch für die Frage, ob die Einheit stirbt.
- **engine.py:** Nur `combat_power` (1870–1877) rechnet ASSAULT/SHIELD dazu, also nur beim
  ausgeteilten Schaden. `_lethal` (1754–1759) und `_assign` (1864–1865) nutzen `self.might(u)` ohne
  beides. Ein 3er-Verteidiger mit SHIELD 2 stirbt an 3 statt an 5 Schaden. Gleiches gilt für
  Legenden-Kampfboni (`legends.py:190–195`, z. B. Master Yi allein verteidigend).
- **Auswirkung:** Alle Decks mit SHIELD/ASSAULT und Kampftricks "give SHIELD 3". Defensive Decks eher
  unterschätzt.
- **Test:** 3er-Verteidiger mit SHIELD 2 gegen 4er-Angreifer überlebt.

### L3 · Entfernung trifft keine Einheiten in der Basis (Kandidat Zielwahl, verschärft)
- **Regel:** 191.3.a: der Spieler wählt die Ziele. Texte wie "deal 3 to a unit" sind nicht auf
  Schlachtfelder beschränkt.
- **engine.py:** `_enemy_targets` (1075–1083) liefert ohne `combat_bf` nur Einheiten an
  Schlachtfeldern; der Basis-Zweig (`at_bf_only=False`) wird nie aufgerufen. `_fx_damage_all`
  (1176–1178) trifft nur Schlachtfelder. `_spell_has_use` / `_effects_have_use` (779–788, 816–825)
  bieten Entfernung nur an, wenn Gegner an einem Schlachtfeld stehen. Der Parser legt "kill a unit"
  und "kill a unit at a battlefield" zusammen (`effects.py:233`, ebenso `effects.py:104`).
- **Auswirkung:** Kontroll- und Schadensdecks geschwächt, Decks, die Einheiten in der Basis halten,
  gestärkt.
- **Test:** Gegner hat nur eine 2er-Einheit in der Basis; "Deal 3 to a unit" ist legal und tötet sie.

### L4 · Schlachtfelder haben keine Wirkung (Kandidat bestätigt)
- **Regel:** 170.8–170.10, 190.6: Schlachtfelder haben passive, ausgelöste und aktivierbare Fähigkeiten.
- **engine.py:** `Battlefield.card` (Feld bei 166–172) wird nur gesetzt (257) und beim Klonen
  kopiert (291), nirgends gelesen.
- **Auswirkung:** Punkt-, Zieh- und Might-Effekte der Schlachtfelder fehlen, ebenso die Wahl des
  Schlachtfelds als Teil der Deckstrategie. Systematisches Rauschen in allen Matchups.
- **Test:** Schlachtfeld mit "At the start of each player's first Beginning Phase, that player gains
  1 point" (Beispiel in 190.6.b): beide Spieler haben nach ihrem ersten Zugbeginn 1 Punkt.

### L5 · Aktivierte Fähigkeiten im Showdown nicht nutzbar
- **Regel:** 806.1.c.2 / 813.1.c.2: Fähigkeiten mit ACTION/REACTION sind im Showdown nutzbar.
- **engine.py:** `ability_actions` (739–754) kann `combat_bf`, wird aber nur aus `legal_actions` mit
  `combat_bf=None` aufgerufen (711). `showdown_options` (1839–1856) bietet nur Zauber, AMBUSH und
  verdeckte Karten.
- **Test:** Ausrüstung mit "exhaust: ACTION — +2 might this turn" ist im Showdown aktivierbar.

### L6 · Angelegte Ausrüstung landet im Abfall (neu)
- **Regel:** 719.5: Verlässt die Einheit das Spielfeld, lösen sich angehängte Karten und bleiben, wo
  sie sind; 459.1: die Ausrüstung wird im nächsten Cleanup zur Basis zurückgerufen.
- **engine.py:** `_kill` 1751 und `_fx_bounce` 1198, `_fx_banish` 1486, `_fx_tuck` 1496,
  `_fx_return_self` 1513 legen sie in den Abfall, `_fx_bounce_all` 1619 auf die Hand. Nur `_fx_blink`
  (1722) behält sie in der Basis, dort aber zwangsweise erschöpft.
- **Auswirkung:** Ausrüstungsdecks (Ornn, Azir, EQUIP-Listen) unterschätzt; passt zu "Ausrüstung
  drückt die simulierte Siegquote" (PROJEKT Abschnitt 5). Gegenläufig wirkt die dokumentierte
  Vereinfachung "EQUIP kostenlos" (962–972), und lose Ausrüstung lässt sich ohne Equip-Aktivierung
  kaum neu anlegen.
- **Test:** Einheit mit Ausrüstung stirbt im Kampf; Ausrüstung liegt danach in `players[p].gear`.

### L7 · "Kampf gewonnen" bei beidseitigem Überleben (Kandidat bestätigt)
- **Regel:** 468.3.a: gewonnen hat nur, wer als einziger Einheiten übrig hat; 468.3.d: sonst
  "No Result".
- **engine.py:** 1904–1907 ruft `_trigger(u, "win_combat")` für `att_left + dfn_left` auf, also auch
  bei Patt (danach Rückruf der Angreifer, 1919–1922). Die Legenden-Hooks 1908–1911 sind richtig
  bedingt.
- **Auswirkung:** Karten mit "When I win a combat" (z. B. Draven Vanquisher, Gold-Token) werden
  überschätzt.
- **Test:** 2er gegen 5er, beide überleben: kein win_combat-Auslöser.

### L8 · Schadensverteilung automatisch (Kandidat bestätigt, Vereinfachung)
- **Regel:** 467.2.c: jeder Spieler verteilt; bei gleicher Priorität wählt er die Reihenfolge
  (467.2.c.7).
- **engine.py:** `_assign` (1858–1868) sortiert nach damage_last, TANK, Backline, Rest-Leben und tötet
  immer die schwächsten zuerst. TANK-Pflicht (815.1.b), Backline (826.3), Tank vor Backline
  (467.2.c.8) und Prevent sind korrekt. Übriger Schaden wird verworfen statt der letzten Einheit
  zugewiesen (467.2.c.4), aktuell ohne Wirkung.
- **Auswirkung:** Nie gezielt der Champion statt zweier Token; Token-Decks gewinnen Kämpfe eher zu oft.
- **Test:** 5 Schaden gegen 5er-Champion und zwei 1er-Token: "Champion töten" muss wählbar sein.

### L9 · Spielfenster am Zugende
- **Regel:** 316.5.b: im Neutral Open spielt nur der aktive Spieler; 335: ohne Chain keine Priorität.
- **engine.py:** `end_turn` (499–508) lässt den nicht aktiven Spieler bis zu 3 REACTION-Zauber spielen
  (`end_of_turn_options`, 1829–1837). Der LookaheadBot erbt das (`bots.py:225`), das Fenster wirkt also
  in der Messung. Im Code kommentiert, aber regelwidrig.
- **Auswirkung:** Decks mit REACTION-Zieh-/Channel-Zaubern überschätzt.
- **Test:** Nicht aktiver Spieler mit bereiten Runen und REACTION "Draw 1": nach `end_turn()` gleiche
  Handgröße.

### L10 · Verteidigungs-Auslöser fehlen
- **engine.py / effects.py:** `effects.py:501` macht aus "when I attack or defend" nur `attack`; in
  engine.py 1805–1808 lösen nur Angreifer aus. "When I defend" allein wird nicht erkannt. Zählt in der
  Parser-Abdeckung als verstanden, wirkt aber nie.
- **Test:** Einheit mit "When I attack or defend" löst als Verteidiger aus.

### L11 · Übrige Zielwahl per Faustregel (Vereinfachung)
`_fx_damage` 1171–1172 (tötbar mit höchstem Wert), `_fx_kill` 1183, `_fx_bounce` 1194, `_fx_pump` 1238
(stärkste eigene Einheit, auch wenn das den Kampf nicht kippt), `_fx_stun` 1310, `_best_friendly`
1085–1089, gegnerisches Abwerfen zufällig 1106–1112 (laut 423.1.a wählt der Abwerfende), eigenes
Abwerfen immer die billigste Karte 1098–1104, Tuck immer unten 1489, "you may" immer ausgeführt
(`effects.py:408`). Die Bots werden nie gefragt.

### L12–L26 · Kleinere Lücken
- **L12** (144.3.b): Ein `Move` hat genau eine Herkunft (716–729); Basis-Einheiten und Ganker von
  einem anderen Schlachtfeld können nicht gemeinsam angreifen.
- **L13** (811.1.b): Aus Hidden gespielt wird nur Energie auf 0 gesetzt (903), Power wird weiter
  verlangt (auch 707, 852).
- **L14** (809.1.c): DEFLECT-Einheiten werden ausgelassen, solange es andere Ziele gibt, sonst ohne
  Zusatzkosten gewählt (1082–1083).
- **L15** (468.1.a.1): Combat Cleanup heilt nur das Kampf-Schlachtfeld (1902–1903).
- **L16** (468.3.a): Verschwindet eine Seite schon im Showdown (1883–1893), feuern weder win_combat
  noch `on_win_combat`.
- **L17** (473.2.c): `_score` bricht bei schon gewertetem Feld ab (552–553), Conquer-Trigger und
  `on_conquer` feuern trotzdem (1886–1892, 1912–1918).
- **L18** (812.1.c): `cards_played`, `played_to_bf`, `gear_played` werden nur für den aktiven Spieler
  zurückgesetzt (469–471); Konter über `_offer_counter` zählen nicht (1020–1023).
- **L19** (811.1.b): `showdown_options` (1851–1855) prüft `hidden_turn` nicht.
- **L20** (190.4.b, 323.5): `_check_deaths` (1793–1798) nimmt die Kontrolle mitten im Showdown weg und
  wirft die verdeckte Karte ab.
- **L21** (432.3): Bei leerem Deck und Abfall nur ein Burn Out je Ziehversuch (534–541).
- **L22** (194.2): `_gain_points` (546–549) setzt den Sieger sofort ohne Vergleich.
- **L23** Randfälle: TEMPORARY an angelegter Ausrüstung stirbt trotzdem (482; 718.2/722.2); Keywords aus
  Ausrüstung werden per `max` statt Summe kombiniert (134–135; 807.2/814.2); "can't be chosen by enemy
  spells" wirkt auch gegen Fähigkeiten (1082, 1635, 1682; 757/758); Vex-Stun setzt zusätzlich
  `cant_move` (952) und `_fx_move_friendly` schließt gestunnte Einheiten aus (1572), Regel 424 verbietet
  das Bewegen nicht.
- **L24**: Bonus Damage (712–715) und Repeat (820) fehlen; REPEAT ist nur ein Flag.
- **L25**: Schutzgrenzen `MAX_SHOWDOWN_STEPS = 8`, `MAX_TURNS = 80`, 60 Aktionen je Zug.
- **L26** (356.4.e): Rabatte in fester Reihenfolge (622–657). Offen (unklar): `_rune_plan` (595) lässt
  jede Rune einer Kartendomäne für jedes Power-Symbol zählen; bei Zwei-Domänen-Kosten evtl. zu großzügig,
  Datenlage ungeprüft.

## Abdeckungsprüfung (18.12.2026, regel-pruefer)

Auftrag Kemal: das ganze Regelwerk abbilden. `regel-pruefer` hat alle Kapitel der Core Rules (000–056,
101–206, 301–491, 701–764, 805–832) gegen die Liste und den Code abgeglichen. Bisher nie geprüft waren
u. a. Golden/Silver Rules, Game Objects, Tokens, Kontrolle, Passive/Ersatzeffekte, Layers, Spielmodi,
Quick-Draw, Disarm. Ergebnis: 11 neue Lücken L27–L37 (unten), alle übrigen Abschnitte abgedeckt oder
ohne Befund. Rules Hub am 18.12.2026: Core Rules weiter vom 2026-10-09, aktuell.
Nicht als Lücke gezählt (unklar): Pflicht-Zusatzkosten (356.2.a), Regelprüfung je Legende.
Die Zeilennummern in L5, L9, L13–L25 stammen vom Stand `13f4ffe` und haben sich verschoben.

- **L27** (143.2.c, 142.4.b): `_fx_shrink`/`_fx_shrink_all` begrenzen auf Might 1; Karten ohne "to a minimum
  of 1" (Frigid Touch, Eclipse, Riptide Mage, Moonfall, Defiant Dance, Decree of Insight) drücken auf 0.
  Test: 2er bekommt −2, Might 0, `combat_power` 0.
- **L28** (190.3.a.1, 452, 323.7–323.12): Showdown/Kampf nur nach `_move`, `play_card`, `_fx_move_friendly`;
  `_fx_pull`, Token "here", `_fx_swap_places`, `_fx_blink` lösen keinen aus, `start_turn` wertet dann Halten
  trotz Gegnern. Test: `_fx_pull` holt gegnerischen 2er zu eigenem 3er, Kampf folgt sofort.
- **L29** (315.2.a.1, 316.4, 317.1.a, 390): keine Auslöser "at the start of your Beginning/Main Phase",
  "at the end of turn", "at end of this turn" (Sona, Dr. Mundo, Sprite Queen, Schlachtfelder wie Obelisk of
  Power, Targon's Peak, Dusk Rose Lab). Test: Einheit mit "At the start of your Beginning Phase, draw 1".
- **L30** (819.1.b–d): Quick-Draw hat Reaction-Timing; `showdown_options` bietet nur Zauber und AMBUSH an.
  Mit L5 zusammen beheben. Test: Long Sword im Showdown anbietbar.
- **L31** (321, 158.3): `_resolve` prüft Tode nach jedem Teileffekt, `_fx_damage` nach jeder Instanz.
  Test: "deal 2, then give it +2" auf einen 2er, Einheit überlebt.
- **L32** (127, 182, 191.2): nur `owner`, kein Kontrolleur (Hostile Takeover, Glowstone).
- **L33** (487.5): jeder Spieler wählt zufällig eines seiner drei Schlachtfelder; `meta.py:63` nimmt immer das
  erste. Gehört zu L4.
- **L34** (811.1.d.2): verdeckt gespielte Zauber dürfen nur am eigenen Schlachtfeld zielen.
- **L35** (187.7 u. a.): Bird-Token ohne DEFLECT, Sprite mit falschem Tag, Sand Soldier ohne Shurima.
- **L36** (831.1.d): DISARM ("When I attack, give an enemy unit here −X") fehlt (Radiance-Karten).
- **L37** (107.3.f, 128): `determinize` mischt verdeckte Karten nicht neu; der LookaheadBot sieht sie.

## Prüfset der Top-Decks (19.12.2026, #87)

Die Verhaltenstests des Prüfsets (`pruefset/karten.py`, je Karte des Sett-Decks laut Kartentext) haben drei neue
Lücken gezeigt, die keine einzelne Karte betreffen, sondern Engine-Regeln:
- **L38** (478.4 mit dem Beispiel Fiora, Victorious; 708, 710): `Unit.kw` liest MIGHTY aus dem Feld `mighty`, das nur
  `Game.might()` setzt. `legal_actions` fragte GANKING ab, ohne die Might vorher zu berechnen: eine gerade gebuffte
  Fiora, Victorious (4 + 1) bekam keinen GANKING-Zug, eine nicht mehr mächtige behielt ihn. Derselbe Zwischenspeicher
  (`aura_kw`) galt für "Friendly units here have GANKING." an Ausrüstung am Ort der Einheit (Portable Portal): auch das
  wirkte im Bewegungszug erst nach einer Might-Berechnung. Test: `tests/test_regel_sett_deck.py`. **Rest (Review #101):**
  DEFLECT in `_waehlbar` liest denselben Zwischenspeicher. Richtig ist er nur, wenn die Zielwahl die Might vorher
  berechnet, etwa beim Might-Filter von "Kill a unit with X Might or less"; "Deal 3 to a unit." und "Stun a unit." treffen
  eine gerade gebuffte Fiora, Victorious trotz DEFLECT, eine entbuffte bleibt geschützt (gegen 710), ebenso DEFLECT aus
  "Your Mechs have DEFLECT". Der L12-Mischzug fragt GANKING über `u.kw` ab und stimmt nur, weil die Schleife davor `_kw`
  aufruft. Beides wird mit #112 (L46) behoben, das denselben Zwischenspeicher im Kampf ändert.
- **L39** (822.1.d, Errata Rengar, Trophy Hunter: "I can [Ambush] to a battlefield where there are enemy units, even if
  you don't have units there"): `showdown_options` bot AMBUSH nur an Schlachtfeldern mit eigenen Einheiten an. Die
  Hauptphase war schon richtig (`play_to_enemy_bf`). Die Kartendaten tragen noch den gedruckten Text; die Errata
  ändert die Wirkung in der Engine nicht weiter. Achtung: `effects.py` erkennt nur den gedruckten Wortlaut ("can be
  played to a battlefield where there are enemy units"). Kommt der Errata-Wortlaut ("I can [Ambush] to a battlefield
  ...") in die Kartendaten, entfällt die Erlaubnis ohne Fehlermeldung; dann den Parser bzw. `data/effekte` anpassen.
- **L40** (830.1.b, 830.1.b.1): DEPLOY-Ausrüstung (Pillaged Armory) bekam in `legal_actions` nur eine Option ohne
  Ort, `_deploy_spot` wählte das Schlachtfeld selbst. Jetzt eine Option je Schlachtfeld, auch an offene und von
  Gegnern besetzte (830.1.b.1); ein gewähltes Ziel hielt die Engine schon ein. Rest: reaktiv gespielte
  DEPLOY-Ausrüstung ohne Ziel landet am Kampf-Schlachtfeld (betrifft Pillaged Armory nicht). Den Ort wählt jetzt der Bot;
  `GreedyBot.value` bewertet ihn wie bei Einheiten (Folge-Issue #103).
- **L4 (Rest):** Valley of Idols ("When a player plays a unit here, they may pay [1] to [Buff] it", 427.1.b) hatte keine
  Wirkung. Umgesetzt in `battlefields.on_unit_played`: wer dort eine Einheit spielt, auch ein Token "here" (350.2), zahlt
  1 Energie für den Buff, wenn die Einheit noch im Spiel ist, noch keinen Buff hat und die Energie reicht ("they" ist der
  spielende Spieler, 190.6.c; Faustregel für "may" wie bei den übrigen Schlachtfeldern). Der Buff kommt nach den
  Auslösern, deren Bedingung den Stand beim Ausspielen prüft (Volibear "When you play a MIGHTY unit"); die Reihenfolge
  gleichzeitiger Auslöser ist fest statt gewählt (383.3.d). Reste: das Token aus der Legende LeBlanc wird ohne diesen
  Haken an das Schlachtfeld gelegt, und "becomes Mighty" (Fiora, Grand Duelist) prüft die Engine nur beim Ausspielen,
  nicht nach einem späteren Buff (beides #89). Ebenso ohne Valley-Haken: eine Einheit, die ein Effekt neu ausspielt
  ("then its owner plays it", `_fx_blink`, etwa Thrill of the Hunt im Rengar-Deck).
- **L41, L42 (offen, #102):** `regel-pruefer` und `code-reviewer` fanden zwei Stellen. AMBUSH bietet im
  Showdown nur das Showdown-Schlachtfeld an; nach 822.1.b wäre jedes Schlachtfeld mit eigenen Einheiten möglich (L41,
  zu prüfen). Wird in einen Showdown ohne Kampf eine Einheit per AMBUSH hineingespielt (jetzt öfter: Rengar), rechnet
  `_combat` danach Kampfschaden ohne Bezeichnungen und ohne attack/defend-Auslöser (L42). Nach 466.1 (Showdown, der zum
  Kampf wird) und 466.2.c.3 ist das eine klare Abweichung (Review #101).

**Reihenfolge danach (nach vermuteter Wirkung):** L1 und L4 (in Arbeit, mit L29 und L33), L5 + L30, L10,
L8, L27, L28, L11, L36, L12–L14, L24, dann die geringen.

## Stand der Behebung

- **L2 + L7 (#65, PR #68):** Fix samt 9 Tests gebaut (Branch `claude/regel-fix-65`, Commit `7a10aeb`),
  gemessen gegen `a34a18b`: Übernahmeregel verletzt (Seed 2 MAE 21,7 → 22,5, Grenze +0,5), Matchup-r
  −0,03 / −0,02, Crossval-Skill Simulation +2,4 → +1,2 % / +1,3 → +1,2 %. Nach Regel verworfen, aber
  **von Kemal am 17.12.2026 bewusst gemergt** (Regeltreue vor Messwert); `7a10aeb` ist die neue Messbasis.
  Die regelrichtige Engine passt hier schlechter zu den echten Daten, vermutlich weil andere Fehler
  (z. B. L1, L3) die SHIELD-Lücke bisher ausgleichen.

- **L6 + L3 (#70):** Angehängte Ausrüstung löst sich, wenn die Einheit das Spielfeld verlässt (Tod,
  Rückhand, Verbannen, ins Deck, Blink), bleibt im Spiel und liegt danach in der Basis, Zustand
  unverändert (719.5, 459.1, 460); DEATHKNELL-Text der Ausrüstung wirkt beim Tod der Einheit weiter.
  Entfernung ohne Ortsangabe ("a unit", "an enemy unit") darf Einheiten in der Basis treffen (191.3.a);
  "at a battlefield", "at battlefields", "here", "there" bleiben auf Schlachtfelder bzw. den Ort der Quelle
  beschränkt, "in a base"/"at a base" trifft nur die Basis (Parser-Flags `bf_only`/`base_only`, sonst
  identische Parser-Ausgabe). Tests: `tests/test_regel_ziele_ausruestung.py`. Messwerte im PR.

- **L9 (#74, PR #79):** Spielfenster des nicht aktiven Spielers am Zugende entfernt (`end_turn`,
  `end_of_turn_options`, `GreedyBot.end_of_turn`). Gemessen `41b11bc` → `7f23cce`: Matchup-r +0,20 → +0,23 (beide
  Seeds), MAE 21,5 / 21,6 → 21,6 / 21,5, Feld-r +0,40 / +0,42 → +0,39 / +0,42, Spearman +0,45 / +0,45 → +0,42 / +0,46,
  Crossval-Skill Simulation +1,5 / +1,6 % → +3,7 / +2,3 %. Alte Übernahmeregel ebenfalls erfüllt.

- **L4 + L33 (#75, PR #80):** Schlachtfeld-Fähigkeiten für 22 Schlachtfelder über Haken in `engine.py`
  (Beginning Phase, Halten, Erobern, Verteidigen, Zugende, Kampf-Might, Bewegung, Kosten, Zauber, Verdecken);
  jedes Deck spielt ein zufälliges seiner drei Schlachtfelder (487.5). 30 Tests. Gemessen `7f23cce` → `10a0bd6`:
  MAE 21,6 / 21,5 → 20,7 / 21,3, Feld-r +0,39 / +0,42 → +0,41 / +0,43, Spearman +0,42 / +0,46 → +0,38 / +0,51,
  Matchup-r +0,23 unverändert, Crossval-Skill Simulation +3,7 / +2,3 % → +3,6 / +1,9 %. Alte Übernahmeregel verletzt
  (Seed 1 Spearman −0,04), für Regel-Fixes kein Veto. Rest: Vilemaw's Lair sperrt nur die normale Bewegung zur Basis,
  nicht Effekte; die übrigen Schlachtfelder haben noch keine Wirkung.

- **Regel-Fix-Paket (#77, PR #81: L1 Teil, L5, L10, L13–L24 Teile, L27, L28, L30, L31, L34–L36):** gemessen
  `10a0bd6` → `cb68c46`: Matchup-r +0,23 / +0,23 → +0,25 / +0,24, MAE 20,7 / 21,3 → 19,0 / 19,2, Feld-r +0,41 / +0,43 →
  +0,44 / +0,45, Spearman +0,38 / +0,51 → +0,44 / +0,48, Crossval-Skill Simulation +3,6 / +1,9 % → +4,8 / +4,3 %.
  Alte Übernahmeregel ebenfalls erfüllt. Gold-Set 12/40, 3/20 → 12/40, 4/20.
  je Lücke Tests in `tests/test_regel_verteidigung_might.py`, `tests/test_regel_showdown_faehigkeiten.py`,
  `tests/test_regel_kleine_luecken.py`, `tests/test_regel_chain.py` (schlagen auf altem Code fehl). Bekannte Reste:
  Might wird bei 0 abgeschnitten statt negativ geführt (143.2.c.1); QUICK-DRAW nur im Showdown,
  nicht in anderen Reaktionsfenstern; verliehenes DISARM; DEFLECT wird nicht addiert (809.2);
  Vilemaw's Lair sperrt nur die normale Bewegung, nicht Effekte, die zur Basis bewegen.
- **L1 Rest (#82, PR #83):** Chain mit Priorität (327–340): Fenster auch im Showdown (335.1) und für aktivierte
  Fähigkeiten (328.1, 338.1.a); Stör-Antwort (Entfernung vor einer Stärkung, 340.1); Antwort auf die Antwort über
  `play_card` (340.4, Schutzgrenze 4 Stufen); Einheiten und Ausrüstung ohne Fenster (337.2); feste Ziele auch für
  eigene Einheiten (191.3.a). Gemessen `cb68c46` → `ab45687`: MAE 19,0 / 19,2 → 18,7 / 19,4, Crossval-Skill Simulation
  +4,8 / +4,3 % → +4,4 / +3,6 %. Reste: Zauber mit Entfernung und Stärkung bekommen nur die Schutz-Antwort; ausgelöste
  Fähigkeiten gehen nicht auf die Chain.
- **Noch offen (Entscheidungen statt Regeln):** L8 (Schadensverteilung), L11 (Zielwahl), L12 (Bewegung von
  mehreren Orten) brauchen Spieler-Entscheidungen und damit Bot-Arbeit; L25, L26, L32, L37 gering.
  L29 und L32 hängen am Parser: die betroffenen Karten (Phasen-Auslöser, Kontrollwechsel wie Hostile Takeover,
  Possession) werden nicht erkannt.

## Dokumentierte, bewusste Vereinfachungen (keine Lücken im Sinne dieser Liste)
EQUIP ohne Kosten (962–972, PROJEKT #8, gemessen und verworfen); WEAPONMASTER kostenlos (1420–1423);
Kopieren als TEMPORARY-Token (1410–1418, PROJEKT #7); Deathtouch ohne Quellenverfolgung (1762–1763);
Predict/Vision, Flow, Show Off, XP/Level/Hunt nicht umgesetzt (Docstring 21–22, PROJEKT Abschnitt 5).
Gelöste Ausrüstung wird sofort statt im nächsten Cleanup zur Basis zurückgerufen (459.1, `_detach_gear`, #70).
Zielwahl bei Entfernung ohne Ortsangabe: Schlachtfeld-Einheiten zuerst, Basis nur ohne Ziel dort (Teil von L11).

## Korrekt umgesetzt (geprüft)
Aufbau und Mulligan; Runen (Erschöpfen, Recyceln, Kanalisieren); Zugablauf (Awaken, Halten vor
Kanalisieren und Ziehen, Heilen und Stun-Ende am Zugende, Zusatzzüge); Burn Out (Reihenfolge);
Scoring und Final-Point-Regel; Showdown-Grundablauf (Fokus beim Angreifer, Ende nach zwei Pässen);
gleichzeitiger Kampfschaden, Stun im Kampf, Rückruf ohne Move-Auslöser, Kontrollverlust ohne Einheiten;
TANK, Backline, damage_last, Prevent; Kill/DEATHKNELL inkl. Todesersatz, Banish ohne DEATHKNELL;
Token verlassen das Spiel; ACCELERATE, AMBUSH, GANKING, LEGION mit gekonterten Karten, Konter ohne
Rückerstattung; Buff höchstens 1; TEMPORARY-Einheiten vor dem Werten.

## Vorschlag Reihenfolge (nicht umgesetzt, je eigener PR mit Messung)
1. L2 (SHIELD/ASSAULT tödlich) und L7 (win_combat): klein, eindeutig, gut testbar.
2. L6 (Ausrüstung bleibt) und L3 (Ziele in der Basis): klar regelwidrig, betreffen viele Decks.
3. L9 (Zugende-Fenster entfernen).
4. L4 (Schlachtfeld-Fähigkeiten) und L1 (Chain): groß, eigener Entwurf nötig.
