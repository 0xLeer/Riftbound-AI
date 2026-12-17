"""Spieltisch für die Gold-Tests (#50).

Ein Tisch ist ein frisches Spiel mit kontrolliertem Zustand: Spieler 0 ist am Zug, beide Hände
sind leer, die Bibliotheken bestehen aus nummerierten Füllkarten (so lässt sich Ziehen zählen),
jeder Spieler hat 18 bereite Runen (3 je Domäne). Legenden-Fähigkeiten sind aus. Es gibt keine Bots,
außer ein Test verlangt sie.
Gold-Tests prüfen das Verhalten laut Kartentext, nicht die Implementierung.
"""
from __future__ import annotations

from functools import lru_cache

from riftbound.bots import GreedyBot
from riftbound.cards import Card, load_cards
from riftbound.decks import auto_deck, legends
from riftbound.engine import Activate, Empower, Game, GearInst, Move, PlayCard, Rune, Unit

DOMAENEN = ("Fury", "Calm", "Mind", "Body", "Chaos", "Order")


@lru_cache(maxsize=None)
def _karten() -> dict:
    return {c.name: c for c in load_cards().values()}


@lru_cache(maxsize=None)
def _decks():
    cards = load_cards()
    return [d for d in (auto_deck(cards, leg) for leg in legends(cards)) if d][:2]


def karte(name: str) -> Card:
    """Echte Karte nach exaktem Namen."""
    return _karten()[name]


def zauber(text: str, energie: int = 0, macht: int = 0, name: str | None = None, domaene: str = "Fury") -> Card:
    """Hilfszauber für Gegenaktionen (nur Texte, die der Parser sicher versteht)."""
    name = name or f"Zauber: {text[:30]}"
    return Card(id=f"gold-{name}", name=name, set_id="gold", card_type="Spell", domains=(domaene,), energy=energie,
                power=macht, might=0, text=text, rarity=None)


def dummy(might: int = 2, name: str | None = None, energie: int = 1, typ: str = "Unit", text: str = "",
          tags: tuple = ()) -> Card:
    """Vanille-Karte ohne Text (Gegner, Ziele, Füllmaterial)."""
    name = name or f"Dummy {might}"
    return Card(id=f"gold-{name}", name=name, set_id="gold", card_type=typ, domains=("Fury",), energy=energie,
                power=0, might=might, text=text, rarity=None, tags=tags)


class Tisch:
    def __init__(self, seed: int = 1, bots: bool = False, zug: int = 3):
        d = _decks()
        self.g = g = Game(d[0], d[1], seed=seed)
        g.first, g.active, g.turn = 0, 0, zug
        for p, ps in enumerate(g.players):
            ps.hand = []
            ps.library = [dummy(1, f"Füller {p}-{i}") for i in range(30)]
            ps.runes = [Rune(dom) for dom in DOMAENEN for _ in range(3)]
            ps.trash = []
            ps.champion_zone = []
            ps.points = 0
        for lg in g.legends:          # Legenden-Fähigkeiten aus: Gold-Tests prüfen nur die Karte
            lg.active = False
        if bots:
            g.bots = [GreedyBot(), GreedyBot()]

    # ---------- Aufbau ----------
    def einheit(self, p: int, k: Card | int = 2, ort: int = -1, bereit: bool = True, token: bool = False) -> Unit:
        card = dummy(k) if isinstance(k, int) else k
        u = Unit(card, p, exhausted=not bereit, token=token)
        (self.g.players[p].base if ort < 0 else self.g.battlefields[ort].units).append(u)
        return u

    def ausruestung(self, p: int, k: Card, ort: int = -1, an: Unit | None = None) -> GearInst:
        gi = GearInst(k, loc=ort)
        if an is not None:
            an.gear.append(gi)
        else:
            self.g.players[p].gear.append(gi)
        return gi

    def kontrolle(self, bf: int, p: int | None) -> None:
        self.g.battlefields[bf].controller = p

    # ---------- Aktionen ----------
    def spiele(self, p: int, k: Card, ziel: int = -1, accelerate: bool = False) -> bool:
        self.g.players[p].hand.append(k)
        return self.g.play_card(p, PlayCard(k, dest=ziel, accelerate=accelerate))

    def bewege(self, p: int, units: list[Unit], ziel: int) -> None:
        self.g.active = p
        src = self.g.location(units[0])
        self.g.apply(Move(tuple(u.uid for u in units), src, ziel))

    def aktiviere(self, p: int, quelle, index: int = 0) -> bool:
        return self.g.activate(p, Activate(quelle.uid, index))

    def empowere(self, p: int, u: Unit) -> None:
        self.g.active = p
        self.g.apply(Empower(u.uid))

    def zugbeginn(self, p: int) -> None:
        """Beginning Phase von Spieler p (Werten, Halten-Auslöser, Kanalisieren, Ziehen)."""
        self.g.active = p
        self.g.start_turn()

    def zugende(self) -> None:
        """Ending Phase des aktiven Spielers."""
        self.g.end_turn()

    def naechster_zug(self) -> None:
        """Zug beenden; der andere Spieler beginnt seinen Zug (Beginning Phase inkl. Werten)."""
        self.g.end_turn()
        self.g.start_turn()

    # ---------- Ablesen ----------
    def hand(self, p: int) -> list[Card]:
        return self.g.players[p].hand

    def ablage(self, p: int) -> list[Card]:
        return self.g.players[p].trash

    def punkte(self, p: int) -> int:
        return self.g.players[p].points

    def bereite_runen(self, p: int) -> int:
        return sum(not r.exhausted for r in self.g.players[p].runes)

    def runen(self, p: int) -> int:
        return len(self.g.players[p].runes)

    def auf_dem_feld(self, u: Unit) -> bool:
        return u in self.g.all_units(u.owner)

    def ort(self, u: Unit) -> int | None:
        """-1 Basis, sonst Schlachtfeld; None, wenn nicht mehr im Spiel."""
        if u in self.g.players[u.owner].base:
            return -1
        loc = self.g.location(u)
        return loc if loc >= 0 else None

    def might(self, u: Unit) -> int:
        return self.g.might(u)

    def einheiten(self, p: int) -> list[Unit]:
        return self.g.all_units(p)

    def ausruestungen(self, p: int) -> list:
        return self.g.all_gear(p)
