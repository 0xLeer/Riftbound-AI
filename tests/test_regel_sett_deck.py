"""Regel-Fixes aus dem Prüfset des Sett-Decks (#87): neue Lücken L38 bis L40 und L4 (Valley of Idols).

L38 (478.4 mit dem Beispiel Fiora, Victorious; 708, 710): MIGHTY gilt, solange die Might 5 oder mehr ist. "While I'm
     MIGHTY, I have GANKING" wirkte in den legalen Zügen erst, nachdem irgendwo die Might berechnet worden war
     (zwischengespeicherter Status), ebenso "Friendly units here have GANKING" an Ausrüstung. Der Test zu DEFLECT
     sichert nur "Kill a unit." ab: Dort berechnet der Might-Filter der Zielwahl die Might vorher. Ohne diesen Filter
     (Schaden, Stun) liest DEFLECT noch den Zwischenspeicher (Rest von L38, `reports/regel-luecken.md`).
L39 (822.1.d, Errata Rengar - Trophy Hunter): "I can [Ambush] to a battlefield where there are enemy units, even if
     you don't have units there." AMBUSH galt im Showdown nur an Schlachtfeldern mit eigenen Einheiten.
L40 (830.1.b, 830.1.b.1): DEPLOY-Ausrüstung darf an jedes Schlachtfeld gespielt werden; der Spieler wählt es. Vorher
     bot die Engine nur eine Option an und wählte das Schlachtfeld selbst.
L4  (Valley of Idols): "When a player plays a unit here, they may pay 1 to BUFF it." war ohne Wirkung.
"""
from gold.harness import Tisch, dummy, karte, zauber
from pruefset.tisch import Tisch as PruefTisch
from riftbound import battlefields
from riftbound.bots import GreedyBot
from riftbound.cards import Card
from riftbound.engine import Move, PlayCard, Rune


def _tisch(feld: str | None = None) -> Tisch:
    t = Tisch()
    for bf in t.g.battlefields:
        bf.card = None
    if feld:
        t.g.battlefields[0].card = karte(feld)
    return t


def _kann_bewegen(t: Tisch, u, von: int, nach: int) -> bool:
    t.g.active = u.owner
    return any(isinstance(a, Move) and u.uid in a.unit_ids and a.src == von and a.dst == nach
               for a in t.g.legal_actions())


def _einzige(t: Tisch, p: int, name: str):
    us = [u for u in t.einheiten(p) if u.card.name == name]
    assert len(us) == 1, us
    return us[0]


# ---------- L38: MIGHTY-Schlüsselwörter ----------

def test_l38_mighty_ganking_gilt_sofort():
    t = _tisch()
    f = t.einheit(0, karte("Fiora - Victorious"), ort=0)
    t.kontrolle(0, 0)
    assert not _kann_bewegen(t, f, 0, 1), "GANKING ohne MIGHTY"
    f.buff = 1                                   # 4 + 1 = 5: MIGHTY (708)
    assert _kann_bewegen(t, f, 0, 1), "kein GANKING, obwohl MIGHTY"
    f.buff = 0                                   # wieder 4: nicht mehr MIGHTY (710)
    assert not _kann_bewegen(t, f, 0, 1), "GANKING bleibt nach dem Ende von MIGHTY"


def test_l38_ganking_aus_ausruestung_hier():
    """Auch "Friendly units here have GANKING." (Portable Portal) las die Engine aus einem Zwischenspeicher (aura_kw),
    den erst Game.might() füllt: Die Einheit am Ort der Ausrüstung bekam keinen GANKING-Zug."""
    t = _tisch()
    aura = Card(id="test-aura", name="Aura hier", set_id="test", card_type="Gear", domains=("Body",), energy=1,
                power=0, might=0, text="Friendly units here have GANKING.", rarity=None)
    t.ausruestung(0, aura, ort=0)
    u = t.einheit(0, 3, ort=0)
    dort = t.einheit(0, 3, ort=1)
    t.kontrolle(0, 0)
    t.kontrolle(1, 0)
    assert _kann_bewegen(t, u, 0, 1), "Einheit am Ort der Ausrüstung hat kein GANKING"
    assert not _kann_bewegen(t, dort, 1, 0), "Einheit an einem anderen Schlachtfeld hat GANKING"


def test_l38_mighty_deflect_gilt_sofort():
    t = _tisch()
    f = t.einheit(0, karte("Fiora - Victorious"), ort=0)
    f.buff = 1
    t.g.players[1].runes = []
    t.spiele(1, zauber("Kill a unit.", energie=0))
    assert t.auf_dem_feld(f), "DEFLECT als MIGHTY fehlt"


# ---------- L39: AMBUSH an ein Schlachtfeld mit Gegnern ----------

def test_l39_rengar_ambush_an_schlachtfeld_nur_mit_gegnern():
    t = _tisch()
    t.einheit(1, 2, ort=0)
    t.kontrolle(0, 1)
    r = karte("Rengar - Trophy Hunter")
    t.hand(0).append(r)
    opts = t.g.showdown_options(0, 0)
    assert any(isinstance(a, PlayCard) and a.card is r and a.dest == 0 for a in opts)


def test_l39_rengar_ambush_im_ablauf_des_showdowns():
    """Ablauf statt nur der Optionen: Spieler 1 zieht an ein leeres, freies Schlachtfeld (Showdown ohne Kampf).
    Spieler 0 hat dort keine Einheiten und spielt Rengar - Trophy Hunter per AMBUSH dorthin (822.1.d)."""
    t = _tisch()
    r = karte("Rengar - Trophy Hunter")
    t.hand(0).append(r)

    class _Rengar(GreedyBot):
        def showdown(self, game, p, i, options):
            for a in options:
                if isinstance(a, PlayCard) and a.card is r and a.dest == i:
                    return a
            return None

    class _Passt(GreedyBot):
        def showdown(self, game, p, i, options):
            return None

    t.g.bots = [_Rengar(), _Passt()]
    t.bewege(1, [t.einheit(1, 2)], 0)
    assert r not in t.hand(0), "Rengar im Showdown nicht an das Schlachtfeld mit Gegnern gespielt"
    assert t.ort(_einzige(t, 0, "Rengar - Trophy Hunter")) == 0


def test_l39_normales_ambush_braucht_eigene_einheiten():
    t = _tisch()
    t.einheit(1, 2, ort=0)
    n = karte("Nidalee - Cat Form")
    t.hand(0).append(n)
    assert not any(isinstance(a, PlayCard) and a.card is n for a in t.g.showdown_options(0, 0))


# ---------- L40: DEPLOY-Schlachtfeld wählt der Spieler ----------

def test_l40_deploy_bietet_jedes_schlachtfeld_an():
    t = _tisch()
    t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    a = karte("Pillaged Armory")
    t.hand(0).append(a)
    t.g.active = 0
    ziele = sorted(x.dest for x in t.g.legal_actions() if isinstance(x, PlayCard) and x.card is a)
    assert ziele == [0, 1], ziele


def test_l40_deploy_auch_an_ein_schlachtfeld_des_gegners():
    """830.1.b.1: "including enemy occupied and open battlefields"."""
    t = _tisch()
    t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    t.einheit(1, 2, ort=1)
    t.kontrolle(1, 1)
    a = karte("Pillaged Armory")
    t.hand(0).append(a)
    t.g.active = 0
    ziele = sorted(x.dest for x in t.g.legal_actions() if isinstance(x, PlayCard) and x.card is a)
    assert ziele == [0, 1], ziele


def test_l40_deploy_ziel_wird_eingehalten():
    t = _tisch()
    t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    t.spiele(0, karte("Pillaged Armory"), ziel=1)        # offenes Schlachtfeld ohne eigene Einheiten (830.1.b.1)
    gear = [x for x in t.ausruestungen(0) if x.card.name == "Pillaged Armory"]
    assert gear and gear[0].loc == 1


# ---------- L4: Valley of Idols ----------

def test_l4_valley_of_idols_bufft_gegen_1_energie():
    t = _tisch("Valley of Idols")
    t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    bereit, alle = t.bereite_runen(0), t.runen(0)
    t.spiele(0, dummy(2, "Neu", energie=1), ziel=0)
    neu = _einzige(t, 0, "Neu")
    assert neu.buff == 1
    assert t.bereite_runen(0) == bereit - 2 and t.runen(0) == alle   # 1 für die Einheit, 1 Energie für den Buff


def test_l4_valley_of_idols_ohne_energie_kein_buff():
    t = _tisch("Valley of Idols")
    t.g.players[0].runes = [Rune("Fury")]                 # reicht nur für die Einheit selbst
    t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    t.spiele(0, dummy(2, "Neu", energie=1), ziel=0)
    assert _einzige(t, 0, "Neu").buff == 0


def test_l4_valley_of_idols_bufft_token_hier():
    """350.2: Token werden gespielt; "play a 1 Might Recruit unit token here" an Valley of Idols ist "plays a unit
    here"."""
    t = _tisch("Valley of Idols")
    t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    bereit = t.bereite_runen(0)
    t.spiele(0, dummy(2, "Rufer", energie=1, text="When you play me, play a 1 Might Recruit unit token here."), ziel=0)
    token = [u for u in t.einheiten(0) if u.token]
    assert len(token) == 1 and token[0].buff == 1, [(u.card.name, u.buff) for u in token]
    assert _einzige(t, 0, "Rufer").buff == 1
    assert t.bereite_runen(0) == bereit - 3            # 1 für den Rufer, je 1 Energie für zwei Buffs


def test_l4_valley_of_idols_zahlt_der_spielende_spieler():
    """"When a player plays a unit here, they may pay": es entscheidet und zahlt, wer die Einheit spielt (190.6.c)."""
    t = _tisch("Valley of Idols")
    t.einheit(1, 2, ort=0)
    t.kontrolle(0, 1)
    bereit0, bereit1 = t.bereite_runen(0), t.bereite_runen(1)
    t.g.active = 1
    t.spiele(1, dummy(2, "Neu", energie=1), ziel=0)
    assert _einzige(t, 1, "Neu").buff == 1
    assert t.bereite_runen(1) == bereit1 - 2 and t.bereite_runen(0) == bereit0


def test_l4_valley_erst_nach_der_ausspiel_bedingung():
    """Volibear: "When you play a MIGHTY unit" prüft die Might beim Ausspielen. Der Buff von Valley of Idols ist eine
    eigene ausgelöste Fähigkeit und kommt danach: eine 4er-Einheit wurde nicht als MIGHTY gespielt (708, 709)."""
    t = PruefTisch()
    t.schlachtfeld(0, "Valley of Idols")
    lg = t.legende(0, "Volibear - Relentless Storm")
    t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    t.spiele(0, dummy(4, "Vierer", energie=1), ziel=0)
    assert _einzige(t, 0, "Vierer").buff == 1, "Valley hat nicht gebufft"
    assert lg.ready, "Volibear hat für eine 4er-Einheit ausgelöst"
    # Kontrolle: eine 5er-Einheit löst Volibear aus
    t2 = PruefTisch()
    lg2 = t2.legende(0, "Volibear - Relentless Storm")
    t2.spiele(0, dummy(5, "Fuenfer", energie=1))
    assert not lg2.ready, "Volibear löst im Testaufbau nicht aus"


def test_l4_valley_of_idols_nur_hier():
    t = _tisch("Valley of Idols")
    bereit = t.bereite_runen(0)
    t.spiele(0, dummy(2, "Neu", energie=1))               # in die Basis
    assert _einzige(t, 0, "Neu").buff == 0 and t.bereite_runen(0) == bereit - 1


def test_l4_valley_of_idols_zahlt_nicht_fuer_eine_gebuffte_einheit():
    """427.1.b.1: Eine Einheit mit Buff bekommt keinen zweiten; für sie zahlt der Spieler nichts."""
    t = _tisch("Valley of Idols")
    u = t.einheit(0, 2, ort=0)
    u.buff = 1
    bereit = t.bereite_runen(0)
    battlefields.on_unit_played(t.g, 0, u, 0)
    assert u.buff == 1 and t.bereite_runen(0) == bereit, "für eine schon gebuffte Einheit bezahlt"


def test_l4_valley_of_idols_zahlt_nicht_fuer_eine_einheit_die_weg_ist():
    """Ist die gespielte Einheit beim Auflösen nicht mehr im Spiel (hier zurück auf der Hand), gibt es nichts zu buffen;
    der Spieler zahlt nichts."""
    t = _tisch("Valley of Idols")
    t.einheit(0, 2, ort=0)
    t.kontrolle(0, 0)
    bereit = t.bereite_runen(0)
    k = dummy(2, "Zurueck", energie=1, text="When you play me, return me to my owner's hand.")
    t.spiele(0, k, ziel=0)
    assert k in t.hand(0), "Testaufbau: die Einheit ist nicht zurück auf der Hand"
    assert t.bereite_runen(0) == bereit - 1, "für eine Einheit bezahlt, die nicht mehr im Spiel ist"
