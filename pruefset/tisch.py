"""Spieltisch für das Prüfset der Top-Decks (#87).

Baut auf dem Gold-Tisch auf (`gold/harness.py`, unverändert): frisches Spiel, Spieler 0 am Zug, leere Hände,
nummerierte Füllkarten im Deck, 18 bereite Runen je Spieler (3 je Domäne), keine Bots. Zusätzlich:

* Schlachtfelder sind ohne Fähigkeit, bis ein Test eins setzt (`schlachtfeld`), damit keine fremde
  Schlachtfeld-Fähigkeit das Ergebnis verfälscht.
* `legende` aktiviert die Legende eines Spielers (Gold-Tische haben keine).
* `oben` legt Karten oben auf ein Deck (die erste ist die oberste).
* `karte_mit` baut Vanille-Karten mit Power-Kosten (`dummy` setzt Power immer auf 0).

Prüfset-Tests prüfen das Verhalten laut Kartentext und Core Rules (`docs/regeln/`), nicht die Implementierung.
"""
from __future__ import annotations

import dataclasses

from gold.harness import DOMAENEN, Tisch as GoldTisch, dummy, karte, zauber  # noqa: F401
from riftbound.cards import Card
from riftbound.engine import Move, PlayCard, Rune  # noqa: F401
from riftbound.legends import Legend

__all__ = ["DOMAENEN", "Tisch", "dummy", "karte", "karte_mit", "zauber", "Move", "PlayCard", "Rune"]


def karte_mit(might: int, name: str, energie: int = 1, macht: int = 0, typ: str = "Unit",
              domaene: str = "Order") -> Card:
    """Vanille-Karte ohne Text mit Energie- und Power-Kosten (für Kostengrenzen wie "Power cost no more than")."""
    return Card(id=f"pruef-{name}", name=name, set_id="pruef", card_type=typ, domains=(domaene,), energy=energie,
                power=macht, might=might, text="", rarity=None)


class Tisch(GoldTisch):
    def __init__(self, seed: int = 1, bots: bool = False, zug: int = 3):
        super().__init__(seed=seed, bots=bots, zug=zug)
        for bf in self.g.battlefields:
            bf.card = None

    # ---------- Aufbau ----------
    def legende(self, p: int, name: str) -> Legend:
        """Legende `name` für Spieler p ins Spiel bringen (bereit). Ist sie in der Engine nicht umgesetzt,
        hat sie keine Wirkung, und der Test schlägt fehl."""
        g = self.g
        ps = g.players[p]
        ps.deck = dataclasses.replace(ps.deck, legend=karte(name))
        g.legends[p] = Legend(g, p)
        return g.legends[p]

    def schlachtfeld(self, i: int, name: str) -> None:
        self.g.battlefields[i].card = karte(name)

    def oben(self, p: int, karten: list) -> None:
        """Karten oben aufs Deck legen; karten[0] ist danach die oberste (gezogen wird vom Listenende)."""
        self.g.players[p].library.extend(reversed(karten))

    def neue(self, p: int, name: str) -> list:
        """Einheiten von Spieler p mit diesem Kartennamen (z. B. die gerade gespielte)."""
        return [u for u in self.g.all_units(p) if u.card.name == name]

    # ---------- Ablesen ----------
    def zuege(self, p: int | None = None) -> list:
        """Legale Aktionen von Spieler p (Standard: der aktive Spieler); der aktive Spieler bleibt danach gleich."""
        vorher = self.g.active
        if p is not None:
            self.g.active = p
        try:
            return self.g.legal_actions()
        finally:
            self.g.active = vorher

    def kann_bewegen(self, u, von: int, nach: int) -> bool:
        return any(isinstance(a, Move) and u.uid in a.unit_ids and a.src == von and a.dst == nach
                   for a in self.zuege(u.owner))

    def showdown_optionen(self, p: int, bf: int) -> list:
        return self.g.showdown_options(p, bf)

    def bietet(self, optionen: list, name: str, ziel: int | None = None) -> bool:
        """Ist das Ausspielen der Karte `name` (optional an Schlachtfeld `ziel`) unter den Optionen?"""
        return any(isinstance(a, PlayCard) and a.card.name == name and (ziel is None or a.dest == ziel)
                   for a in optionen)
