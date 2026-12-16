"""Fähigkeiten der Legenden.

Legenden-Texte sind zu unterschiedlich für den allgemeinen Text-Parser, deshalb
sind die meistgespielten hier direkt programmiert. Jede Legende kann sich in
Ereignisse der Engine einklinken (Hooks). Nicht umgesetzte Legenden spielen
ohne Fähigkeit.

Umgesetzt (vereinfacht): Master Yi (Wuju Bladesman), Kennen, Sett, Rek'Sai,
Azir, Nasus, Vex, Fiora, Irelia, Draven, Diana, Riven, Lillia, LeBlanc,
Kha'Zix, Rengar, Kai'Sa, Viktor, Ornn, Mordekaiser, Volibear, Lux, Leona,
Jinx, Ahri, Lucian.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .engine import Game, Unit

IMPLEMENTED = {
    "Master Yi - Wuju Bladesman", "Kennen - Heart of the Tempest", "Sett - The Boss", "Rek'Sai - Void Burrower",
    "Azir - Emperor of the Sands", "Nasus - Curator of the Sands", "Vex - Gloomist", "Fiora - Grand Duelist",
    "Irelia - Blade Dancer", "Draven - Glorious Executioner", "Diana - Scorn of the Moon", "Riven - The Exile",
    "Lillia - Bashful Bloom", "LeBlanc - Deceiver", "Kha'Zix - Voidreaver", "Rengar - Pridestalker",
    "Kai'Sa - Daughter of the Void", "Viktor - Herald of the Arcane", "Ornn - Fire Below the Mountain",
    "Mordekaiser - Iron Revenant", "Volibear - Relentless Storm", "Lux - Lady of Luminosity",
    "Leona - Radiant Dawn", "Jinx - Loose Cannon", "Ahri - Nine-Tailed Fox", "Lucian - Purifier",
}


def key(name: str) -> str:
    return name.lower().replace("'", "").replace(",", " -")


_IMPL = {key(n) for n in IMPLEMENTED}


class Legend:
    """Zustand und Hooks der Legende eines Spielers."""

    def __init__(self, game: "Game", p: int):
        self.g, self.p = game, p
        name = game.players[p].deck.legend.name
        self.name = name
        self.k = key(name)
        self.active = self.k in _IMPL
        self.ready = True
        self.empowered = False
        self.discount_used = False

    def is_(self, champ: str) -> bool:
        return self.active and self.k.startswith(champ.lower().replace("'", ""))

    def exhaust(self) -> bool:
        if self.ready:
            self.ready = False
            return True
        return False

    # ----- Zugbeginn -----
    def on_turn_start(self) -> None:
        self.ready = True
        self.discount_used = False
        ps = self.g.players[self.p]
        if self.is_("jinx") and len(ps.hand) <= 1:
            self.g._draw(self.p)

    # ----- Kosten -----
    def cost_discount(self, card, kind: str) -> int:
        """1 Ressource Rabatt (Kai'Sa: Zauber, Ornn: Ausrüstung, Mordekaiser: Einheiten/Ausrüstung)."""
        if not self.ready or self.discount_used:
            return 0
        if self.is_("kaisa") and kind == "spell":
            return 1
        if self.is_("ornn") and kind == "gear":
            return 1
        if self.is_("mordekaiser") and kind in ("unit", "gear") and any(
                "Unit" in c.card_type or "Gear" in c.card_type for c in self.g.players[self.p].trash):
            return 1
        return 0

    def consume_discount(self) -> None:
        self.discount_used = True
        self.ready = False

    # ----- Karten gespielt -----
    def on_card_played(self, card, unit: "Unit | None", from_champion_zone: bool) -> None:
        g, p = self.g, self.p
        if self.is_("kennen") and from_champion_zone:
            self.empowered = True
        if self.is_("nasus") and card.energy >= 7 and self.exhaust():
            g._fx_ready_runes(p, {"n": 2}, None, None)
        if self.is_("lux") and "Spell" in card.card_type and card.energy + card.power >= 5:
            g._draw(p)
        if unit is not None:
            if self.is_("volibear") and g.might(unit) >= 5 and self.exhaust():
                g._channel(p, 1, exhausted=True)
            if self.is_("fiora") and g.might(unit) >= 5 and self.exhaust():
                g._channel(p, 1, exhausted=True)
            if self.is_("rengar"):
                best = g._best_friendly(p, None)
                if best:
                    best.temp += 1
            if self.is_("riven") and g.location(unit) >= 0:
                unit.exhausted = False

    def on_friendly_chosen(self, u: "Unit") -> None:
        g = self.g
        if self.is_("irelia") and u.exhausted and self.ready:
            plan = g._payment_plan(self.p, 0, 1, ())
            if plan:
                g._pay(self.p, plan)
                self.ready = False
                u.exhausted = False

    def on_stun(self) -> None:
        if self.is_("leona"):
            self.g._fx_buff(self.p, {}, None, None)

    # ----- Erobern / Halten / Kampf -----
    def on_conquer(self, i: int) -> None:
        g, p = self.g, self.p
        if self.is_("sett"):
            self.ready = True
        if self.is_("reksai") and self.exhaust():
            g._draw(p)
        if self.is_("irelia") and not self.ready:
            plan = g._payment_plan(p, 1, 0, ())
            if plan:
                g._pay(p, plan)
                self.ready = True
        if self.is_("leblanc"):
            self._leblanc(i)

    def on_hold(self, i: int) -> None:
        g, p = self.g, self.p
        if self.is_("vex") and self.exhaust():
            g._draw(p)
        if self.is_("leblanc"):
            self._leblanc(i)

    def _leblanc(self, i: int) -> None:
        g, p = self.g, self.p
        ps = g.players[p]
        mine = g.battlefields[i].units_of(p)
        if mine and ps.hand and self.exhaust():
            g._fx_discard(p, {"n": 1}, None, None)
            m = max(g.might(u) for u in mine)
            g._fx_tokens(p, {"count": 1, "might": m, "ready": True, "temporary": True}, None, None)
            tok = ps.base.pop()
            g.battlefields[i].units.append(tok)

    def on_win_combat(self, i: int) -> None:
        g, p = self.g, self.p
        if self.is_("draven"):
            g._draw(p)
        if self.is_("khazix") and self.exhaust():
            g._fx_buff(p, {}, None, None)

    def on_showdown_start(self, i: int, attacker: int) -> None:
        g, p = self.g, self.p
        bf = g.battlefields[i]
        if self.is_("diana") and self.exhaust():
            g._fx_ready_runes(p, {"n": 1}, None, None)
        if self.is_("ahri") and p != attacker and bf.controller == p:
            for u in bf.units_of(attacker):
                u.temp -= min(1, max(0, g.might(u) - 1))
        if self.is_("kennen") and p == attacker and self.empowered and self.ready and bf.units_of(p):
            self.empowered = False
            self.ready = False
            max(bf.units_of(p), key=lambda u: g.might(u)).temp_attack += 2

    def save_from_death(self, u: "Unit") -> bool:
        """Sett: gebuffte Einheit stirbt nicht, sondern geht erschöpft zur Basis."""
        g = self.g
        if self.is_("sett") and u.buff and self.ready:
            plan = g._payment_plan(self.p, 0, 1, ())
            if plan:
                g._pay(self.p, plan)
                self.ready = False
                u.buff = 0
                u.damage = 0
                g._remove_from_board(u)
                g.players[self.p].base.append(u)
                u.exhausted = True
                return True
        return False

    # ----- Kampfwerte -----
    def combat_bonus(self, u: "Unit", attacking: bool, alone: bool) -> int:
        if self.is_("master yi - wuju bladesman") and not attacking and alone:
            return 2
        if self.is_("lucian") and attacking and u.gear:
            return len(u.gear)
        return 0

    # ----- Aktivierte Fähigkeiten in der Hauptphase -----
    def can_activate(self) -> bool:
        g, p = self.g, self.p
        if not self.ready:
            return False
        if self.is_("lillia"):
            temps = sum(1 for u in g.all_units(p) if u.temporary)
            return g._payment_plan(p, max(0, 4 - temps), 0, ()) is not None
        if self.is_("viktor") or (self.is_("azir") and g.players[p].gear_played):
            return g._payment_plan(p, 1, 0, ()) is not None
        return False

    def activated(self) -> bool:
        """Nutzt eine aktivierbare Fähigkeit, wenn möglich. True, wenn etwas passiert ist."""
        g, p = self.g, self.p
        if not self.ready:
            return False
        if self.is_("lillia"):
            temps = sum(1 for u in g.all_units(p) if u.temporary)
            cost = max(0, 4 - temps)
            plan = g._payment_plan(p, cost, 0, ())
            if plan:
                g._pay(p, plan)
                self.ready = False
                g._fx_tokens(p, {"count": 1, "might": 3, "ready": True, "temporary": True}, None, None)
                return True
        if self.is_("viktor") or (self.is_("azir") and g.players[p].gear_played):
            plan = g._payment_plan(p, 1, 0, ())
            if plan:
                g._pay(p, plan)
                self.ready = False
                g._fx_tokens(p, {"count": 1, "might": 2 if self.is_("azir") else 1, "ready": False,
                                 "sand": self.is_("azir")}, None, None)
                return True
        return False
