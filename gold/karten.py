"""Gold-Set (#50): 60 Karten mit je einem Test des Spielverhaltens laut Kartentext.

Je 20 Karten aus Origins (ogn) und Vendetta (ven) (bekannte Sets) und Radiance (rad, neuestes Set,
zurückgehalten). Auswahl: gold/auswahl.py. Ein Test besteht nur, wenn die Engine die Karte so ausführt,
wie der Kartentext es verlangt (alle Sätze; Erinnerungstext in Klammern erklärt nur). Bei "may"-Effekten
ist der Aufbau so gewählt, dass die Wahl eindeutig vorteilhaft ist.

Regeln für dieses Set:
- Tests prüfen Verhalten, nie Parser-Ausgaben oder Engine-Interna.
- Tests werden nicht an die Engine angepasst. Ändert sich ein Test, prüft regel-pruefer ihn erneut.
- Die Radiance-Karten sind zurückgehalten: Parser-Runden dürfen nicht gezielt für sie gebaut werden.
"""
from __future__ import annotations

from riftbound.engine import Move, WIN_POINTS

from .harness import Tisch, dummy, karte, zauber

GOLD: list[dict] = []


def gold(set_id: str, name: str):
    def deco(fn):
        GOLD.append({"set": set_id, "name": name, "test": fn})
        return fn
    return deco


SCHADEN_3 = "REACTION\nDeal 3 to a unit at a battlefield."   # Gegner darf im fremden Zug nur REACTION spielen


# ======================================================================
# Origins (ogn)
# ======================================================================

@gold("ogn", "Pit Rookie")
def _(t: Tisch):
    """When you play me, buff another friendly unit."""
    a = t.einheit(0, 2)
    assert t.spiele(0, karte("Pit Rookie"))
    rookie = [u for u in t.einheiten(0) if u.card.name == "Pit Rookie"][0]
    assert a.buff == 1 and t.might(a) == 3, "andere Einheit bekommt +1-Buff"
    assert rookie.buff == 0, "Pit Rookie bufft nicht sich selbst"


@gold("ogn", "Imperial Decree")
def _(t: Tisch):
    """When any unit takes damage this turn, kill it."""
    gegner = t.einheit(1, 5, ort=0)
    meine = t.einheit(0, 2)
    assert t.spiele(0, karte("Imperial Decree"))
    t.bewege(0, [meine], 0)          # Kampf: 2 Schaden am 5er Gegner
    assert not t.auf_dem_feld(gegner), "beschädigte Einheit stirbt"


@gold("ogn", "Rebuke")
def _(t: Tisch):
    """Return a unit at a battlefield to its owner's hand."""
    am_feld = t.einheit(1, 3, ort=0)
    in_basis = t.einheit(1, 7)
    assert t.spiele(0, karte("Rebuke"))
    assert not t.auf_dem_feld(am_feld) and am_feld.card in t.hand(1)
    assert t.auf_dem_feld(in_basis), "Einheit in der Basis ist kein gültiges Ziel"


@gold("ogn", "Mushroom Pouch")
def _(t: Tisch):
    """At the start of your Beginning Phase, if you control a facedown card at a battlefield, draw 1."""
    t.ausruestung(0, karte("Mushroom Pouch"))
    vorher = len(t.hand(0))
    t.zugbeginn(0)
    ohne = len(t.hand(0)) - vorher                  # nur das normale Ziehen
    t.g.battlefields[0].hidden[0] = dummy(1, "Verdeckt")
    t.g.battlefields[0].hidden_turn[0] = t.g.turn
    vorher = len(t.hand(0))
    t.zugbeginn(0)
    mit = len(t.hand(0)) - vorher
    assert mit == ohne + 1, (ohne, mit)


@gold("ogn", "Seal of Strength")
def _(t: Tisch):
    """exhaust: REACTION — ADD R."""
    seal = t.ausruestung(0, karte("Seal of Strength"))
    t.g.players[0].runes = []
    teuer = zauber("Draw 1.", energie=0, macht=1, domaene="Body")
    assert t.spiele(0, teuer), "die Siegel-Power bezahlt einen Power-Punkt"
    assert seal.exhausted


@gold("ogn", "Treasure Trove")
def _(t: Tisch):
    """When this leaves the board, draw 1 and channel 1 rune exhausted. R, exhaust: Kill this."""
    trove = t.ausruestung(0, karte("Treasure Trove"))
    hand, runen = len(t.hand(0)), t.runen(0)
    assert t.aktiviere(0, trove)
    assert trove not in t.ausruestungen(0) and trove.card in t.ablage(0)
    assert len(t.hand(0)) == hand + 1
    # R bezahlt (eine Rune recycelt), eine neue erschöpfte Rune kanalisiert
    neu = t.g.players[0].runes[-1]
    assert neu.exhausted and t.runen(0) == runen, "eine Rune recycelt (R), eine neu kanalisiert"


@gold("ogn", "Find Your Center")
def _(t: Tisch):
    """Costs 2 less if an opponent is within 3 points of the Victory Score. Draw 1, channel 1 rune exhausted."""
    k = karte("Find Your Center")
    assert t.g.cost(0, k)[0] == 3
    t.g.players[1].points = WIN_POINTS - 3
    assert t.g.cost(0, k)[0] == 1
    hand, runen = len(t.hand(0)), t.runen(0)
    assert t.spiele(0, k)
    assert len(t.hand(0)) == hand + 1 and t.runen(0) == runen + 1
    assert t.g.players[0].runes[-1].exhausted


@gold("ogn", "Ekko - Recurrent")
def _(t: Tisch):
    """ACCELERATE. DEATHKNELL — Recycle me to ready your runes."""
    k = karte("Ekko - Recurrent")
    assert t.spiele(0, k, accelerate=True)
    ekko = [u for u in t.einheiten(0) if u.card is k][0]
    assert not ekko.exhausted, "mit Accelerate bereit"
    for r in t.g.players[0].runes:
        r.exhausted = True
    t.g._kill(ekko)
    assert t.bereite_runen(0) == t.runen(0), "alle Runen bereit"
    assert k not in t.ablage(0) and k in t.g.players[0].library, "Ekko wird recycelt"


@gold("ogn", "Siphon Power - Viktor")
def _(t: Tisch):
    """Choose a battlefield. Friendly units there +1 Might, enemy units there -1 Might (min 1) this turn."""
    meine = t.einheit(0, 3, ort=0)
    g3, g1 = t.einheit(1, 3, ort=0), t.einheit(1, 1, ort=0)
    anderswo = t.einheit(1, 3, ort=1)
    assert t.spiele(0, karte("Siphon Power - Viktor"))
    assert (t.might(meine), t.might(g3), t.might(g1), t.might(anderswo)) == (4, 2, 1, 3)


@gold("ogn", "Mystic Reversal")
def _(t: Tisch):
    """REACTION. Gain control of a spell. You may make new choices for it."""
    t2 = Tisch(bots=True)
    t2.g.players[1].hand.append(karte("Mystic Reversal"))
    t2.g.active = 0
    h0, h1 = len(t2.hand(0)), len(t2.hand(1))
    assert t2.spiele(0, zauber("Draw 2."))
    assert len(t2.hand(1)) == h1 - 1 + 2, "Spieler 1 übernimmt den Zauber und zieht 2"
    assert len(t2.hand(0)) == h0, "Spieler 0 zieht nicht"


@gold("ogn", "Promising Future")
def _(t: Tisch):
    """Each player looks at their top 5, chooses one, recycles the rest; each plays those cards, ignoring Energy."""
    for p in (0, 1):
        t.g.players[p].library[-1] = dummy(6, f"Großer {p}", energie=8)
    e0, e1 = len(t.einheiten(0)), len(t.einheiten(1))
    lib0 = len(t.g.players[0].library)
    assert t.spiele(0, karte("Promising Future"))
    assert any(u.card.name == "Großer 0" for u in t.einheiten(0))
    assert any(u.card.name == "Großer 1" for u in t.einheiten(1))
    assert len(t.g.players[0].library) == lib0 - 1, "vier Karten recycelt, eine gespielt"


@gold("ogn", "Reinforce")
def _(t: Tisch):
    """Look at top 5. You may banish a unit among them, then play it, reducing its cost by 5. Recycle the rest."""
    t.g.players[0].library[-2] = dummy(6, "Verstärkung", energie=6)
    lib = len(t.g.players[0].library)
    assert t.spiele(0, karte("Reinforce"))
    assert any(u.card.name == "Verstärkung" for u in t.einheiten(0))
    assert len(t.g.players[0].library) == lib - 1


@gold("ogn", "Sprite Mother")
def _(t: Tisch):
    """When you play me, play a ready 3 Might Sprite unit token with TEMPORARY here."""
    k = karte("Sprite Mother")
    assert t.spiele(0, k)
    tokens = [u for u in t.einheiten(0) if u.token]
    mutter = [u for u in t.einheiten(0) if u.card is k][0]
    assert len(tokens) == 1 and t.might(tokens[0]) == 3 and not tokens[0].exhausted
    assert t.ort(tokens[0]) == t.ort(mutter), "Token entsteht am Ort von Sprite Mother"
    t.zugbeginn(0)
    assert not t.auf_dem_feld(tokens[0]), "Token stirbt zu Beginn des eigenen Zugs"
    assert t.auf_dem_feld(mutter), "Sprite Mother selbst ist nicht TEMPORARY"


@gold("ogn", "Ahri - Alluring")
def _(t: Tisch):
    """When I hold, you score 1 point."""
    t.einheit(0, karte("Ahri - Alluring"), ort=0)
    t.kontrolle(0, 0)
    t.zugbeginn(0)
    assert t.punkte(0) == 2, "1 Punkt fürs Halten + 1 Punkt von Ahri"


@gold("ogn", "Divine Judgment")
def _(t: Tisch):
    """Each player chooses 2 units, 2 gear, 2 runes, and 2 cards in their hands. Recycle the rest."""
    for p in (0, 1):
        for m in (1, 2, 3):
            t.einheit(p, m)
        for i in range(3):
            t.ausruestung(p, dummy(0, f"Gear {p}-{i}", typ="Gear"))
        t.g.players[p].hand += [dummy(1, f"Hand {p}-{i}") for i in range(4)]
    assert t.spiele(0, karte("Divine Judgment"))
    for p in (0, 1):
        assert len(t.einheiten(p)) == 2 and len(t.ausruestungen(p)) == 2
        assert t.runen(p) == 2 and len(t.hand(p)) == 2


@gold("ogn", "Lee Sin - Centered")
def _(t: Tisch):
    """ACCELERATE. Other buffed friendly units at my battlefield have +2 Might."""
    t.einheit(0, karte("Lee Sin - Centered"), ort=0)
    a = t.einheit(0, 2, ort=0)
    a.buff = 1
    b = t.einheit(0, 2, ort=0)
    c = t.einheit(0, 2)
    c.buff = 1
    assert (t.might(a), t.might(b), t.might(c)) == (5, 2, 3)


@gold("ogn", "Crackshot Corsair")
def _(t: Tisch):
    """When I attack, deal 1 to an enemy unit here."""
    gegner = t.einheit(1, 4, ort=0)
    corsair = t.einheit(0, karte("Crackshot Corsair"))
    t.bewege(0, [corsair], 0)
    assert not t.auf_dem_feld(gegner), "1 Schaden beim Angriff + 3 Kampfschaden töten den 4er"


@gold("ogn", "Retreat")
def _(t: Tisch):
    """Return a friendly unit to its owner's hand. Its owner channels 1 rune exhausted."""
    u = t.einheit(0, 3, ort=0)
    t.einheit(1, 5, ort=0)
    runen = t.runen(0)
    assert t.spiele(0, karte("Retreat"))
    assert not t.auf_dem_feld(u) and u.card in t.hand(0), "Einheit geht auf die Hand"
    assert t.runen(0) == runen + 1 and t.g.players[0].runes[-1].exhausted


@gold("ogn", "Qiyana - Victorious")
def _(t: Tisch):
    """DEFLECT. When I conquer, draw 1 or channel 1 rune exhausted."""
    q = t.einheit(0, karte("Qiyana - Victorious"))
    hand, runen = len(t.hand(0)), t.runen(0)
    t.bewege(0, [q], 0)
    gezogen, kanalisiert = len(t.hand(0)) - hand, t.runen(0) - runen
    assert (gezogen, kanalisiert) in ((1, 0), (0, 1)), "genau eine der beiden Wahlen"
    assert q.kw("DEFLECT")


@gold("ogn", "Gemcraft Seer")
def _(t: Tisch):
    """VISION. Other friendly units have VISION (look at top card when played; may recycle it)."""
    t.einheit(0, karte("Gemcraft Seer"))
    lib = t.g.players[0].library
    schlecht = dummy(0, "Unspielbar", energie=12)
    lib.append(schlecht)
    assert t.spiele(0, dummy(2, "Neu"))
    assert lib[-1] is not schlecht and lib[0] is schlecht, "unbrauchbare oberste Karte wird recycelt"


# ======================================================================
# Vendetta (ven)
# ======================================================================

@gold("ven", "Hungry Wolf")
def _(t: Tisch):
    """R: Ready me and +1 Might this turn. Only if you've chosen an enemy unit this turn; once each turn."""
    wolf = t.einheit(0, karte("Hungry Wolf"), ort=0, bereit=False)
    t.einheit(1, 2, ort=1)
    assert not t.aktiviere(0, wolf), "noch keine gegnerische Einheit gewählt"
    assert t.spiele(0, zauber("Deal 1 to a unit at a battlefield."))
    assert t.aktiviere(0, wolf)
    assert not wolf.exhausted and t.might(wolf) == 5
    wolf.exhausted = True
    assert not t.aktiviere(0, wolf), "nur einmal pro Zug"


@gold("ven", "Ambessa - The Wolf")
def _(t: Tisch):
    """EMPOWER 3R. EMPOWERED: +3 Might and can't be dealt damage unless I'm in combat."""
    a = t.einheit(0, karte("Ambessa - The Wolf"), ort=0)
    t.empowere(0, a)
    assert a.empowered and t.might(a) == 7
    assert t.spiele(1, zauber(SCHADEN_3))
    assert a.damage == 0 and t.auf_dem_feld(a)


@gold("ven", "Mel - Defiant Soul")
def _(t: Tisch):
    """EMPOWER — Discard a spell. When I become EMPOWERED, banish an enemy unit at a battlefield with 3 Might or less."""
    mel = t.einheit(0, karte("Mel - Defiant Soul"))
    sp = zauber("Draw 1.", name="Abwurf")
    t.hand(0).append(sp)
    klein, gross = t.einheit(1, 3, ort=0), t.einheit(1, 4, ort=1)
    t.empowere(0, mel)
    assert mel.empowered and sp in t.ablage(0)
    assert not t.auf_dem_feld(klein) and klein.card not in t.ablage(1), "verbannt, nicht in der Ablage"
    assert t.auf_dem_feld(gross)


@gold("ven", "Shadowblade Lurker")
def _(t: Tisch):
    """I cost 2 less for each card with my name in your trash."""
    k = karte("Shadowblade Lurker")
    assert t.g.cost(0, k)[0] == 5
    t.ablage(0).extend([k, k])
    assert t.g.cost(0, k)[0] == 1


@gold("ven", "Shadow Fiend")
def _(t: Tisch):
    """EMPOWER 2R. EMPOWERED: I have ASSAULT 3."""
    f = t.einheit(0, karte("Shadow Fiend"))
    assert t.g.combat_power(f, True) == 2, "ohne Empower kein Assault"
    t.empowere(0, f)
    assert t.g.combat_power(f, True) == 5 and t.g.combat_power(f, False) == 2


@gold("ven", "Public Execution")
def _(t: Tisch):
    """Choose a friendly unit. Kill an enemy unit with less Might than it. FLOW 5RR."""
    t.einheit(0, 3, ort=0)
    klein, gross = t.einheit(1, 2, ort=0), t.einheit(1, 4, ort=1)
    k = karte("Public Execution")
    assert t.spiele(0, k)
    assert not t.auf_dem_feld(klein) and t.auf_dem_feld(gross)
    assert k in t.ablage(0)
    assert any(getattr(a, "card", None) is k for a in t.g.legal_actions()), "aus der Ablage per FLOW spielbar"


@gold("ven", "Covert Informant")
def _(t: Tisch):
    """EMPOWER 3. EMPOWERED: When I move, draw 1."""
    ci = t.einheit(0, karte("Covert Informant"))
    hand = len(t.hand(0))
    t.bewege(0, [ci], 0)
    assert len(t.hand(0)) == hand, "ohne Empower kein Ziehen"
    t2 = Tisch()
    ci2 = t2.einheit(0, karte("Covert Informant"))
    t2.empowere(0, ci2)
    hand = len(t2.hand(0))
    t2.bewege(0, [ci2], 0)
    assert len(t2.hand(0)) == hand + 1


@gold("ven", "Death Mark")
def _(t: Tisch):
    """BURN 3. Play a 0 Might Shadow Clone unit token (When I attack, may banish a unit from trash: ASSAULT 4). FLOW."""
    lib = len(t.g.players[0].library)
    k = karte("Death Mark")
    assert t.spiele(0, k)
    assert len(t.g.players[0].library) == lib - 3 and len(t.ablage(0)) == 4, "3 Karten verbrannt + Death Mark"
    klone = [u for u in t.einheiten(0) if u.token]
    assert len(klone) == 1 and t.might(klone[0]) == 0
    klon = klone[0]
    klon.exhausted = False
    gegner = t.einheit(1, 3, ort=0)
    t.bewege(0, [klon], 0)
    assert not t.auf_dem_feld(gegner), "Klon greift mit ASSAULT 4 an"


@gold("ven", "Noxian Demolitionist")
def _(t: Tisch):
    """When I conquer, you may kill a gear with Energy cost no more than my Might."""
    billig = t.ausruestung(1, dummy(0, "Billig", energie=1, typ="Gear"))
    teuer = t.ausruestung(1, dummy(0, "Teuer", energie=3, typ="Gear"))
    nd = t.einheit(0, karte("Noxian Demolitionist"))
    t.bewege(0, [nd], 0)
    assert billig not in t.ausruestungen(1) and teuer in t.ausruestungen(1)


@gold("ven", "Shen - Leader of the Kinkou Order")
def _(t: Tisch):
    """SHIELD. When I hold, if there is exactly one other unit you control here, you score 1 point."""
    t.einheit(0, karte("Shen - Leader of the Kinkou Order"), ort=0)
    t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    t.zugbeginn(0)
    assert t.punkte(0) == 2
    t2 = Tisch()
    t2.einheit(0, karte("Shen - Leader of the Kinkou Order"), ort=0)
    t2.einheit(0, 2, ort=0)
    t2.einheit(0, 2, ort=0)
    t2.kontrolle(0, 0)
    t2.zugbeginn(0)
    assert t2.punkte(0) == 1, "zwei andere Einheiten: kein Zusatzpunkt"


@gold("ven", "Jagged Cutlass")
def _(t: Tisch):
    """Equip R (attach to a unit you control). +2 Might. I can't be moved by enemy spells and abilities."""
    u = t.einheit(0, 3, ort=0)
    k = karte("Jagged Cutlass")
    assert t.spiele(0, k)
    assert not u.gear, "Ausspielen legt noch nicht an; Equip ist eine eigene Fähigkeit (R)"
    gi = [g_ for g_ in t.ausruestungen(0) if g_.card is k]
    assert gi and t.aktiviere(0, gi[0]), "Equip-Fähigkeit nutzbar"
    assert len(u.gear) == 1 and t.might(u) == 5, "angelegt, +2 Might"
    assert t.spiele(1, zauber("REACTION\nMove a unit from a battlefield to its base."))
    assert t.ort(u) == 0, "gegnerischer Zauber kann die Einheit nicht bewegen"


@gold("ven", "Wild Claw")
def _(t: Tisch):
    """Look at top 5; may banish a unit or gear and play it, -5 Energy; recycle the rest; then may Empower it."""
    t.g.players[0].library[-3] = karte("Covert Informant")
    lib = len(t.g.players[0].library)
    assert t.spiele(0, karte("Wild Claw"))
    ci = [u for u in t.einheiten(0) if u.card.name == "Covert Informant"]
    assert ci and ci[0].empowered
    assert len(t.g.players[0].library) == lib - 1


@gold("ven", "Acceleration Gate")
def _(t: Tisch):
    """Ready up to 4 units, gear, and/or runes."""
    from riftbound.engine import Rune
    us = [t.einheit(0, 2, bereit=False) for _ in range(3)]
    gs = [t.ausruestung(0, dummy(0, f"G{i}", typ="Gear")) for i in range(2)]
    for g_ in gs:
        g_.exhausted = True
    # genau so viele bereite Runen, wie die Kosten (3 Energie + 1 Power) verbrauchen
    t.g.players[0].runes = [Rune(d) for d in ("Mind", "Body", "Mind", "Body")] + \
        [Rune(d, exhausted=True) for d in ("Mind", "Body", "Calm", "Fury") * 3]
    k = karte("Acceleration Gate")
    probe = t.g.clone()                       # wie viele Runen nach dem Bezahlen noch bereit sind
    probe._pay(0, probe._payment_plan(0, *probe.cost(0, k), k.domains))
    rest = sum(not r.exhausted for r in probe.players[0].runes)
    assert t.spiele(0, k)
    bereit = sum(not u.exhausted for u in us) + sum(not g_.exhausted for g_ in gs) + t.bereite_runen(0) - rest
    assert bereit == 4, f"genau 4 Objekte bereit gemacht, nicht {bereit}"


@gold("ven", "Nasus - Guardian of Knowledge")
def _(t: Tisch):
    """Once each turn, when an enemy unit here dies, channel 1 rune exhausted."""
    t.einheit(0, karte("Nasus - Guardian of Knowledge"), ort=0)
    a, b = t.einheit(1, 2, ort=0), t.einheit(1, 2, ort=0)
    c = t.einheit(1, 2, ort=1)
    runen = t.runen(0)
    t.g._kill(c)
    assert t.runen(0) == runen, "anderes Schlachtfeld zählt nicht"
    t.g._kill(a)
    t.g._kill(b)
    assert t.runen(0) == runen + 1, "nur einmal pro Zug"


@gold("ven", "Guttural Roar")
def _(t: Tisch):
    """Give a unit +2 Might this turn. If it's EMPOWERED, give it +4 Might this turn instead."""
    u = t.einheit(0, 3, ort=0)
    assert t.spiele(0, karte("Guttural Roar"))
    assert t.might(u) == 5
    t2 = Tisch()
    e = t2.einheit(0, 3, ort=0)
    e.empowered = 1
    assert t2.spiele(0, karte("Guttural Roar"))
    assert t2.might(e) == 7


@gold("ven", "Glowstone")
def _(t: Tisch):
    """At the end of your turn, kill this and deal 5 to all units you control. (Ability: give it away.)"""
    gs = t.ausruestung(0, karte("Glowstone"))
    gross, klein = t.einheit(0, 6), t.einheit(0, 3)
    feind = t.einheit(1, 3)
    t.zugende()
    assert gs not in t.ausruestungen(0)
    assert t.auf_dem_feld(gross) and not t.auf_dem_feld(klein) and t.auf_dem_feld(feind)


@gold("ven", "Ocean Drake")
def _(t: Tisch):
    """You may play me to an open battlefield. When you play me, you may return a non-Dragon unit to its owner's hand."""
    drache = t.einheit(1, dummy(9, "Feind-Drache", tags=("Dragon",)), ort=1)
    normal = t.einheit(1, 3, ort=1)
    assert t.spiele(0, karte("Ocean Drake"), ziel=0)
    assert any(u.card.name == "Ocean Drake" for u in t.g.battlefields[0].units)
    assert normal.card in t.hand(1) and t.auf_dem_feld(drache)


@gold("ven", "Zed - From the Shadows")
def _(t: Tisch):
    """You may discard 1 as an additional cost. If you paid it, play a 0 Might Shadow Clone unit token."""
    abwurf = dummy(0, "Abwurf", energie=12)          # unspielbare Karte: Abwerfen ist klar vorteilhaft
    t.hand(0).append(abwurf)
    assert t.spiele(0, karte("Zed - From the Shadows"))
    assert abwurf in t.ablage(0)
    assert len([u for u in t.einheiten(0) if u.token]) == 1
    t2 = Tisch()
    assert t2.spiele(0, karte("Zed - From the Shadows"))
    assert not [u for u in t2.einheiten(0) if u.token], "ohne Abwurf kein Klon"


@gold("ven", "Disciple of Shen")
def _(t: Tisch):
    """HIDDEN. I have SHIELD 3 while I'm at a battlefield with exactly one other unit you control."""
    d = t.einheit(0, karte("Disciple of Shen"), ort=0)
    assert t.g.combat_power(d, False) == 1
    t.einheit(0, 2, ort=0)
    assert t.g.combat_power(d, False) == 4
    t.einheit(0, 2, ort=0)
    assert t.g.combat_power(d, False) == 1


@gold("ven", "Ki Barrier")
def _(t: Tisch):
    """Choose a unit. Prevent the next 7 damage that would be dealt to it this turn."""
    u = t.einheit(0, 3, ort=0)
    assert t.spiele(0, karte("Ki Barrier"))
    assert t.spiele(1, zauber("REACTION\nDeal 6 to a unit at a battlefield."))
    assert t.auf_dem_feld(u) and u.damage == 0


# ======================================================================
# Radiance (rad) – zurückgehalten
# ======================================================================

@gold("rad", "Riven - Broken Blade")
def _(t: Tisch):
    """When I become exhausted, choose one not chosen this turn: BUFF me / spend buff to STUN / spend buff to ready."""
    r = t.einheit(0, karte("Riven - Broken Blade"))
    t.bewege(0, [r], 0)
    assert r.buff == 1 or not r.exhausted, "ohne Buff ist nur 'BUFF me' möglich"
    assert r.buff == 1


@gold("rad", "Cataclysm")
def _(t: Tisch):
    """Opponents can't play spells this turn. Move a friendly unit to an occupied enemy battlefield."""
    reaktion = "REACTION\nDraw 1."
    t0 = Tisch()
    assert t0.spiele(1, zauber(reaktion)), "Kontrolle: ohne Cataclysm ist die Reaktion spielbar"
    u = t.einheit(0, 6)
    t.einheit(1, 1, ort=1)
    t.kontrolle(1, 1)
    assert t.spiele(0, karte("Cataclysm"))
    assert t.ort(u) == 1
    assert not t.spiele(1, zauber(reaktion)), "Gegner darf diesen Zug keine Zauber spielen"


@gold("rad", "Ziggs - Explosive")
def _(t: Tisch):
    """1, exhaust: Play a Bomb gear token to a battlefield (DEPLOY; when it dies, deal 2 to an enemy there)."""
    z = t.einheit(0, karte("Ziggs - Explosive"))
    gegner = t.einheit(1, 2, ort=0)
    assert t.aktiviere(0, z)
    bomben = [g_ for g_ in t.ausruestungen(0) if g_.loc >= 0]
    assert len(bomben) == 1
    bombe = bomben[0]
    bombe.loc = 0
    t.g._remove_gear(0, bombe)
    assert not t.auf_dem_feld(gegner), "Bombe stirbt und trifft den Gegner dort"


@gold("rad", "The Good Stuff")
def _(t: Tisch):
    """DEPLOY. When you play this, discard 1, then draw 3. When you hold here, return this to its owner's hand."""
    t.hand(0).append(dummy(1, "Abwurf"))
    k = karte("The Good Stuff")
    t.einheit(0, 2, ort=0)
    assert t.spiele(0, k, ziel=0)
    assert len(t.hand(0)) == 3 and any(c.name == "Abwurf" for c in t.ablage(0))
    t.kontrolle(0, 0)
    t.zugbeginn(0)
    assert k in t.hand(0), "beim Halten zurück auf die Hand"


@gold("rad", "Party Crasher")
def _(t: Tisch):
    """I cost 1 less for each exhausted unit you control. TANK."""
    k = karte("Party Crasher")
    assert t.g.cost(0, k)[0] == 9
    for _ in range(3):
        t.einheit(0, 2, bereit=False)
    t.einheit(0, 2)
    assert t.g.cost(0, k)[0] == 6


@gold("rad", "Clocktower Guardian")
def _(t: Tisch):
    """PREDICT 3 on play/hold. DEATHKNELL: banish top card of Main Deck; may play it, ignoring its Energy cost."""
    t.g.players[0].library.append(dummy(5, "Oben", energie=6))
    cg = t.einheit(0, karte("Clocktower Guardian"))
    t.g._kill(cg)
    assert any(u.card.name == "Oben" for u in t.einheiten(0))


@gold("rad", "K'Sante - Dauntless")
def _(t: Tisch):
    """SHIELD. When I attack or defend, double the SHIELD of a unit you control here this turn."""
    t.einheit(0, karte("K'Sante - Dauntless"), ort=0)
    t.kontrolle(0, 0)
    angreifer = t.einheit(1, 6)
    t.bewege(1, [angreifer], 0)
    assert not t.auf_dem_feld(angreifer), "Verteidigung 4 + SHIELD 2 = 6 tötet den 6er"


@gold("rad", "Graves - Blasting Through")
def _(t: Tisch):
    """When I attack or defend, deal damage equal to my Might to all enemy units here. I don't deal combat damage."""
    t.einheit(0, karte("Graves - Blasting Through"), ort=0)
    t.kontrolle(0, 0)
    a, b = t.einheit(1, 3), t.einheit(1, 3)
    t.bewege(1, [a, b], 0)
    assert not t.auf_dem_feld(a) and not t.auf_dem_feld(b), "Graves verteidigt und trifft beide"


@gold("rad", "Lingering Animus")
def _(t: Tisch):
    """I enter ready if a friendly unit or gear died this turn."""
    k = karte("Lingering Animus")
    assert t.spiele(0, k)
    assert [u for u in t.einheiten(0) if u.card is k][0].exhausted
    t2 = Tisch()
    t2.g._kill(t2.einheit(0, 2))
    assert t2.spiele(0, k)
    assert not [u for u in t2.einheiten(0) if u.card is k][0].exhausted


@gold("rad", "Mournful Spirit")
def _(t: Tisch):
    """DEATHKNELL: You may kill a unit or gear here."""
    ms = t.einheit(0, karte("Mournful Spirit"), ort=0)
    hier, dort = t.einheit(1, 5, ort=0), t.einheit(1, 6, ort=1)
    t.g._kill(ms)
    assert not t.auf_dem_feld(hier) and t.auf_dem_feld(dort)


@gold("rad", "Command: Attack")
def _(t: Tisch):
    """Choose one — Move a friendly DEPLOY gear to a battlefield; or look at top 5, may reveal a gear and draw it."""
    t.g.players[0].library[-2] = dummy(0, "Gesuchte Ausrüstung", typ="Gear")
    assert t.spiele(0, karte("Command: Attack"))
    assert any(c.name == "Gesuchte Ausrüstung" for c in t.hand(0))


@gold("rad", "Meticulous Restorationist")
def _(t: Tisch):
    """When you play a card with Energy cost 7 or more, you may play me from your trash for R."""
    k = karte("Meticulous Restorationist")
    t.ablage(0).append(k)
    assert t.spiele(0, dummy(7, "Riese", energie=7))
    assert k not in t.ablage(0) and any(g_.card is k for g_ in t.ausruestungen(0))


@gold("rad", "Sneaky Zeebles")
def _(t: Tisch):
    """When I conquer, ADD R."""
    z = t.einheit(0, karte("Sneaky Zeebles"))
    t.bewege(0, [z], 0)
    for r in t.g.players[0].runes:
        r.exhausted = True
    t.g.players[0].runes = []
    assert t.spiele(0, zauber("Draw 1.", macht=1, domaene="Body")), "die erzeugte Power bezahlt den Zauber"
    assert not [g_ for g_ in t.ausruestungen(0)], "kein bleibendes Objekt"


@gold("rad", "Battle Preparations")
def _(t: Tisch):
    """[Show Off] a gear. Give a unit +2 Might this turn. If you showed off, ready up to 2 runes."""
    def lauf(mit_gear: bool) -> tuple[int, int]:
        t_ = Tisch()
        u = t_.einheit(0, 3, ort=0)
        if mit_gear:
            t_.ausruestung(0, dummy(0, "Vorzeige-Gear", typ="Gear"))
        for r in t_.g.players[0].runes[4:]:
            r.exhausted = True
        k = karte("Battle Preparations")
        probe = t_.g.clone()
        probe._pay(0, probe._payment_plan(0, *probe.cost(0, k), k.domains))
        rest = sum(not r.exhausted for r in probe.players[0].runes)
        assert t_.spiele(0, k)
        return t_.might(u), t_.bereite_runen(0) - rest
    assert lauf(True) == (5, 2), "mit Show Off: +2 Might und 2 Runen bereit"
    assert lauf(False) == (5, 0), "ohne Ausrüstung kein Show Off, keine Runen"


@gold("rad", "Strigian Oracle")
def _(t: Tisch):
    """When I become exhausted, PREDICT (look at top card; may recycle it)."""
    o = t.einheit(0, karte("Strigian Oracle"))
    lib = t.g.players[0].library
    schlecht = dummy(0, "Unspielbar", energie=12)
    lib.append(schlecht)
    t.bewege(0, [o], 0)
    assert lib[-1] is not schlecht and lib[0] is schlecht


@gold("rad", "Steadfast Outrider")
def _(t: Tisch):
    """TANK. While there are 2 or more other friendly units and/or gear at my battlefield, I have +2 Might."""
    o = t.einheit(0, karte("Steadfast Outrider"), ort=0)
    assert t.might(o) == 3
    t.einheit(0, 2, ort=0)
    assert t.might(o) == 3
    t.ausruestung(0, dummy(0, "Deploy-Gear", typ="Gear"), ort=0)
    assert t.might(o) == 5
    assert o.kw("TANK")


@gold("rad", "Gravity Field")
def _(t: Tisch):
    """DEPLOY. Opponents must pay 1R to move units to this battlefield. DEATHKNELL: Draw 1."""
    gf = t.ausruestung(0, karte("Gravity Field"), ort=0)
    t.einheit(1, 2)
    t.g.players[1].runes = []
    t.g.active = 1
    ziele = {a.dst for a in t.g.legal_actions() if isinstance(a, Move)}
    assert 1 in ziele and 0 not in ziele, "ohne 1R kein Zug zum Gravity Field"
    hand = len(t.hand(0))
    t.g._remove_gear(0, gf)
    assert len(t.hand(0)) == hand + 1


@gold("rad", "Satchel Charge")
def _(t: Tisch):
    """Move a friendly unit, then play a Bomb gear token to a battlefield."""
    u = t.einheit(0, 3)
    assert t.spiele(0, karte("Satchel Charge"))
    assert t.ort(u) in (0, 1)
    assert len([g_ for g_ in t.ausruestungen(0) if g_.loc >= 0]) == 1


@gold("rad", "Suave Negotiator")
def _(t: Tisch):
    """When you play me, choose an opponent. You and that player each draw 1."""
    h0, h1 = len(t.hand(0)), len(t.hand(1))
    assert t.spiele(0, karte("Suave Negotiator"))
    assert len(t.hand(0)) == h0 + 1 and len(t.hand(1)) == h1 + 1


@gold("rad", "Ekko - Ingenious")
def _(t: Tisch):
    """As an additional cost to play me, return a friendly unit to its owner's hand. GANKING."""
    k = karte("Ekko - Ingenious")
    assert not t.spiele(0, k), "ohne eigene Einheit nicht spielbar"
    t.hand(0).remove(k)
    x = t.einheit(0, 2)
    assert t.spiele(0, k)
    assert x.card in t.hand(0)
    ekko = [u for u in t.einheiten(0) if u.card is k][0]
    t.g.players[0].base.remove(ekko)
    t.g.battlefields[0].units.append(ekko)
    ekko.exhausted = False
    t.g.active = 0
    assert any(isinstance(a, Move) and a.src == 0 and a.dst == 1 for a in t.g.legal_actions())
