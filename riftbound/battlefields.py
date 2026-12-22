"""Fähigkeiten der Schlachtfelder (L4, #75; Core Rules 170.8–170.10, 190.6).

Schlachtfelder haben passive, ausgelöste und aktivierbare Fähigkeiten (170.8–170.10). Ihr Kontrolleur
kontrolliert sie; "you" meint den Kontrolleur, ohne Kontrolleur entfallen solche Anweisungen (190.6.a, d).
Nennt eine Fähigkeit selbst den Spieler ("a player", "each player"), entscheidet dieser (190.6.c).

Umgesetzt sind die häufigsten Schlachtfelder der Turnierlisten (Stand 19.12.2026: 23 Namen; jede Liste bringt
drei Schlachtfelder mit, eines wird je Partie zufällig gewählt, 487.5). Alle übrigen Schlachtfelder bleiben ohne Wirkung; die Liste steht
in reports/regel-luecken.md (L4). Wie Legenden (legends.py) sind sie von Hand nach dem Kartentext
umgesetzt, nicht über den Parser.

"May"-Entscheidungen trifft eine einfache, feste Faustregel (siehe jeweilige Funktion).
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .engine import Game

# Kartentexte (Auszug) zur Nachvollziehbarkeit
TEXTE = {
    "Abandoned Hall": "When a player plays a spell, they may give a unit they control here +1 Might this turn.",
    "Bandle Scouts' Academy": "When you hide a card here, play a Gold gear token exhausted.",
    "Forbidding Waste": "While a unit here is defending alone, it has -2 Might.",
    "Frozen Fortress": "At the start of each player's Beginning Phase, deal 1 to each unit here.",
    "Minefield": "When you conquer here, put the top 2 cards of your Main Deck into your trash.",
    "Amateur Recital": "When you hold here, you may move a unit at a battlefield to its base.",
    "Monastery of Hirana": "When you conquer here, you may spend a buff to draw 1.",
    "Forgotten Monument": "Players can't score here until their third turn.",
    "Grove of the God-Willow": "When you hold here, draw 1.",
    "Rockfall Path": "Units can't be played here.",
    "Ornn's Forge": "While you control this battlefield, the first friendly non-token gear played each turn costs 1 less.",
    "Seat of Power": "When you conquer here, draw 1 for each other battlefield you or allies control.",
    "Targon's Peak": "When you conquer here, ready 2 runes at the end of this turn.",
    "Sunken Temple": "When you conquer here with one or more MIGHTY units, you may pay 1 to draw 1.",
    "Zaun Warrens": "When you conquer here, discard 1, then draw 1.",
    "Sigil of the Storm": "When you conquer here, recycle one of your runes.",
    "Ruined Monastery": "When you conquer here, you may discard 1 and channel 1 rune exhausted.",
    "Startipped Peak": "When you hold here, you may channel 1 rune exhausted.",
    "Trifarian War Camp": "Units here have +1 Might.",
    "Windswept Hillock": "Units here have GANKING.",
    "Vilemaw's Lair": "Units can't move from here to base.",
    "Fortified Position": "When you defend here, choose a unit. It gains SHIELD 2 this combat.",
    "Valley of Idols": "When a player plays a unit here, they may pay 1 to BUFF it.",
}
UMGESETZT = frozenset(TEXTE)


def name(g: "Game", i: int) -> str | None:
    c = g.battlefields[i].card
    return c.name if c is not None else None


def _hier(g: "Game", n: str) -> list[int]:
    return [i for i in range(len(g.battlefields)) if name(g, i) == n]


# ---------- Zugbeginn ----------

def beginning_phase(g: "Game") -> None:
    """Frozen Fortress: zu Beginn jeder Beginning Phase 1 Schaden an jede Einheit dort (vor dem Werten)."""
    for i in _hier(g, "Frozen Fortress"):
        for u in list(g.battlefields[i].units):
            u.damage += 1
        g._check_deaths()


def on_hold(g: "Game", p: int, i: int) -> None:
    n = name(g, i)
    if n == "Grove of the God-Willow":
        g._draw(p)
    elif n == "Startipped Peak":
        g._channel(p, 1, exhausted=True)          # "may": immer
    elif n == "Amateur Recital":
        # "may move a unit at a battlefield to its base": stärkste gegnerische Einheit an einem Schlachtfeld
        feinde = [u for bf in g.battlefields for u in bf.units_of(1 - p) if not u.has("untargetable")]
        if feinde:
            u = max(feinde, key=lambda u: (g.might(u), u.value))
            g._remove_from_board(u)
            g.players[u.owner].base.append(u)
            g._check_deaths()                     # Kontrolle des verlassenen Schlachtfelds bereinigen


def on_conquer(g: "Game", p: int, i: int) -> None:
    n = name(g, i)
    ps = g.players[p]
    if n == "Minefield":
        for _ in range(min(2, len(ps.library))):
            ps.trash.append(ps.library.pop())
    elif n == "Seat of Power":
        andere = sum(1 for j, bf in enumerate(g.battlefields) if j != i and bf.controller == p)
        g._draw(p, andere) if andere else None
    elif n == "Targon's Peak":
        ps.ready_at_end += 2
    elif n == "Sunken Temple":
        if any(g.might(u) >= 5 for u in g.battlefields[i].units_of(p)):
            plan = g._payment_plan(p, 1, 0, ())
            if plan is not None:                  # "may pay 1 to draw 1": immer, wenn bezahlbar
                g._pay(p, plan)
                g._draw(p)
    elif n == "Zaun Warrens":
        g._fx_discard(p, {"n": 1}, None, None)
        g._draw(p)
    elif n == "Sigil of the Storm":
        if ps.runes:                              # Pflicht: eine Rune recyceln, bevorzugt eine erschöpfte
            r = next((r for r in ps.runes if r.exhausted), ps.runes[0])
            ps.runes.remove(r)
            ps.rune_deck.append(r.domain)
    elif n == "Ruined Monastery":
        if len(ps.hand) >= 2 and ps.rune_deck:    # "may": wenn danach noch eine Karte auf der Hand bleibt
            g._fx_discard(p, {"n": 1}, None, None)
            g._channel(p, 1, exhausted=True)
    elif n == "Monastery of Hirana":
        # "may spend a buff to draw 1": immer, wenn ein Buff da ist (schwächste gebuffte Einheit)
        gebufft = [u for u in g.all_units(p) if u.buff]
        if gebufft:
            min(gebufft, key=lambda u: u.value).buff = 0
            g._draw(p)


# ---------- passiv ----------

def darf_werten(g: "Game", p: int, i: int) -> bool:
    """Forgotten Monument: kein Punkt dort vor dem dritten eigenen Zug."""
    return not (name(g, i) == "Forgotten Monument" and g.players[p].turns < 3)


def kampf_bonus(g: "Game", u, attacking: bool) -> int:
    """Forbidding Waste: ein allein verteidigender Verteidiger hat -2 Might."""
    if attacking:
        return 0
    loc = g.location(u)
    if loc < 0 or name(g, loc) != "Forbidding Waste":
        return 0
    allein = len(g.battlefields[loc].units_of(u.owner)) == 1
    return -min(2, g.might(u)) if allein else 0


def might_bonus(g: "Game", u, loc: int) -> int:
    """Trifarian War Camp: Einheiten dort haben +1 Might."""
    return int(loc >= 0 and name(g, loc) == "Trifarian War Camp")


def ganking(g: "Game", i: int) -> bool:
    """Windswept Hillock: Einheiten dort haben GANKING."""
    return name(g, i) == "Windswept Hillock"


def darf_zur_basis(g: "Game", i: int) -> bool:
    """Vilemaw's Lair: Einheiten können sich von dort nicht zur Basis bewegen."""
    return name(g, i) != "Vilemaw's Lair"


def on_defend(g: "Game", defender: int, i: int):
    """Fortified Position: der Verteidiger gibt einer Einheit dort SHIELD 2 für diesen Kampf (stärkste).
    Gibt die Einheit zurück, damit die Engine das Schild nach dem Kampf wieder abzieht."""
    if name(g, i) == "Fortified Position":
        dfn = g.battlefields[i].units_of(defender)
        if dfn:
            u = max(dfn, key=lambda u: (g.might(u), u.value))
            u.temp_kw = {**u.temp_kw, "SHIELD": u.temp_kw.get("SHIELD", 0) + 2}
            return u
    return None


def schild_weg(u) -> None:
    """Ende des Kampfs (468.7.c): das SHIELD 2 von Fortified Position läuft ab."""
    rest = u.temp_kw.get("SHIELD", 0) - 2
    u.temp_kw = {k: v for k, v in u.temp_kw.items() if k != "SHIELD"}
    if rest > 0:
        u.temp_kw["SHIELD"] = rest


def end_of_turn(g: "Game", p: int) -> None:
    """Targon's Peak: am Ende des Zugs 2 Runen bereit machen."""
    ps = g.players[p]
    n, ps.ready_at_end = ps.ready_at_end, 0
    for r in [r for r in ps.runes if r.exhausted][:n]:
        r.exhausted = False


def darf_einheit_spielen(g: "Game", i: int) -> bool:
    """Rockfall Path: Einheiten können dort nicht gespielt werden."""
    return name(g, i) != "Rockfall Path"


def gear_rabatt(g: "Game", p: int) -> int:
    """Ornn's Forge: die erste eigene Nicht-Token-Ausrüstung je Zug kostet 1 weniger (nur Kontrolleur)."""
    if g.players[p].gear_played:
        return 0
    return int(any(g.battlefields[i].controller == p for i in _hier(g, "Ornn's Forge")))


# ---------- weitere Auslöser ----------

def on_spell(g: "Game", p: int) -> None:
    """Abandoned Hall: wer einen Zauber spielt, darf einer eigenen Einheit dort +1 Might geben."""
    for i in _hier(g, "Abandoned Hall"):
        mine = g.battlefields[i].units_of(p)
        if mine:
            max(mine, key=lambda u: (g.might(u), u.value)).temp += 1


def on_unit_played(g: "Game", p: int, u, i: int) -> None:
    """Valley of Idols: wer dort eine Einheit spielt (auch ein Token, 350.2), darf 1 Energie zahlen, um sie zu buffen
    (427.1.b: nur wenn sie noch keinen Buff hat); "they" ist der spielende Spieler (190.6.c). Faustregel für "may":
    zahlen, wenn die Einheit noch im Spiel und ungebufft ist und 1 Energie bezahlbar ist."""
    if name(g, i) != "Valley of Idols" or u.buff or u not in g.all_units(p):
        return
    plan = g._payment_plan(p, 1, 0, ())
    if plan is not None:
        g._pay(p, plan)
        u.buff = 1


def on_hide(g: "Game", p: int, i: int) -> None:
    """Bandle Scouts' Academy: wer dort verdeckt legt, spielt ein Gold-Token erschöpft."""
    if name(g, i) == "Bandle Scouts' Academy":
        from .engine import GearInst, gold_card
        g.players[p].gear.append(GearInst(gold_card(), exhausted=True))
