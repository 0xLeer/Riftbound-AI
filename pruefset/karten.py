"""Prüfset der Top-Decks (#87): Verhaltenstests je Karte laut Kartentext und Core Rules (`docs/regeln/`).

Regeln (wie beim Gold-Set, #50):
* Ein Test prüft, was der Kartentext sagt, nicht wie die Engine es umsetzt. Tests werden nie an die Engine
  angepasst. Schlägt ein Test fehl, ist die Engine falsch, außer der Test widerspricht dem Kartentext; dann wird
  er mit Begründung korrigiert und von `regel-pruefer` geprüft.
* Eine Karte gilt als korrekt, wenn alle ihre Tests bestehen.
* Wahlfreiheit ("you may", Zielwahl): Die Tests bauen Lagen, in denen die regelgerechte Wahl eindeutig gut ist
  (einziges Ziel, klarer Vorteil, oder der andere Weg ist nicht bezahlbar). Geprüft wird, dass die Karte das kann,
  nicht eine bestimmte Strategie.
* Kartentext ist der aktuelle offizielle Wortlaut mit Errata (Errata-Seiten der Sets auf playriftbound.com). Die
  Kartendaten im Repo haben teils noch den alten Text (Sett - The Boss, Rengar - Trophy Hunter).
* Kosten-Symbole: Die Engine-Karten schreiben jede Power als "R" (`riftbound/cards.py`); die echten Symbole stehen in
  `data/playriftbound-cards.json` und bei Riftcodex, z. B. Rampage ":rb_rune_body:" = 1 Body-Power, Trifarian Captain
  ":rb_rune_rainbow:" = [A] (Power beliebiger Domäne, 135.2.e.5). Sett - The Boss kostet laut Origins-Errata [C]
  (Power einer Domäne der Karte, also Body oder Order, 135.2.e.6.c); die Tests zählen dort nur Runen.

Kartennamen wie in `riftbound/cards.py` ("Sett - Kingpin"). Die Reihenfolge folgt den Top-Decks
(`scripts/top_decks.py`); zuerst alle Karten des Sett-Decks.
"""
from __future__ import annotations

from .tisch import Rune, Tisch, dummy, karte, karte_mit, zauber

TESTS: dict[str, list] = {}


def pruefe(name: str):
    """Test für die Karte `name` registrieren (mehrere Tests je Karte möglich)."""
    def deko(fn):
        TESTS.setdefault(name, []).append(fn)
        return fn
    return deko


def _einzige(t: Tisch, p: int, name: str):
    us = t.neue(p, name)
    assert len(us) == 1, f"{name} nicht (genau einmal) im Spiel: {us}"
    return us[0]


def _ausspiel_optionen(t: Tisch, name: str) -> list:
    """Legale Ausspiel-Aktionen von Spieler 0 für die Karte `name` (in fester Reihenfolge)."""
    from riftbound.engine import PlayCard
    return [a for a in t.zuege(0) if isinstance(a, PlayCard) and a.card.name == name]


def _empower_angeboten(t: Tisch, u) -> bool:
    from riftbound.engine import Empower
    return any(isinstance(a, Empower) and a.unit_uid == u.uid for a in t.zuege(u.owner))


# =====================================================================================================
# Deck 1: Sett (Legende Sett - The Boss, Champion Sett - Kingpin)
# =====================================================================================================

@pruefe("Sett - The Boss")
def sett_boss_rettet_gebuffte_einheit():
    """Errata (Origins): 'If a buffed unit you control would die, you may pay [C], exhaust me, and spend its buff to
    heal it, exhaust it, and recall it instead.' Ersatzeffekt (367, 369.1: "would ... instead"), Recall ist kein
    Bewegen (457)."""
    t = Tisch()
    lg = t.legende(0, "Sett - The Boss")
    u = t.einheit(0, 2, ort=0)
    u.buff = 1
    t.kontrolle(0, 0)
    feind = t.einheit(1, 6)
    runen = t.runen(0)
    t.bewege(1, [feind], 0)                    # Kampf 6 gegen 3: die gebuffte Einheit würde sterben
    assert t.auf_dem_feld(u), "gebuffte Einheit ist gestorben"
    assert t.ort(u) == -1, "nicht in die Basis zurückgerufen"
    assert u.exhausted, "nicht erschöpft zurückgerufen"
    assert u.buff == 0, "Buff nicht ausgegeben"
    assert u.damage == 0, f"nicht geheilt ({u.damage} Schaden)"
    assert not lg.ready, "Legende nicht erschöpft"
    assert t.runen(0) == runen - 1, "[C] (1 Power) nicht bezahlt"


@pruefe("Sett - The Boss")
def sett_boss_rettet_ausserhalb_des_kampfs():
    """Errata: '... to heal it, exhaust it, and recall it instead.' Auch beim Tod durch einen Zauber. Ohne Heilung
    bliebe der Schaden nach dem Rückruf liegen (460.1), und die Einheit stürbe beim nächsten Aufräumen."""
    t = Tisch()
    lg = t.legende(0, "Sett - The Boss")
    u = t.einheit(0, 2, ort=0)
    u.buff = 1                                 # 3 Might
    t.kontrolle(0, 0)
    t.spiele(1, zauber("Deal 3 to a unit.", energie=0))
    assert t.auf_dem_feld(u), "gebuffte Einheit ist am gegnerischen Zauber gestorben"
    assert t.ort(u) == -1 and u.exhausted and u.buff == 0, "nicht erschöpft und ohne Buff zurückgerufen"
    assert u.damage == 0, f"nicht geheilt ({u.damage} Schaden)"
    assert not lg.ready, "Legende nicht erschöpft"


@pruefe("Sett - The Boss")
def sett_boss_nur_eigene_gebuffte_einheiten():
    """Nur gebuffte Einheiten, die ich kontrolliere ('a buffed unit you control')."""
    t = Tisch()
    lg = t.legende(0, "Sett - The Boss")
    u = t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    feind = t.einheit(1, 6)
    t.bewege(1, [feind], 0)
    assert not t.auf_dem_feld(u), "ungebuffte Einheit wurde gerettet"
    assert lg.ready, "Legende ohne Anlass erschöpft"
    t2 = Tisch()
    lg2 = t2.legende(0, "Sett - The Boss")
    g = t2.einheit(1, 2, ort=0)
    g.buff = 1
    t2.kontrolle(0, 1)
    gross = t2.einheit(0, 6)
    t2.bewege(0, [gross], 0)
    assert not t2.auf_dem_feld(g), "gegnerische gebuffte Einheit wurde gerettet"
    assert lg2.ready, "Legende für eine gegnerische Einheit erschöpft"


@pruefe("Sett - The Boss")
def sett_boss_erobern_macht_bereit():
    """'When you conquer, ready me.'"""
    t = Tisch()
    lg = t.legende(0, "Sett - The Boss")
    lg.ready = False
    u = t.einheit(0, 3)
    t.bewege(0, [u], 0)                        # leeres, unkontrolliertes Schlachtfeld: erobern
    assert t.g.battlefields[0].controller == 0, "Schlachtfeld nicht erobert"
    assert lg.ready, "Legende nach dem Erobern nicht bereit"


@pruefe("Sett - Kingpin")
def kingpin_might_je_gebuffter_einheit_hier():
    """'I get +1 Might for each buffed friendly unit at my battlefield.' Ob Kingpin sich selbst zählt, ist ungeklärt
    und wird nicht geprüft (Kingpin bleibt ungebufft)."""
    t = Tisch()
    k = t.einheit(0, karte("Sett - Kingpin"), ort=0)
    for _ in range(2):
        t.einheit(0, 2, ort=0).buff = 1
    t.einheit(0, 2, ort=0)                     # ungebufft: zählt nicht
    t.einheit(0, 2).buff = 1                   # in der Basis: zählt nicht
    t.einheit(1, 2, ort=0).buff = 1            # gegnerisch, am selben Schlachtfeld: zählt nicht
    assert t.might(k) == 7, f"Might {t.might(k)} statt 5 + 2"


@pruefe("Sett - Kingpin")
def kingpin_in_der_basis_kein_bonus():
    """In der Basis ist Kingpin an keinem Schlachtfeld: kein Bonus."""
    t = Tisch()
    k = t.einheit(0, karte("Sett - Kingpin"))
    t.einheit(0, 2).buff = 1
    assert t.might(k) == 5, f"Might {t.might(k)} statt 5"


@pruefe("Sett - Kingpin")
def kingpin_tank():
    """TANK (815): Kampfschaden muss zuerst mir zugewiesen werden."""
    t = Tisch()
    k = t.einheit(0, karte("Sett - Kingpin"), ort=0)
    klein = t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    feind = t.einheit(1, 4)
    t.bewege(1, [feind], 0)                    # 4 Schaden: alles an Kingpin (5), die 2er-Einheit überlebt
    assert t.auf_dem_feld(klein), "Schaden nicht zuerst dem TANK zugewiesen"
    assert t.auf_dem_feld(k), "Kingpin (5) an 4 Schaden gestorben"
    assert not t.auf_dem_feld(feind), "Angreifer (4) überlebt 7 Schaden"


@pruefe("Irresistible Faefolk")
def faefolk_holt_gegner_ans_schlachtfeld():
    """'When I move to a battlefield, you may move an enemy unit to that battlefield.'"""
    t = Tisch()
    f = t.einheit(0, karte("Irresistible Faefolk"))
    gross = t.einheit(0, 5)
    feind = t.einheit(1, 2)                    # in der gegnerischen Basis
    t.bewege(0, [f, gross], 0)                 # die Gegner-Einheit hereinholen und im Kampf schlagen ist klar gut
    assert not t.auf_dem_feld(feind) and feind.card in t.ablage(1), \
        "gegnerische Einheit nicht ans Schlachtfeld bewegt (sie hätte den Kampf verloren)"


@pruefe("Irresistible Faefolk")
def faefolk_nicht_beim_weg_in_die_basis():
    """Nur 'to a battlefield': der Weg zur Basis löst nichts aus."""
    t = Tisch()
    f = t.einheit(0, karte("Irresistible Faefolk"), ort=0)
    t.kontrolle(0, 0)
    feind = t.einheit(1, 1)
    t.bewege(0, [f], -1)
    assert t.ort(feind) == -1, "gegnerische Einheit bewegt, obwohl ich zur Basis ging"


@pruefe("Pit Rookie")
def pit_rookie_bufft_andere_einheit():
    """'When you play me, buff another friendly unit.' (427.1)"""
    t = Tisch()
    a = t.einheit(0, 2)
    t.spiele(0, karte("Pit Rookie"))
    rookie = _einzige(t, 0, "Pit Rookie")
    assert a.buff == 1 and t.might(a) == 3, "andere Einheit nicht gebufft"
    assert rookie.buff == 0, "Pit Rookie hat sich selbst gebufft"


@pruefe("Trifarian Captain")
def captain_sucht_in_den_obersten_vier():
    """'When you play me, look at the top 4 cards of your Main Deck. You may reveal from among them a unit or gear with
    Energy cost no more than 3 and with Power cost no more than [A] and draw it. Recycle the rest.' ([A] = 1 Power,
    135.2.e.5; Recycle = unter das Deck in zufälliger Reihenfolge, 417.1, 417.5)"""
    t = Tisch()
    ps = t.g.players[0]
    zwei_power = karte_mit(6, "Oben 1 zwei Power", energie=2, macht=2)     # Power über der Grenze
    spruch = zauber("Draw 1.", energie=1, name="Oben 2 Zauber")
    treffer = karte_mit(3, "Oben 3 Treffer", energie=3, macht=1)           # genau an beiden Grenzen
    teuer = dummy(4, "Oben 4 teuer", energie=4)
    fuenfte = ps.library[-1]
    t.oben(0, [zwei_power, spruch, treffer, teuer])
    n = len(ps.library)
    t.spiele(0, karte("Trifarian Captain"))
    hand = [c.name for c in t.hand(0)]
    assert hand == [treffer.name], f"Hand {hand} statt nur der passenden Einheit (Energie <= 3, Power <= 1)"
    assert len(ps.library) == n - 1, "falsche Zahl Karten aus dem Deck genommen"
    assert {c.name for c in ps.library[:3]} == {zwei_power.name, spruch.name, teuer.name}, \
        "Rest nicht unter das Deck gelegt (recycelt)"
    assert ps.library[-1] is fuenfte, "oberste Karte danach ist nicht die fünfte von vorher"


@pruefe("Trifarian Captain")
def captain_findet_ausruestung():
    """'... a unit or gear ...': Ausrüstung ist ebenfalls ein Treffer."""
    t = Tisch()
    teuer = dummy(5, "Oben 1 teuer", energie=5)
    ausr = dummy(0, "Oben 2 Ausrüstung", energie=2, typ="Gear")
    spruch = zauber("Draw 1.", energie=1, name="Oben 3 Zauber")
    teuer2 = dummy(4, "Oben 4 teuer", energie=4)
    t.oben(0, [teuer, ausr, spruch, teuer2])
    t.spiele(0, karte("Trifarian Captain"))
    hand = [c.name for c in t.hand(0)]
    assert hand == [ausr.name], f"Hand {hand} statt der Ausrüstung"


@pruefe("First Mate")
def first_mate_macht_andere_einheit_bereit():
    """'When you play me, ready another unit.'"""
    t = Tisch()
    a = t.einheit(0, 3, bereit=False)
    t.spiele(0, karte("First Mate"))
    assert not a.exhausted, "andere Einheit nicht bereit gemacht"


@pruefe("Kayle - Justified")
def kayle_dreimal_empowern():
    """'EMPOWER 3 (3: Empower me.) I can be EMPOWERED up to three times. I have +2 Might for each time I'm EMPOWERED.'
    ([3] = 3 Energie laut Galerie-Daten; 827.1.c.5: mehrfach empowern erlaubt)"""
    t = Tisch()
    k = t.einheit(0, karte("Kayle - Justified"))
    for n in (1, 2, 3):
        assert _empower_angeboten(t, k), f"Empower {n} wird nicht angeboten"
        bereit, alle = t.bereite_runen(0), t.runen(0)
        t.empowere(0, k)
        assert t.bereite_runen(0) == bereit - 3, f"Empower {n} kostet nicht 3 Energie"
        assert t.runen(0) == alle, f"Empower {n} hat Runen recycelt (Power statt Energie bezahlt)"
        assert t.might(k) == 3 + 2 * n, f"Might {t.might(k)} nach {n}x Empower statt {3 + 2 * n}"
    assert not _empower_angeboten(t, k), "ein viertes Empower ist erlaubt"


@pruefe("Kayle - Justified")
def kayle_dreifach_empowered_ganking_und_deflect():
    """'While I'm EMPOWERED three times, I have DEFLECT 3 and GANKING.' DEFLECT 3: Gegner zahlen 3 Power mehr, um
    mich zu wählen (809.1.c, Power beliebiger Domäne 809.1.c.1)."""
    t = Tisch()
    k = t.einheit(0, karte("Kayle - Justified"), ort=0)
    t.kontrolle(0, 0)
    for _ in range(2):
        t.empowere(0, k)
    assert not t.kann_bewegen(k, 0, 1), "GANKING schon nach zwei Empowers"
    t.empowere(0, k)
    assert t.kann_bewegen(k, 0, 1), "kein GANKING nach drei Empowers"
    t.g.players[1].runes = [Rune("Fury"), Rune("Fury")]   # nur 2 Power: DEFLECT 3 nicht bezahlbar
    t.spiele(1, zauber("Kill a unit.", energie=0))
    assert t.auf_dem_feld(k), "Gegner konnte Kayle trotz DEFLECT 3 ohne 3 Power wählen"


@pruefe("Kayle - Justified")
def kayle_deflect_mit_drei_power_waehlbar():
    """Kontrollfall zu DEFLECT 3: Mit 3 Power darf der Gegner Kayle wählen und bezahlt die 3 Power (809.1.c)."""
    t = Tisch()
    k = t.einheit(0, karte("Kayle - Justified"), ort=0)
    t.kontrolle(0, 0)
    for _ in range(3):
        t.empowere(0, k)
    t.g.players[1].runes = [Rune("Calm") for _ in range(3)]
    t.spiele(1, zauber("Kill a unit.", energie=0))
    assert not t.auf_dem_feld(k), "Gegner konnte Kayle mit 3 Power nicht wählen"
    assert t.runen(1) == 0, f"DEFLECT 3 nicht bezahlt ({t.runen(1)} Runen übrig)"


@pruefe("Kinkou Initiate")
def kinkou_zieht_bei_might_5():
    """'When you play me, draw 1 if your other units have total Might 5 or more.'"""
    t = Tisch()
    t.einheit(0, 3)
    t.einheit(0, 2)
    t.spiele(0, karte("Kinkou Initiate"))
    assert len(t.hand(0)) == 1, "nicht gezogen bei Gesamt-Might 5"


@pruefe("Kinkou Initiate")
def kinkou_zieht_nicht_unter_5():
    """Nur meine anderen Einheiten zählen: Kinkou selbst nicht, gegnerische Einheiten nicht."""
    t = Tisch()
    t.einheit(0, 2)
    t.einheit(0, 2)
    t.einheit(1, 6)
    t.spiele(0, karte("Kinkou Initiate"))
    assert len(t.hand(0)) == 0, "gezogen, obwohl die anderen eigenen Einheiten nur Might 4 haben"


@pruefe("Nidalee - Cat Form")
def nidalee_ambush():
    """AMBUSH (822.1.b): als Reaction an ein Schlachtfeld spielbar, an dem ich Einheiten habe, sonst nicht."""
    t = Tisch()
    t.einheit(0, 2, ort=0)
    t.einheit(1, 3, ort=0)
    t.hand(0).append(karte("Nidalee - Cat Form"))
    assert t.bietet(t.showdown_optionen(0, 0), "Nidalee - Cat Form", ziel=0), "AMBUSH im Showdown nicht möglich"
    t2 = Tisch()
    t2.einheit(1, 3, ort=0)
    t2.hand(0).append(karte("Nidalee - Cat Form"))
    assert not t2.bietet(t2.showdown_optionen(0, 0), "Nidalee - Cat Form"), \
        "im Showdown spielbar, obwohl ich an keinem Schlachtfeld Einheiten habe"


@pruefe("Nidalee - Cat Form")
def nidalee_kampf_gewonnen_zieht():
    """'When I win a combat, draw 1.' (gewonnen = als Einzige übrig, 468.3.a)"""
    t = Tisch()
    n = t.einheit(0, karte("Nidalee - Cat Form"))
    t.einheit(1, 2, ort=0)
    t.kontrolle(0, 1)
    t.bewege(0, [n], 0)
    assert t.auf_dem_feld(n) and t.ort(n) == 0, "Nidalee hat den Kampf nicht gewonnen"
    assert len(t.hand(0)) == 1, "nach gewonnenem Kampf nicht gezogen"


@pruefe("Nidalee - Cat Form")
def nidalee_ohne_kampf_kein_ziehen():
    """Ein leeres Schlachtfeld erobern ist kein Kampf (461, 468.3.a): kein Ziehen."""
    t = Tisch()
    n = t.einheit(0, karte("Nidalee - Cat Form"))
    t.bewege(0, [n], 0)
    assert t.g.battlefields[0].controller == 0, "Schlachtfeld nicht erobert"
    assert len(t.hand(0)) == 0, "ohne Kampf gezogen"


@pruefe("Fiora - Victorious")
def fiora_mighty_ganking():
    """'While I'm MIGHTY, I have ... GANKING' (Mighty ab 5 Might, 708; Ganking 810.1.b)."""
    t = Tisch()
    f = t.einheit(0, karte("Fiora - Victorious"), ort=0)
    t.kontrolle(0, 0)
    assert not t.kann_bewegen(f, 0, 1), "GANKING ohne MIGHTY"
    f.buff = 1
    assert t.kann_bewegen(f, 0, 1), "kein GANKING als MIGHTY"


@pruefe("Fiora - Victorious")
def fiora_mighty_shield():
    """'... and SHIELD': als Verteidigerin +1 Might (814.1.c), als Angreiferin nicht."""
    t = Tisch()
    f = t.einheit(0, karte("Fiora - Victorious"), ort=0)
    f.buff = 1
    t.kontrolle(0, 0)
    feind = t.einheit(1, 5)
    t.bewege(1, [feind], 0)                    # 5 Schaden gegen Fiora 5 + SHIELD 1
    assert t.auf_dem_feld(f), "Fiora ohne SHIELD gestorben"
    assert not t.auf_dem_feld(feind), "Angreifer (5) überlebt 5 Schaden"
    t2 = Tisch()
    f2 = t2.einheit(0, karte("Fiora - Victorious"))
    f2.buff = 1
    t2.einheit(1, 5, ort=0)
    t2.kontrolle(0, 1)
    t2.bewege(0, [f2], 0)                      # als Angreiferin: 5 gegen 5, beide sterben
    assert not t2.auf_dem_feld(f2), "Fiora hat als Angreiferin SHIELD"


@pruefe("Fiora - Victorious")
def fiora_mighty_deflect():
    """'... DEFLECT': gegnerische Zauber brauchen 1 Power mehr, um mich zu wählen (809.1.c)."""
    t = Tisch()
    f = t.einheit(0, karte("Fiora - Victorious"), ort=0)
    f.buff = 1
    t.g.players[1].runes = []
    t.spiele(1, zauber("Kill a unit.", energie=0))
    assert t.auf_dem_feld(f), "Gegner konnte Fiora ohne Power für DEFLECT wählen"
    t2 = Tisch()                               # Kontrollfall: mit 1 Power wählbar, die Power wird bezahlt
    f2 = t2.einheit(0, karte("Fiora - Victorious"), ort=0)
    f2.buff = 1
    t2.g.players[1].runes = [Rune("Calm")]
    t2.spiele(1, zauber("Kill a unit.", energie=0))
    assert not t2.auf_dem_feld(f2), "Gegner konnte Fiora mit 1 Power nicht wählen"
    assert t2.runen(1) == 0, "DEFLECT-Kosten nicht bezahlt"
    t3 = Tisch()
    f3 = t3.einheit(0, karte("Fiora - Victorious"), ort=0)   # nicht MIGHTY: kein DEFLECT
    t3.g.players[1].runes = []
    t3.spiele(1, zauber("Kill a unit.", energie=0))
    assert not t3.auf_dem_feld(f3), "Fiora ohne MIGHTY ist nicht wählbar"


@pruefe("Rengar - Trophy Hunter")
def rengar_an_schlachtfeld_mit_gegnern():
    """Errata (Unleashed): 'I can [Ambush] to a battlefield where there are enemy units, even if you don't have units
    there.' Das erweitert AMBUSH (822.1.b) auf Schlachtfelder mit Gegnern (822.1.d, Beispiel Rengar): dorthin spielbar,
    auch als Reaction im Showdown; an ein leeres Schlachtfeld im Showdown nicht."""
    t = Tisch()
    t.einheit(1, 2, ort=0)
    t.kontrolle(0, 1)
    t.hand(0).append(karte("Rengar - Trophy Hunter"))
    assert t.bietet(t.zuege(0), "Rengar - Trophy Hunter", ziel=0), "nicht an ein Schlachtfeld mit Gegnern spielbar"
    opts = t.showdown_optionen(0, 0)
    assert t.bietet(opts, "Rengar - Trophy Hunter", ziel=0), \
        "im Showdown nicht an ein Schlachtfeld mit Gegnern spielbar (822.1.d)"
    assert not t.bietet(opts, "Rengar - Trophy Hunter", ziel=1), "im Showdown an ein leeres Schlachtfeld spielbar"


@pruefe("Rengar - Trophy Hunter")
def rengar_ambush():
    """AMBUSH (822.1.b): an ein Schlachtfeld, an dem ich Einheiten habe."""
    t = Tisch()
    t.einheit(0, 2, ort=0)
    t.einheit(1, 3, ort=0)
    t.hand(0).append(karte("Rengar - Trophy Hunter"))
    assert t.bietet(t.showdown_optionen(0, 0), "Rengar - Trophy Hunter", ziel=0), "AMBUSH im Showdown nicht möglich"


@pruefe("Vi - Peacekeeper")
def vi_ambush():
    """AMBUSH (822.1.b): als Reaction an ein Schlachtfeld spielbar, an dem ich Einheiten habe, sonst nicht."""
    t = Tisch()
    t.einheit(0, 2, ort=0)
    t.einheit(1, 3, ort=0)
    t.hand(0).append(karte("Vi - Peacekeeper"))
    assert t.bietet(t.showdown_optionen(0, 0), "Vi - Peacekeeper", ziel=0), "AMBUSH im Showdown nicht möglich"
    t2 = Tisch()
    t2.einheit(1, 3, ort=0)
    t2.hand(0).append(karte("Vi - Peacekeeper"))
    assert not t2.bietet(t2.showdown_optionen(0, 0), "Vi - Peacekeeper"), \
        "im Showdown spielbar, obwohl ich an keinem Schlachtfeld Einheiten habe"


@pruefe("Vi - Peacekeeper")
def vi_stunt_beim_angriff():
    """'When I attack, STUN an enemy unit here.' Gestunnte Einheiten teilen keinen Kampfschaden aus (424)."""
    t = Tisch()
    vi = t.einheit(0, karte("Vi - Peacekeeper"))
    feind = t.einheit(1, 6, ort=0)
    t.kontrolle(0, 1)
    t.bewege(0, [vi], 0)                       # ohne Stun: 6 Schaden tötet Vi (5)
    assert feind.stunned, "gegnerische Einheit nicht gestunnt"
    assert t.auf_dem_feld(vi), "Vi gestorben: Gegner hat trotz Stun Schaden ausgeteilt"


@pruefe("Ruin Runner")
def ruin_runner_nicht_waehlbar():
    """'I can't be chosen by enemy spells and abilities.' Kontrollfall: derselbe gegnerische Zauber tötet eine andere
    Einheit. Eigene Zauber dürfen mich wählen."""
    t = Tisch()
    r = t.einheit(0, karte("Ruin Runner"), ort=0)
    andere = t.einheit(0, 2, ort=0)
    t.spiele(1, zauber("Kill a unit.", energie=0))
    assert t.auf_dem_feld(r), "gegnerischer Zauber hat Ruin Runner gewählt"
    assert not t.auf_dem_feld(andere), "gegnerischer Zauber nicht gespielt (Kontrollfall)"
    t.spiele(0, zauber("Give a unit +2 Might this turn.", energie=0))
    assert t.might(r) == 7, "eigener Zauber konnte Ruin Runner nicht wählen"


@pruefe("Pillaged Armory")
def armory_ausspielen_bufft():
    """'When you play this ..., BUFF a friendly unit.'"""
    t = Tisch()
    u = t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    t.spiele(0, karte("Pillaged Armory"), ziel=0)
    gear = [g for g in t.ausruestungen(0) if g.card.name == "Pillaged Armory"]
    assert gear and gear[0].loc == 0, "nicht als Ausrüstung am Schlachtfeld"
    assert u.buff == 1, "beim Ausspielen keine Einheit gebufft"


@pruefe("Pillaged Armory")
def armory_deploy_an_jedes_schlachtfeld():
    """DEPLOY (830.1.b): 'This may be played ... to any battlefield', 'Play ... this only to a battlefield' – an jedes
    Schlachtfeld, auch ein offenes (830.1.b.1), nie in die Basis. Geprüft am Verhalten: Jede angebotene Ausspiel-
    Option legt die Ausrüstung an ein Schlachtfeld, und über die Optionen sind beide Schlachtfelder wählbar."""
    def aufbau():
        t = Tisch()
        t.einheit(0, 2, ort=0)
        t.kontrolle(0, 0)
        t.hand(0).append(karte("Pillaged Armory"))
        return t
    anzahl = len(_ausspiel_optionen(aufbau(), "Pillaged Armory"))
    assert anzahl, "nicht spielbar"
    orte = set()
    for i in range(anzahl):
        t = aufbau()
        t.g.play_card(0, _ausspiel_optionen(t, "Pillaged Armory")[i])
        gear = [g for g in t.ausruestungen(0) if g.card.name == "Pillaged Armory"]
        assert gear, "angebotene Option spielt die Ausrüstung nicht aus"
        assert gear[0].loc >= 0, "in die Basis gespielt"
        orte.add(gear[0].loc)
    assert orte == {0, 1}, f"Schlachtfeld nicht frei wählbar: erreichbar nur {sorted(orte)} (830.1.b.1)"


@pruefe("Pillaged Armory")
def armory_erobern_hier_bufft():
    """'... or when you conquer here, BUFF a friendly unit.'"""
    t = Tisch()
    t.ausruestung(0, karte("Pillaged Armory"), ort=0)
    u = t.einheit(0, 2)
    t.bewege(0, [u], 0)
    assert t.g.battlefields[0].controller == 0, "Schlachtfeld nicht erobert"
    assert u.buff == 1, "beim Erobern hier keine Einheit gebufft"


@pruefe("Pillaged Armory")
def armory_gegner_haelt_hier():
    """DEPLOY: 'When an opponent holds here, kill this.'"""
    t = Tisch()
    t.ausruestung(0, karte("Pillaged Armory"), ort=0)
    t.einheit(1, 2, ort=0)
    t.kontrolle(0, 1)
    t.zugbeginn(1)
    assert not any(g.card.name == "Pillaged Armory" for g in t.ausruestungen(0)), "Ausrüstung nicht zerstört"
    assert any(c.name == "Pillaged Armory" for c in t.ablage(0)), "Ausrüstung nicht im Abfall"


@pruefe("Portable Portal")
def portal_ist_ausruestung_und_macht_bereit():
    """Portable Portal ist Ausrüstung (DEPLOY 830.1.a, 'this', keine Might; 053.2), auch wenn die Galerie 'Unit'
    meldet. 'When you play this, you may pay [Body] to ready a unit here.' (Galerie-Daten ":rb_rune_body:")"""
    t = Tisch()
    u = t.einheit(0, 3, ort=0, bereit=False)
    t.kontrolle(0, 0)
    runen = t.runen(0)
    t.spiele(0, karte("Portable Portal"), ziel=0)
    assert not t.neue(0, "Portable Portal"), "als Einheit gespielt"
    assert any(g.card.name == "Portable Portal" and g.loc == 0 for g in t.ausruestungen(0)), \
        "nicht als Ausrüstung am Schlachtfeld"
    assert not u.exhausted, "Einheit hier nicht bereit gemacht"
    assert t.runen(0) == runen - 1, "1 Body-Power für das Bereitmachen nicht bezahlt"


@pruefe("Portable Portal")
def portal_ohne_body_power_kein_bereitmachen():
    """Ohne Body-Rune ist [Body] nicht bezahlbar: Das Portal kommt ins Spiel, die Einheit bleibt erschöpft."""
    t = Tisch()
    t.g.players[0].runes = [Rune("Fury") for _ in range(4)]
    u = t.einheit(0, 3, ort=0, bereit=False)
    t.kontrolle(0, 0)
    t.spiele(0, karte("Portable Portal"), ziel=0)
    assert any(g.card.name == "Portable Portal" and g.loc == 0 for g in t.ausruestungen(0)), \
        "nicht als Ausrüstung am Schlachtfeld"
    assert u.exhausted, "Einheit ohne Body-Power bereit gemacht"
    assert t.runen(0) == 4, "Rune recycelt, obwohl keine Body-Power vorhanden war"


@pruefe("Portable Portal")
def portal_ganking_hier():
    """'Friendly units here have GANKING.' Einheiten an einem anderen Schlachtfeld nicht."""
    t = Tisch()
    t.ausruestung(0, karte("Portable Portal"), ort=0)
    u = t.einheit(0, 3, ort=0)
    dort = t.einheit(0, 3, ort=1)
    t.kontrolle(0, 0)
    t.kontrolle(1, 0)
    assert t.kann_bewegen(u, 0, 1), "Einheit hier hat kein GANKING"
    assert not t.kann_bewegen(dort, 1, 0), "Einheit an einem anderen Schlachtfeld hat GANKING"


@pruefe("Punch First")
def punch_first_plus_fuenf():
    """'Give a unit +5 Might this turn.'"""
    t = Tisch()
    u = t.einheit(0, 2)
    t.spiele(0, karte("Punch First"))
    assert t.might(u) == 7, f"Might {t.might(u)} statt 7"
    t.zugende()
    assert t.might(u) == 2, "Bonus hält über das Zugende"


@pruefe("Punch First")
def punch_first_action_im_showdown():
    """ACTION (806): im Showdown spielbar."""
    t = Tisch()
    t.einheit(0, 2, ort=0)
    t.einheit(1, 3, ort=0)
    t.hand(0).append(karte("Punch First"))
    assert t.bietet(t.showdown_optionen(0, 0), "Punch First"), "im Showdown nicht spielbar"


@pruefe("Showstopper")
def showstopper_bufft_und_bewegt():
    """'Buff a friendly unit in your base, then move it to a battlefield.' Ein Bewegen durch Effekt braucht keine
    bereite Einheit (421.3, 451)."""
    t = Tisch()
    u = t.einheit(0, 2, bereit=False)
    t.spiele(0, karte("Showstopper"))
    assert u.buff == 1, "Einheit nicht gebufft"
    assert t.ort(u) in (0, 1), "Einheit nicht an ein Schlachtfeld bewegt"


@pruefe("Showstopper")
def showstopper_nur_aus_der_basis():
    """'a friendly unit in your base': eine Einheit am Schlachtfeld ist kein Ziel."""
    t = Tisch()
    u = t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    t.spiele(0, karte("Showstopper"))
    assert u.buff == 0 and t.ort(u) == 0, "Einheit am Schlachtfeld gebufft oder bewegt"


@pruefe("Call to Glory")
def call_to_glory_buff_statt_kosten():
    """'As you play this, you may spend a buff as an additional cost. If you do, ignore this spell's cost.
    Give a unit +3 Might this turn.' Mit nur 2 bereiten Runen ist der Zauber nur über den Buff spielbar."""
    t = Tisch()
    t.g.players[0].runes = [Rune("Order"), Rune("Order")]
    u = t.einheit(0, 2)
    u.buff = 1
    t.spiele(0, karte("Call to Glory"))
    assert u.buff == 0, "Buff nicht ausgegeben (Zauber nicht gespielt)"
    assert t.bereite_runen(0) == 2, "Kosten trotz ausgegebenem Buff bezahlt"
    assert t.might(u) == 5, f"Might {t.might(u)} statt 2 + 3"


@pruefe("Call to Glory")
def call_to_glory_ohne_buff():
    """Ohne Buff: die vollen Kosten (3 Energie)."""
    t = Tisch()
    u = t.einheit(0, 2)
    bereit, alle = t.bereite_runen(0), t.runen(0)
    t.spiele(0, karte("Call to Glory"))
    assert t.bereite_runen(0) == bereit - 3, "ohne Buff nicht 3 Energie bezahlt"
    assert t.runen(0) == alle, "Runen recycelt (Power statt Energie bezahlt)"
    assert t.might(u) == 5, f"Might {t.might(u)} statt 2 + 3"


@pruefe("Call to Glory")
def call_to_glory_reaction_im_showdown():
    """REACTION (813): im Showdown spielbar."""
    t = Tisch()
    t.einheit(0, 2, ort=0)
    t.einheit(1, 3, ort=0)
    t.hand(0).append(karte("Call to Glory"))
    assert t.bietet(t.showdown_optionen(0, 0), "Call to Glory"), "im Showdown nicht spielbar"


@pruefe("Rampage")
def rampage_mit_zusatzkosten():
    """'As you play this, you may pay [Body] as an additional cost. Choose a friendly unit and an enemy unit. If you
    paid the additional cost, give the friendly unit +2 Might this turn. They deal damage equal to their Mights to
    each other.'"""
    t = Tisch()
    f = t.einheit(0, 4)
    e = t.einheit(1, 5)
    runen = t.runen(0)
    t.spiele(0, karte("Rampage"))
    assert t.runen(0) == runen - 1, "Zusatzkosten (1 Body-Power) nicht bezahlt"
    assert not t.auf_dem_feld(e), "Gegner (5) überlebt 6 Schaden"
    assert t.auf_dem_feld(f), "eigene Einheit (6) stirbt an 5 Schaden"


@pruefe("Rampage")
def rampage_schaden_gegenseitig():
    """Ohne Zusatzkosten (keine Body-Rune): beide teilen ihre Might als Schaden aus."""
    t = Tisch()
    t.g.players[0].runes = [Rune("Fury") for _ in range(6)]
    f = t.einheit(0, 3)
    e = t.einheit(1, 5)
    t.spiele(0, karte("Rampage"))
    assert not t.auf_dem_feld(f), "eigene Einheit (3) überlebt 5 Schaden"
    assert t.auf_dem_feld(e) and e.damage == 3, f"Gegner hat {e.damage} statt 3 Schaden"


@pruefe("Sabotage")
def sabotage_recycelt_nicht_einheit():
    """'Choose an opponent. They reveal their hand. Choose a non-unit card from it, and recycle that card.'"""
    t = Tisch()
    einheit = dummy(3, "Gegner-Einheit", energie=3)
    spruch = zauber("Draw 1.", energie=2, name="Gegner-Zauber")
    t.hand(1).extend([einheit, spruch])
    t.spiele(0, karte("Sabotage"))
    namen = [c.name for c in t.hand(1)]
    assert namen == [einheit.name], f"gegnerische Hand {namen}"
    assert t.g.players[1].library[0].name == spruch.name, "Zauber nicht unter das Deck recycelt"


@pruefe("Monastery of Hirana")
def monastery_buff_gegen_karte():
    """'When you conquer here, you may spend a buff to draw 1.'"""
    t = Tisch()
    t.schlachtfeld(0, "Monastery of Hirana")
    u = t.einheit(0, 2)
    u.buff = 1
    t.bewege(0, [u], 0)
    assert t.g.battlefields[0].controller == 0, "Schlachtfeld nicht erobert"
    assert u.buff == 0 and len(t.hand(0)) == 1, "Buff nicht gegen eine Karte getauscht"


@pruefe("Monastery of Hirana")
def monastery_ohne_buff_kein_ziehen():
    """Ohne Buff gibt es nichts auszugeben: kein Ziehen."""
    t = Tisch()
    t.schlachtfeld(0, "Monastery of Hirana")
    u = t.einheit(0, 2)
    t.bewege(0, [u], 0)
    assert t.g.battlefields[0].controller == 0, "Schlachtfeld nicht erobert"
    assert len(t.hand(0)) == 0, "ohne Buff gezogen"


@pruefe("Valley of Idols")
def valley_einheit_hier_buffen():
    """'When a player plays a unit here, they may pay 1 to BUFF it.' (1 Energie)"""
    t = Tisch()
    t.schlachtfeld(0, "Valley of Idols")
    t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    bereit, alle = t.bereite_runen(0), t.runen(0)
    t.spiele(0, dummy(2, "Neu hier", energie=1), ziel=0)
    neu = _einzige(t, 0, "Neu hier")
    assert neu.buff == 1, "gespielte Einheit nicht gebufft"
    assert t.bereite_runen(0) == bereit - 2, "nicht 1 Energie für den Buff bezahlt"
    assert t.runen(0) == alle, "Runen recycelt (Power statt Energie bezahlt)"


@pruefe("Sunken Temple")
def sunken_temple_mighty_zieht():
    """'When you conquer here with one or more MIGHTY units, you may pay 1 to draw 1.' (1 Energie)"""
    t = Tisch()
    t.schlachtfeld(0, "Sunken Temple")
    u = t.einheit(0, 5)
    bereit, alle = t.bereite_runen(0), t.runen(0)
    t.bewege(0, [u], 0)
    assert len(t.hand(0)) == 1, "mit MIGHTY-Einheit erobert, aber nicht gezogen"
    assert t.bereite_runen(0) == bereit - 1, "nicht 1 Energie bezahlt"
    assert t.runen(0) == alle, "Runen recycelt (Power statt Energie bezahlt)"


@pruefe("Sunken Temple")
def sunken_temple_ohne_mighty():
    """Ohne MIGHTY-Einheit: kein Ziehen."""
    t = Tisch()
    t.schlachtfeld(0, "Sunken Temple")
    u = t.einheit(0, 4)
    t.bewege(0, [u], 0)
    assert len(t.hand(0)) == 0, "ohne MIGHTY-Einheit gezogen"
