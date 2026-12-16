"""Regel-Engine für Riftbound (1 gegen 1), Version 0.2.

Grundregeln (offizielle Core Rules / Gameplay Guide):
  * 4 Startkarten, Mulligan bis zu 2; zwei Schlachtfelder
  * Awaken -> Beginning (temporäre Karten sterben, Halten-Punkte) -> Channel
    (2 Runen, zweiter Spieler im ersten Zug 3) -> Draw -> Action -> End
  * Runen: erschöpfen = 1 Energie, recyceln = 1 Power der Rune-Domäne
  * Erobern/Halten je 1 Punkt, 8 Punkte gewinnen, Final-Point-Regel, Burn Out

Neu in 0.2 – Effekt-System (siehe effects.py):
  * Zauber (normal / ACTION / REACTION), Ausrüstung (EQUIP: Might-Bonus und
    Keywords gehen auf die Einheit über), Token, temporäre Karten
  * Auslöser: Ausspielen, Angriff, Erobern, Halten, Bewegen, Tod (DEATHKNELL),
    eigener Zauber, gewonnener Kampf
  * Showdowns: Angreifer und Verteidiger spielen abwechselnd Zauber
    (ACTION/REACTION) und AMBUSH-Einheiten, bis beide passen
  * Konter (Defy, Hush, ...) gegen gegnerische Zauber, auch im fremden Zug
  * Stun, Buffs, +/- Might für diesen Zug, TANK/BACKLINE, LEGION-Rabatt,
    Vex-Stun, Aura (+Might für andere Einheiten), Zusatzzug

Noch vereinfacht: Fähigkeiten der Legenden, HIDDEN, XP/Level, Empower,
Kopier-/Tausch-Effekte und viele Sonderfälle (siehe Abdeckung pro Karte).
"""
from __future__ import annotations

import copy
import itertools
import random
from dataclasses import dataclass, field

from .cards import Card
from .decks import Deck
from .effects import script_for
from .legends import Legend

WIN_POINTS = 8
OPENING_HAND = 4
MAX_TURNS = 80
MAX_SHOWDOWN_STEPS = 8

_uid = itertools.count()
SAND_SOLDIER = "Sand Soldier"
_token_cache: dict = {}


def token_card(might: int, temporary: bool, name: str | None = None, tag: str | None = None) -> Card:
    key = (might, temporary, name, tag)
    if key not in _token_cache:
        _token_cache[key] = Card(id=f"token-{might}{'t' if temporary else ''}{tag or ''}",
                                 name=name or (f"{tag} {might}" if tag else f"Token {might}"),
                                 set_id="token", card_type="Token Unit", domains=(), energy=0, power=0,
                                 might=might, text="TEMPORARY" if temporary else "", rarity=None,
                                 tags=(tag,) if tag else ())
    return _token_cache[key]


def is_unit_card(c: Card) -> bool:
    return c.card_type in ("Unit", "Champion Unit", "Signature Unit", "Token Unit")


def is_spell(c: Card) -> bool:
    return "Spell" in c.card_type


def is_gear(c: Card) -> bool:
    return "Gear" in c.card_type


_gold_card = None


def gold_card() -> Card:
    global _gold_card
    if _gold_card is None:
        _gold_card = Card(id="token-gold", name="Gold", set_id="token", card_type="Token Gear", domains=(),
                          energy=0, power=0, might=0, text="REACTION\nKill this, exhaust: ADD R", rarity=None)
    return _gold_card


@dataclass(eq=False)
class GearInst:
    """Ausrüstung im Spiel (eigener Zustand: erschöpft oder bereit)."""
    card: Card
    exhausted: bool = False
    loc: int = -1                 # DEPLOY: Schlachtfeld, auf dem sie liegt (-1 = Basis)
    uid: int = field(default_factory=lambda: next(_uid))

    @property
    def might(self) -> int:
        return self.card.might

    @property
    def keywords(self) -> dict:
        return self.card.keywords

    @property
    def name(self) -> str:
        return self.card.name

    @property
    def script(self):
        return script_for(self.card)


@dataclass(eq=False)
class Unit:
    card: Card
    owner: int
    exhausted: bool = True
    damage: int = 0
    buff: int = 0
    temp: int = 0                 # +/- Might bis Zugende
    temp_attack: int = 0          # z. B. "ASSAULT 3 this turn"
    temp_kw: dict = field(default_factory=dict)   # Keywords bis Zugende ("give a unit SHIELD 3 this turn")
    aura_kw: dict = field(default_factory=dict)   # Keywords von DEPLOY-Ausrüstung am Ort (von Game.might() gesetzt)
    paid_extra: bool = False      # optionale Zusatzkosten beim Ausspielen bezahlt
    stunned: bool = False
    cant_move: bool = False
    token: bool = False
    temporary: bool = False
    empowered: int = 0
    temp_empower: int = 0          # nur bis Zugende Empowered (Tornado Warrior)
    prevent: int = 0               # verhinderter Schaden bis Zugende (Ki Barrier, Counter Strike)
    mighty: bool = False           # wird von Game.might() mitgeführt (5+ Might)
    gear: list = field(default_factory=list)       # GearInst
    uid: int = field(default_factory=lambda: next(_uid))

    @property
    def script(self):
        return script_for(self.card)

    def kw(self, name: str) -> int:
        v = self.card.keywords.get(name, 0)
        for g in self.gear:
            v = max(v, g.keywords.get(name, 0))
        if self.mighty and name in self.script.static.get("mighty_kw", ()):
            v = max(v, 1)
        ek = self.script.static.get("empowered_kw")
        if ek and self.empowered >= ek["times"] and name in ek["kws"]:
            v = max(v, ek["kws"][name])
        for extra in (self.temp_kw, self.aura_kw):
            if name in extra:
                v += extra[name] if name in ("SHIELD", "ASSAULT") else 0
                v = max(v, 1)
        return v

    def has(self, flag: str) -> bool:
        return bool(self.script.static.get(flag)) or any(g.script.static.get(flag) for g in self.gear)

    @property
    def value(self) -> float:
        if self.token:
            return 1.0
        return 1.0 + self.card.energy + 1.5 * self.card.power + 0.5 * len(self.gear)

    def __repr__(self) -> str:
        return f"{self.card.name}[{self.card.might}{'*' if self.exhausted else ''}]"


@dataclass
class Rune:
    domain: str
    exhausted: bool = False


@dataclass
class Battlefield:
    card: Card | None
    controller: int | None = None
    units: list[Unit] = field(default_factory=list)
    hidden: dict = field(default_factory=dict)      # Spieler -> verdeckte Karte (HIDDEN)
    hidden_turn: dict = field(default_factory=dict) # Spieler -> Zug, in dem sie gelegt wurde

    def units_of(self, p: int) -> list[Unit]:
        return [u for u in self.units if u.owner == p]


@dataclass
class PlayerState:
    deck: Deck
    library: list[Card]
    rune_deck: list[str]
    hand: list[Card] = field(default_factory=list)
    runes: list[Rune] = field(default_factory=list)
    base: list[Unit] = field(default_factory=list)
    gear: list[Card] = field(default_factory=list)     # nicht angelegte Ausrüstung
    trash: list[Card] = field(default_factory=list)
    champion_zone: list[Card] = field(default_factory=list)
    points: int = 0
    cards_played: int = 0
    gear_played: bool = False
    played_to_bf: bool = False   # in diesem Zug eine Einheit/Ausrüstung auf ein Schlachtfeld gespielt
    extra_turns: int = 0
    enter_ready_turn: bool = False   # "Units you play this turn enter ready" (Bushwhack, Confront)
    conquered_turn: int = 0          # in diesem Zug eroberte Schlachtfelder (Bloodscent Swarm)


# ---------- Aktionen ----------

@dataclass(frozen=True)
class PlayCard:
    card: Card
    from_champion_zone: bool = False
    accelerate: bool = False
    dest: int = -1                  # -1 Basis, sonst Schlachtfeld (nur Einheiten)
    from_hidden: bool = False       # verdeckt an Schlachtfeld `dest` gelegt, jetzt aufgedeckt


@dataclass(frozen=True)
class Hide:
    card: Card
    bf: int


@dataclass(frozen=True)
class Move:
    unit_ids: tuple[int, ...]
    src: int
    dst: int


@dataclass(frozen=True)
class Pass:
    pass


@dataclass(frozen=True)
class UseLegend:
    pass


@dataclass(frozen=True)
class Activate:
    source_uid: int          # Ausrüstung (GearInst) oder Einheit
    index: int               # welche Fähigkeit


@dataclass(frozen=True)
class Empower:
    unit_uid: int


PlayUnit = PlayCard  # Rückwärtskompatibilität
Action = PlayCard | Move | Pass | UseLegend | Activate | Empower | Hide

# Effekte, die nur im Kampf etwas bringen
COMBAT_EFFECTS = {"prevent", "decree", "base_might", "double_might", "temp_kw", "pump", "shrink", "shrink_all", "stun", "pump_all",
                  "save", "pump_shrink", "fight", "swap_might",
                  "bounce", "bounce_both", "kill", "damage", "displace", "pump_self",
                  "might_damage", "might_damage_all", "banish", "tuck"}
REMOVAL = {"kill", "bounce", "damage", "displace", "fight", "bounce_both", "damage_all",
           "might_damage", "might_damage_all", "banish", "tuck"}


class Game:
    def __init__(self, deck_a: Deck, deck_b: Deck, seed: int | None = None, log: bool = False):
        self.rng = random.Random(seed)
        self.players = [self._setup_player(deck_a), self._setup_player(deck_b)]
        self.battlefields = [Battlefield(deck_a.battlefield), Battlefield(deck_b.battlefield)]
        self.first = self.rng.randrange(2)
        self.active = self.first
        self.turn = 0
        self.winner: int | None = None
        self.scored_this_turn: set[int] = set()
        self.logging = log
        self.history: list[str] = []
        self.bots: list = [None, None]
        self.stats = {"spells": 0, "countered": 0, "showdown_spells": 0, "legend": 0}
        self.legends = [Legend(self, 0), Legend(self, 1)]

    # ---------- Kopieren (für vorausschauende Bots) ----------

    def clone(self) -> "Game":
        """Schnelle, unabhängige Kopie des Spielstands (Karten selbst sind unveränderlich)."""
        g = Game.__new__(Game)
        g.rng = random.Random()
        g.rng.setstate(self.rng.getstate())

        def cu(u: Unit) -> Unit:
            n = copy.copy(u)
            n.gear = [copy.copy(g) for g in u.gear]
            return n

        g.players = []
        for ps in self.players:
            n = copy.copy(ps)
            n.library, n.rune_deck, n.hand = list(ps.library), list(ps.rune_deck), list(ps.hand)
            n.runes = [Rune(r.domain, r.exhausted) for r in ps.runes]
            n.base = [cu(u) for u in ps.base]
            n.gear = [copy.copy(g) for g in ps.gear]
            n.trash, n.champion_zone = list(ps.trash), list(ps.champion_zone)
            g.players.append(n)
        g.battlefields = [Battlefield(bf.card, bf.controller, [cu(u) for u in bf.units], dict(bf.hidden),
                                      dict(bf.hidden_turn))
                          for bf in self.battlefields]
        g.first, g.active, g.turn, g.winner = self.first, self.active, self.turn, self.winner
        g.scored_this_turn = set(self.scored_this_turn)
        g.decree = getattr(self, "decree", False)
        g.logging, g.history, g.bots = False, [], [None, None]
        g.stats = dict(self.stats)
        g.legends = []
        for lg in self.legends:
            n = copy.copy(lg)
            n.g = g
            g.legends.append(n)
        return g

    def determinize(self, viewer: int, rng: random.Random) -> None:
        """Verdeckte Informationen neu mischen: Hand des Gegners und beide Decks sind unbekannt."""
        o = self.players[1 - viewer]
        pool = o.hand + o.library
        rng.shuffle(pool)
        o.hand, o.library = pool[:len(o.hand)], pool[len(o.hand):]
        rng.shuffle(self.players[viewer].library)
        self.rng = random.Random(rng.random())

    # ---------- Aufbau ----------

    def _setup_player(self, deck: Deck) -> PlayerState:
        library = list(deck.main)
        self.rng.shuffle(library)
        runes = list(deck.runes)
        self.rng.shuffle(runes)
        ps = PlayerState(deck=deck, library=library, rune_deck=runes, champion_zone=[deck.champion])
        ps.hand = [library.pop() for _ in range(min(OPENING_HAND, len(library)))]
        return ps

    def mulligan(self, p: int, cards: list[Card]) -> None:
        ps = self.players[p]
        cards = [c for c in cards[:2] if c in ps.hand]
        for c in cards:
            ps.hand.remove(c)
        for _ in cards:
            if ps.library:
                ps.hand.append(ps.library.pop())
        ps.library = list(cards) + ps.library

    def log(self, msg: str, p: int | None = None) -> None:
        if self.logging:
            self.history.append(f"T{self.turn} P{self.active if p is None else p}: {msg}")

    # ---------- Hilfen ----------

    def all_units(self, p: int) -> list[Unit]:
        units = list(self.players[p].base)
        for bf in self.battlefields:
            units += bf.units_of(p)
        return units

    def all_gear(self, p: int) -> list:
        gs = list(self.players[p].gear)
        for u in self.all_units(p):
            gs += u.gear
        return gs

    def _remove_gear(self, p: int, g, trigger: bool = True, to: str = "trash") -> None:
        """Ausrüstung verlässt das Spielfeld (Ablagestapel oder Hand) und löst ihre Effekte beim
        Verlassen aus ("When this leaves the board", DEATHKNELL; Kemal-Entscheidung 16.12.2026)."""
        ps = self.players[p]
        if g in ps.gear:
            ps.gear.remove(g)
        for u in self.all_units(p):
            if g in u.gear:
                u.gear.remove(g)
        if g.card is not gold_card():
            (ps.hand if to == "hand" else ps.trash).append(g.card)
        effs = g.script.on("death") if trigger else []
        if effs and self.winner is None:
            prev, self._src_gear = self._src_gear, g
            self._resolve(p, effs, source=g.card, combat_bf=g.loc if g.loc >= 0 else None)
            self._src_gear = prev

    def location(self, u: Unit) -> int:
        for i, bf in enumerate(self.battlefields):
            if u in bf.units:
                return i
        return -1

    def find_unit(self, uid: int) -> tuple[Unit, int]:
        for p in (0, 1):
            for u in self.players[p].base:
                if u.uid == uid:
                    return u, -1
        for i, bf in enumerate(self.battlefields):
            for u in bf.units:
                if u.uid == uid:
                    return u, i
        raise KeyError(uid)

    def might(self, u: Unit) -> int:
        loc = self.location(u)
        aura = {}
        if loc >= 0:
            for g in self.players[u.owner].gear:
                if g.loc == loc and g.script.static.get("here_kw"):
                    aura = {**aura, **g.script.static["here_kw"]}
        tribe_m = 0
        if loc >= 0:
            for v in self.battlefields[loc].units:
                if v is not u and v.owner == u.owner and v.script.static.get("unit_here_kw"):
                    aura = {**aura, **v.script.static["unit_here_kw"]}
        for v in self.all_units(u.owner):
            if v.script.static.get("all_kw"):
                aura = {**aura, **v.script.static["all_kw"]}
        for g in self.players[u.owner].gear:
            if g.script.static.get("all_kw"):
                aura = {**aura, **g.script.static["all_kw"]}
        for v in self.all_units(u.owner):      # Stammes-Effekte: "Your Mechs have ..." (inkl. der Quelle selbst)
            st = v.script.static
            for tag, kws in st.get("tribe_kw", ()):
                if tag in u.card.tags or (tag == "__token__" and u.token):
                    aura = {**aura, **kws}
            for tag, n in st.get("tribe_might", ()):
                if tag in u.card.tags or (tag == "__token__" and u.token):
                    tribe_m += n
        if aura != u.aura_kw:
            u.aura_kw = aura
        m = u.card.might + u.buff + u.temp + tribe_m + sum(g.might for g in u.gear)
        emp = u.script.static.get("empower")
        if emp and u.empowered:
            m += emp["bonus"] * u.empowered
        for v in self.all_units(u.owner):
            if v is not u and v.script.static.get("aura"):
                m += v.script.static["aura"]
        for cond, n in u.script.static.get("cond_might", ()):
            m += n * self._cond_might(u, cond)
        if loc >= 0 and u.buff > 0:
            m += sum(v.script.static.get("buffed_aura", 0) for v in self.battlefields[loc].units
                     if v is not u and v.owner == u.owner)
        for src in [*self.all_units(u.owner), *self.players[u.owner].gear]:
            tm = src.script.static.get("team_might")
            if tm:   # Ephemeral Ward / Rage Amplifier
                m += tm[1] if getattr(src, "empowered", False) else tm[0]
        u.mighty = m >= 5
        return max(0, m)

    def _cond_might(self, u: Unit, cond: str) -> int:
        """Bedingte Might-Boni aus dem Kartentext (effects.COND_MIGHT): Faktor 0/1 bzw. Anzahl."""
        loc = self.location(u)
        here = self._units_at(loc)
        if cond == "at_bf":
            return int(loc >= 0)
        if cond == "other_here":
            return int(loc >= 0 and any(v is not u and v.owner == u.owner for v in here))
        if cond == "exactly_one_other":
            return int(loc >= 0 and sum(v is not u and v.owner == u.owner for v in here) == 1)
        if cond == "stunned_enemy_here":
            return int(any(e.stunned for e in here if e.owner != u.owner))
        if cond == "per_token":
            return sum(v.token for v in self.all_units(u.owner))
        if cond == "per_point":
            return self.players[u.owner].points
        if cond == "per_trash":
            return len(self.players[u.owner].trash)
        if cond == "per_gear":
            return len([g for g in self.all_gear(u.owner) if is_gear(g.card)])
        if cond == "per_exhausted_other":
            return sum(v.exhausted and v is not u for v in self.all_units(u.owner))
        if cond == "buffed":
            return int(u.buff > 0)
        if cond == "alone_bf":
            return int(loc >= 0 and not any(v is not u and v.owner == u.owner for v in here))
        if cond == "crowd2":     # Steadfast Outrider: 2+ andere eigene Einheiten/Ausrüstung am Schlachtfeld
            gear_here = sum(g.loc == loc for g in self.players[u.owner].gear) if loc >= 0 else 0
            return int(loc >= 0 and sum(v is not u and v.owner == u.owner for v in here) + gear_here >= 2)
        if cond == "per_buffed_here":
            return sum(v.buff > 0 for v in here if v.owner == u.owner) if loc >= 0 else 0
        if cond == "attacking_with_other":
            return int(self._cond_might(u, "attacking") and any(v is not u and v.owner == u.owner for v in here))
        if cond.startswith("runes"):
            return int(len(self.players[u.owner].runes) >= int(cond[5:]))
        if cond == "per_temp_here":
            return sum(v.temporary for v in here if v.owner == u.owner) if loc >= 0 else 0
        if cond == "per_name_here":
            return sum(v is not u and v.owner == u.owner and v.card.name == u.card.name for v in here) if loc >= 0 else 0
        if cond == "deploy_gear_here":
            return int(loc >= 0 and any(g.loc == loc for g in self.players[u.owner].gear))
        if cond == "attacking":
            return int(loc >= 0 and self.active == u.owner and bool(self.battlefields[loc].units_of(1 - u.owner)))
        return 0

    def _units_at(self, loc: int) -> list[Unit]:
        return self.battlefields[loc].units if loc >= 0 else []

    def _remove_from_board(self, u: Unit) -> None:
        ps = self.players[u.owner]
        if u in ps.base:
            ps.base.remove(u)
        for bf in self.battlefields:
            if u in bf.units:
                bf.units.remove(u)

    def _place(self, u: Unit, loc: int) -> None:
        (self.players[u.owner].base if loc == -1 else self.battlefields[loc].units).append(u)

    # ---------- Zugablauf ----------

    def start_turn(self) -> None:
        p = self.active
        ps = self.players[p]
        self.turn += 1
        self.scored_this_turn = set()
        self.decree = False
        ps.cards_played = 0
        ps.gear_played = False
        ps.played_to_bf = False
        ps.enter_ready_turn = False
        ps.conquered_turn = 0
        self.legends[p].on_turn_start()
        for r in ps.runes:
            r.exhausted = False
        for u in self.all_units(p):
            u.exhausted = False
        for g in self.all_gear(p):
            g.exhausted = False
        # temporäre Einheiten und Ausrüstung sterben vor dem Werten
        for u in [u for u in self.all_units(p) if u.temporary]:
            self._kill(u)
        for g in [g for g in self.all_gear(p) if g.script.static.get("temporary")]:
            self._remove_gear(p, g)
        for i, bf in enumerate(self.battlefields):
            if bf.controller == p and bf.units_of(p) and self.winner is None:
                self._score(p, i, "hält")
                for u in list(bf.units_of(p)):
                    self._trigger(u, "hold", loc=i)
                self._gear_trigger(p, "hold", i)
                for g in [g for g in self.players[1 - p].gear if g.loc == i]:
                    self._remove_gear(1 - p, g)       # DEPLOY: "When an opponent holds here, kill this."
                self.legends[p].on_hold(i)
        if self.winner is not None:
            return
        n = 3 if (p != self.first and self.turn == 2) else 2
        self._channel(p, n, exhausted=False)
        self._draw(p)

    def end_turn(self) -> None:
        # Fenster am Ende des Zugs: der nicht aktive Spieler darf übrige Ressourcen
        # für Reaktionen nutzen (z. B. Karten ziehen) – seine Runen werden ohnehin bald bereit.
        o = 1 - self.active
        bot = self.bots[o] if self.bots else None
        if bot is not None and hasattr(bot, "end_of_turn") and self.winner is None:
            for _ in range(3):
                choice = bot.end_of_turn(self, o, self.end_of_turn_options(o))
                if choice is None or not self.play_card(o, choice, combat_bf=None):
                    break
        for p in (0, 1):
            self.players[p].enter_ready_turn = False   # "this turn" endet auch für den Gegner am Zugende
            for u in self.all_units(p):
                u.damage = u.temp = u.temp_attack = 0
                u.temp_kw = {}
                u.prevent = 0
                if u.temp_empower:
                    u.empowered, u.temp_empower = max(0, u.empowered - u.temp_empower), 0
                u.stunned = u.cant_move = False
        ps = self.players[self.active]
        if ps.extra_turns > 0:
            ps.extra_turns -= 1
        else:
            self.active = 1 - self.active
        if self.turn >= MAX_TURNS and self.winner is None:
            self.winner = -1

    def _channel(self, p: int, n: int, exhausted: bool) -> None:
        ps = self.players[p]
        for _ in range(n):
            if ps.rune_deck:
                ps.runes.append(Rune(ps.rune_deck.pop(0), exhausted=exhausted))

    def _draw(self, p: int, n: int = 1) -> None:
        ps = self.players[p]
        for _ in range(n):
            if not ps.library:
                ps.library = ps.trash
                ps.trash = []
                self.rng.shuffle(ps.library)
                self._gain_points(1 - p, 1)
                self.log("Burn Out")
                if not ps.library:
                    return
            ps.hand.append(ps.library.pop())

    # ---------- Punkte ----------

    def _gain_points(self, p: int, n: int) -> None:
        if any(v.script.static.get("no_opp_score") and self.location(v) >= 0 for v in self.all_units(1 - p)):
            return                                   # Tianna Crownguard
        self.players[p].points += n
        if self.players[p].points >= WIN_POINTS and self.winner is None:
            self.winner = p

    def _score(self, p: int, bf_index: int, how: str) -> None:
        if bf_index in self.scored_this_turn and p == self.active:
            return
        ps = self.players[p]
        if how == "erobert":
            ps.conquered_turn += 1
        if how == "erobert" and ps.points == WIN_POINTS - 1:
            if self.scored_this_turn | {bf_index} != set(range(len(self.battlefields))):
                self.scored_this_turn.add(bf_index)
                self._draw(p)
                return
        if p == self.active:
            self.scored_this_turn.add(bf_index)
        self._gain_points(p, 1)
        self.log(f"{how} BF{bf_index} -> {ps.points} Punkte")

    # ---------- Bezahlen ----------

    def _payment_plan(self, p: int, energy: int, power: int, domains: tuple[str, ...]):
        energy, power = max(0, energy), max(0, power)
        used = []
        # zuerst bereite Ressourcen-Ausrüstung (Seal of Focus, Energy Conduit, Gold ...)
        for g in self.all_gear(p):
            if g.exhausted or not (power or energy):
                continue
            for ab in g.script.abilities:
                if ab.get("energy") or ab.get("power"):
                    continue
                if ab.get("add_power") and power:
                    power -= min(power, ab["add_power"])
                    used.append((g, ab))
                    break
                if ab.get("add_energy") and energy:
                    energy -= min(energy, ab["add_energy"])
                    used.append((g, ab))
                    break
        plan = self._rune_plan(p, energy, power, domains)
        if plan is None:
            return None
        return plan[0], plan[1], used

    def _rune_plan(self, p: int, energy: int, power: int, domains: tuple[str, ...]):
        runes = self.players[p].runes
        ready = [r for r in runes if not r.exhausted]
        if len(ready) < energy:
            return None
        matching = [r for r in runes if (r.domain in domains or not domains)]
        if len(matching) < power:
            return None
        ready_sorted = sorted(ready, key=lambda r: r.domain in domains)
        to_exhaust = ready_sorted[:energy]
        ex_ids = {id(r) for r in to_exhaust}
        matching_sorted = sorted(matching, key=lambda r: not (r.exhausted or id(r) in ex_ids))
        to_recycle = matching_sorted[:power]
        recycled_ready = [r for r in to_recycle if not r.exhausted and id(r) not in ex_ids]
        if len(ready) - len(recycled_ready) < energy:
            return None
        return to_exhaust, to_recycle

    def _pay(self, p: int, plan) -> None:
        to_exhaust, to_recycle = plan[0], plan[1]
        ps = self.players[p]
        for g, ab in (plan[2] if len(plan) > 2 else []):
            g.exhausted = True
            if ab.get("kill_self"):
                self._remove_gear(p, g)
        for r in to_exhaust:
            r.exhausted = True
        for r in to_recycle:
            if r in ps.runes:
                ps.runes.remove(r)
                ps.rune_deck.append(r.domain)

    def cost(self, p: int, card: Card, accelerate: bool = False) -> tuple[int, int]:
        e, pw = card.energy, card.power
        kind = "unit" if is_unit_card(card) else "gear" if is_gear(card) else "spell"
        d = self.legends[p].cost_discount(card, kind)
        if d:
            if pw > 0:
                pw -= d
            else:
                e -= d
        disc = script_for(card).static.get("legion_discount")
        if disc and self.players[p].cards_played > 0:
            e -= disc
        for cond, n, k in script_for(card).static.get("self_discount", ()):
            if cond == "opp_near_win" and self.players[1 - p].points >= WIN_POINTS - k:
                e -= n
            elif cond == "own_empowered" and any(u.empowered for u in self.all_units(p)):
                e -= n
            elif cond == "played_to_bf" and self.players[p].played_to_bf:
                e -= n
            elif cond == "per_card_played":
                e = max(1, e - n * self.players[p].cards_played)
            elif cond == "per_conquered":
                e -= n * self.players[p].conquered_turn
            elif cond == "per_exhausted":
                e -= n * sum(u.exhausted for u in self.all_units(p))
            elif cond == "per_gear":
                e -= n * len([g for g in self.all_gear(p) if is_gear(g.card)])
            elif cond == "per_trash":
                e -= n * len(self.players[p].trash)
            elif cond == "per_name_trash":
                e -= n * sum(c.name == card.name for c in self.players[p].trash)
            elif cond.startswith("ctrl_tag:") and any(cond[9:] in v.card.tags for v in self.all_units(p)):
                e -= n
            elif cond == "per_mighty":
                e -= n * sum(self.might(u) >= 5 for u in self.all_units(p))
            elif cond == "highest_might":
                e -= max((self.might(u) for u in self.all_units(p)), default=0)
        if self.players[p].cards_played == 1:      # Astral Heron: zweite Karte des Zugs billiger
            for u in self.all_units(p):
                nd = u.script.static.get("next_card_discount")
                if nd and self.location(u) >= 0:
                    e, pw = e - nd["energy"], max(0, pw - nd["power"])
                    break
        for u in self.all_units(p):            # Herald of Scales: "Your Dragons' Energy costs are reduced by 2"
            td = u.script.static.get("tribe_discount")
            if td and td[0] in card.tags and e > 1:
                e = max(1, e - td[1])
        if script_for(card).static.get("buff_free") and any(u.buff for u in self.all_units(p)):
            e, pw = 0, 0
        if accelerate:
            e, pw = e + 1, pw + 1
        return max(0, e), pw

    def can_pay(self, p: int, card: Card, accelerate: bool = False) -> bool:
        e, pw = self.cost(p, card, accelerate)
        return self._payment_plan(p, e, pw, card.domains) is not None

    def ready_resources(self, p: int) -> int:
        return sum(not r.exhausted for r in self.players[p].runes)

    # ---------- Legale Aktionen ----------

    def legal_actions(self) -> list[Action]:
        p = self.active
        ps = self.players[p]
        actions: list[Action] = [Pass()]
        seen = set()
        for card, from_cz in [(c, False) for c in ps.hand] + [(c, True) for c in ps.champion_zone]:
            if (card.name, from_cz) in seen:
                continue
            seen.add((card.name, from_cz))
            if is_unit_card(card):
                for acc in ([False, True] if "ACCELERATE" in card.keywords else [False]):
                    if self.can_pay(p, card, acc):
                        actions.append(PlayCard(card, from_cz, acc))
                        for i, bf in enumerate(self.battlefields):
                            if bf.controller == p and not bf.units_of(1 - p):
                                actions.append(PlayCard(card, from_cz, acc, dest=i))
                        st = script_for(card).static
                        if st.get("play_to_open") or any(v.script.static.get("play_to_open_all")
                                                         for v in self.all_units(p)):
                            for i, bf in enumerate(self.battlefields):
                                if bf.controller is None and not bf.units:
                                    actions.append(PlayCard(card, from_cz, acc, dest=i))
                        if script_for(card).static.get("play_to_enemy_bf"):
                            for i, bf in enumerate(self.battlefields):
                                if bf.units_of(1 - p):
                                    actions.append(PlayCard(card, from_cz, acc, dest=i))
            elif self.can_pay(p, card) and self._spell_has_use(p, card, combat_bf=None):
                actions.append(PlayCard(card))
        if self.legends[p].can_activate():
            actions.append(UseLegend())
        if self._payment_plan(p, 0, 1, ()) is not None:
            hidden_cards = {c.name: c for c in ps.hand if script_for(c).static.get("hidden")}
            for i, bf in enumerate(self.battlefields):
                if bf.controller == p and p not in bf.hidden:
                    for c in hidden_cards.values():
                        actions.append(Hide(c, i))
        for i, bf in enumerate(self.battlefields):
            c = bf.hidden.get(p)
            if c is not None and bf.hidden_turn.get(p) != self.turn and \
                    self._payment_plan(p, 0, c.power, c.domains) is not None:
                if is_unit_card(c) or (is_gear(c) and bf.units_of(p)) or \
                        (is_spell(c) and self._spell_has_use(p, c, combat_bf=None)):
                    actions.append(PlayCard(c, dest=i, from_hidden=True))
        actions += self.ability_actions(p, combat_bf=None)
        for u in self.all_units(p):
            emp = u.script.static.get("empower")
            if emp and u.empowered < emp["max"] and self._empower_payable(p, u, emp):
                actions.append(Empower(u.uid))
        ready_base = [u for u in ps.base if not u.exhausted and not u.cant_move]
        for i, bf in enumerate(self.battlefields):
            if ready_base:
                actions.append(Move(tuple(u.uid for u in ready_base), -1, i))
                if len(ready_base) > 1:
                    for u in ready_base:
                        actions.append(Move((u.uid,), -1, i))
            mine = [u for u in bf.units_of(p) if not u.exhausted and not u.cant_move]
            if mine:
                actions.append(Move(tuple(u.uid for u in mine), i, -1))
                gankers = [u for u in mine if u.kw("GANKING")]
                for j in range(len(self.battlefields)):
                    if j != i and gankers:
                        actions.append(Move(tuple(u.uid for u in gankers), i, j))
        return actions

    def _ability_sources(self, p: int):
        for g in self.all_gear(p):
            yield g, g.script.abilities
        for u in self.all_units(p):
            if u.script.abilities:
                yield u, u.script.abilities

    def ability_actions(self, p: int, combat_bf: int | None) -> list:
        acts = []
        for src, abilities in self._ability_sources(p):
            for k, ab in enumerate(abilities):
                if not ab["effects"]:
                    continue  # reine Ressourcen-Fähigkeiten laufen über das Bezahlen
                if combat_bf is not None and ab["speed"] == "normal":
                    continue
                if ab["exhaust"] and src.exhausted:
                    continue
                if self._payment_plan(p, ab["energy"], ab["power"], ()) is None:
                    continue
                if not self._effects_have_use(p, ab["effects"], combat_bf):
                    continue
                acts.append(Activate(src.uid, k))
        return acts

    def activate(self, p: int, a: Activate, combat_bf: int | None = None) -> bool:
        src = next((s for s, _ in self._ability_sources(p) if s.uid == a.source_uid), None)
        if src is None:
            return False
        ab = src.script.abilities[a.index]
        plan = self._payment_plan(p, ab["energy"], ab["power"], ())
        if plan is None or (ab["exhaust"] and src.exhausted):
            return False
        self._pay(p, plan)
        if ab["exhaust"]:
            src.exhausted = True
        if ab["kill_self"]:
            if isinstance(src, GearInst):
                # Opfer-Fähigkeit: ihre Effekte SIND die Effekte beim Verlassen, nicht doppelt auslösen
                self._remove_gear(p, src, trigger=not ab.get("sacrifice"))
            else:
                self._kill(src)
        self.log(f"aktiviert {src.card.name}", p)
        self._resolve(p, ab["effects"], source=src.card, combat_bf=combat_bf,
                      me=src if isinstance(src, Unit) else None)
        return True

    def _effects_have_use(self, p: int, effs: list, combat_bf: int | None) -> bool:
        enemies_bf = ([u for bf in self.battlefields for u in bf.units_of(1 - p)] if combat_bf is None
                      else self.battlefields[combat_bf].units_of(1 - p))
        for kind, _ in effs:
            if kind in ("draw", "channel", "tokens", "extra_turn", "gold", "ready_runes", "loot", "opp_discard", "opp_strip",
                        "score", "regrow", "reanimate", "cheat_unit", "recast"):
                return True
            if kind in ("kill", "damage", "bounce", "displace", "fight", "bounce_both", "stun", "shrink",
                        "damage_all", "shrink_all", "might_damage", "might_damage_all", "banish", "tuck",
                        "kill_all", "damage_everyone", "blink", "kill_total", "damage_split") and enemies_bf:
                return True
            if kind in ("kill_gear", "bounce_gear", "cull_gear") and self.all_gear(1 - p):
                return True
            if kind in ("pump", "ready", "pump_all", "temp_kw", "sac_pump", "prevent", "base_might", "double_might") and combat_bf is not None:
                return True
            if kind == "decree" and combat_bf is not None and \
                    len(enemies_bf) >= max(1, len(self.battlefields[combat_bf].units_of(p))):
                return True
            if kind == "move_friendly" and combat_bf is None and self.players[p].base:
                return True
            if kind == "swap_might" and combat_bf is not None and self._swap_pair(p, combat_bf):
                return True
            if kind == "mirror" and any(self.all_units(q) for q in (0, 1)):
                return True
            if kind == "buff" and self.all_units(p):
                return True
            if kind == "burn":
                return True
            if kind == "wheel" and len(self.players[p].hand) <= 2:
                return True
            if kind == "kill_all_gear" and len(self.all_gear(1 - p)) > len(self.all_gear(p)):
                return True
        return False

    def _spell_has_use(self, p: int, card: Card, combat_bf: int | None) -> bool:
        """Zauber/Ausrüstung nur anbieten, wenn mindestens ein Effekt ein Ziel hat."""
        sc = script_for(card)
        if is_gear(card):
            return True
        effs = sc.on("resolve")
        if sc.counter is not None and not effs:
            return False  # reine Konter nur als Reaktion
        if not effs:
            return False
        enemies = self.all_units(1 - p) if combat_bf is None else self.battlefields[combat_bf].units_of(1 - p)
        enemies_bf = [u for bf in self.battlefields for u in bf.units_of(1 - p)] if combat_bf is None else enemies
        for kind, _ in effs:
            if kind in ("draw", "channel", "tokens", "extra_turn", "gold", "ready_runes", "loot", "opp_discard", "opp_strip",
                        "score", "regrow", "reanimate", "cheat_unit", "recast"):
                return True
            if kind in ("kill", "damage", "bounce", "displace", "fight", "bounce_both", "stun", "shrink",
                        "damage_all", "shrink_all", "might_damage", "might_damage_all", "banish", "tuck",
                        "kill_all", "damage_everyone", "blink", "kill_total", "damage_split") and enemies_bf:
                return True
            if kind in ("kill_gear", "bounce_gear", "cull_gear") and self.all_gear(1 - p):
                return True
            if kind in ("pump", "buff", "ready", "pump_all", "temp_kw", "sac_pump", "prevent", "base_might", "double_might") \
                    and combat_bf is not None:
                return True
            if kind == "decree" and combat_bf is not None and \
                    len(enemies) >= max(1, len(self.battlefields[combat_bf].units_of(p))):
                return True
            if kind == "move_friendly" and combat_bf is None and self.players[p].base:
                return True
            if kind == "swap_might" and combat_bf is not None and self._swap_pair(p, combat_bf):
                return True
            if kind == "mirror" and any(self.all_units(q) for q in (0, 1)):
                return True
            if kind == "buff" and self.all_units(p):
                return True
            if kind == "burn":
                return True
            if kind == "wheel" and len(self.players[p].hand) <= 2:
                return True
            if kind == "kill_all_gear" and len(self.all_gear(1 - p)) > len(self.all_gear(p)):
                return True
        return False

    # ---------- Aktionen ausführen ----------

    def apply(self, action: Action) -> None:
        p = self.active
        if isinstance(action, Pass):
            return
        if isinstance(action, PlayCard):
            self.play_card(p, action)
            return
        if isinstance(action, Move):
            self._move(p, action)
            return
        if isinstance(action, Hide):
            plan = self._payment_plan(p, 0, 1, ())
            bf = self.battlefields[action.bf]
            if plan is not None and action.card in self.players[p].hand and p not in bf.hidden:
                self._pay(p, plan)
                self.players[p].hand.remove(action.card)
                bf.hidden[p] = action.card
                bf.hidden_turn[p] = self.turn
                self.log(f"legt {action.card.name} verdeckt an BF{action.bf}", p)
            return
        if isinstance(action, Activate):
            self.activate(p, action)
            return
        if isinstance(action, Empower):
            u, _ = self.find_unit(action.unit_uid)
            emp = u.script.static["empower"]
            alt = emp.get("alt")
            if alt is None:
                plan = self._payment_plan(p, self._empower_energy(p, emp), emp["power"], ())
                if plan is None:
                    return
                self._pay(p, plan)
            elif not self._empower_payable(p, u, emp):
                return
            elif alt == "sac":       # Escaped Grayback: eine andere eigene Einheit opfern
                self._kill(min((v for v in self.all_units(p) if v is not u), key=lambda v: (v.value, self.might(v))))
            else:                    # Punching Poro: 1 Karte (bzw. einen Zauber) abwerfen
                hand = self.players[p].hand
                c = min((c for c in hand if alt == "discard" or is_spell(c)), key=lambda c: c.energy + c.power)
                hand.remove(c)
                self.players[p].trash.append(c)
            self._empower(u)
            self.log(f"empowert {u.card.name}", p)
            return
        if isinstance(action, UseLegend):
            if self.legends[p].activated():
                self.stats["legend"] += 1
            return
        raise ValueError(action)

    def play_card(self, p: int, a: PlayCard, combat_bf: int | None = None) -> bool:
        ps = self.players[p]
        card = a.card
        e, pw = self.cost(p, card, a.accelerate)
        if a.from_hidden:
            if self.battlefields[a.dest].hidden.get(p) is not card:
                return False
            e = 0
        plan = self._payment_plan(p, e, pw, card.domains)
        if plan is None:
            return False
        self._pay(p, plan)
        kind = "unit" if is_unit_card(card) else "gear" if is_gear(card) else "spell"
        if self.legends[p].cost_discount(card, kind):
            self.legends[p].consume_discount()
        if a.from_hidden:
            del self.battlefields[a.dest].hidden[p]
            self.stats["hidden"] = self.stats.get("hidden", 0) + 1
        else:
            (ps.champion_zone if a.from_champion_zone else ps.hand).remove(card)
        ps.cards_played += 1
        sc = script_for(card)
        if sc.static.get("buff_free") and e == 0 and pw == 0 and card.energy + card.power > 0:
            buffed = [u for u in self.all_units(p) if u.buff]
            if buffed:   # Call to Glory: Buff als Zusatzkosten ausgegeben
                min(buffed, key=lambda u: self.might(u)).buff = 0
        if a.dest >= 0 and not is_spell(card):
            ps.played_to_bf = True
        if is_unit_card(card):
            ready = a.accelerate or sc.static.get("enter_ready", False) or ps.enter_ready_turn or \
                any(v.script.static.get("others_enter_ready") for v in self.all_units(p)) or \
                (sc.static.get("enter_ready_if") and any(sc.static["enter_ready_if"] in v.card.tags
                                                          for v in self.all_units(p)))
            u = Unit(card, p, exhausted=not ready)
            if sc.static.get("opt_kill"):   # Zusatzkosten "kill a friendly unit or gear": Token/Gold opfern
                fodder = [v for v in self.all_units(p) if v.token and v is not u]
                gold = [g for g in self.players[p].gear if g.card is gold_card()]
                if fodder:
                    self._kill(min(fodder, key=lambda v: self.might(v)))
                    u.paid_extra = True
                elif gold:
                    self._remove_gear(p, gold[0])
                    u.paid_extra = True
            oc = sc.static.get("opt_cost")
            if oc:   # optionale Zusatzkosten: bezahlen, wenn die Runen reichen
                extra = self._payment_plan(p, oc["energy"], oc["power"], card.domains)
                if extra is not None:
                    self._pay(p, extra)
                    u.paid_extra = True
            dest = a.dest
            if dest >= 0:
                self.battlefields[dest].units.append(u)
            else:
                ps.base.append(u)
            self.log(f"spielt {card.name}" + (f" nach BF{dest}" if dest >= 0 else ""), p)
            # Vex: gegnerische Einheiten werden beim Ausspielen gestunnt
            if any(v.has("vex_stun") and self.location(v) >= 0 for v in self.all_units(1 - p)):
                u.stunned = u.cant_move = True
            self._trigger(u, "play", loc=dest)
            for g in [g for g in self.players[p].gear if g.script.static.get("kill_on_unit_play")]:
                self._remove_gear(p, g)
            for v in [v for v in self.all_units(p) if v is not u and v.script.static.get("kill_on_unit_play")]:
                self._kill(v)                      # Ephemeral Ward (Einheit): stirbt, sobald eine Einheit gespielt wird
            self.legends[p].on_card_played(card, u, a.from_champion_zone)
            if dest >= 0 and combat_bf is None:
                bf = self.battlefields[dest]
                if bf.units_of(1 - p) or bf.controller != p:
                    self._showdown(p, dest)
            return True
        if is_gear(card):
            self.log(f"spielt Ausrüstung {card.name}", p)
            target = self._best_friendly(p, a.dest if a.from_hidden and
                                         self.battlefields[a.dest].units_of(p) else None) \
                if sc.static.get("equip") else None
            gi = GearInst(card, exhausted=bool(sc.static.get("enters_exhausted")))
            if sc.static.get("deploy"):
                gi.loc = self._deploy_spot(p, a.dest if a.dest >= 0 else combat_bf)
            if target is not None:
                target.gear.append(gi)
                target.temp += sc.static.get("attach_bonus", 0)
                self.choose_friendly(target)
            else:
                ps.gear.append(gi)
            ps.gear_played = True
            if gi.loc >= 0:
                ps.played_to_bf = True
            self._src_gear = gi
            self._resolve(p, sc.on("play") + sc.on("resolve"), source=card,
                          combat_bf=combat_bf if combat_bf is not None or gi.loc < 0 else gi.loc)
            self._src_gear = None
            self.legends[p].on_card_played(card, None, False)
            return True
        # Zauber
        self.stats["spells"] += 1
        self.log(f"wirkt {card.name}" + (" (Showdown)" if combat_bf is not None else ""), p)
        if self._offer_counter(1 - p, p, card):
            ps.trash.append(card)
            return True
        for u in self.all_units(p):
            self._trigger(u, "spell_cast", loc=self.location(u))
        self._resolve(p, sc.on("resolve"), source=card, combat_bf=combat_bf)
        ps.trash.append(card)
        self.legends[p].on_card_played(card, None, False)
        return True

    def _offer_counter(self, responder: int, caster: int, spell: Card) -> bool:
        bot = self.bots[responder]
        if bot is None:
            return False
        ps = self.players[responder]
        options = []
        for c in ps.hand:
            cs = script_for(c)
            if cs.counter is None or not self.can_pay(responder, c):
                continue
            ct = cs.counter
            if "max_energy" in ct and (spell.energy > ct["max_energy"] or spell.power > ct.get("max_power", 9)):
                continue
            if "min_power" in ct and spell.power < ct["min_power"]:
                continue
            if ct.get("protect") and not (script_for(spell).on("resolve") and
                                          {k for k, _ in script_for(spell).on("resolve")} & REMOVAL):
                continue
            options.append(c)
        if not options:
            return False
        choice = bot.counter(self, responder, spell, options) if hasattr(bot, "counter") else None
        if choice is None:
            return False
        e, pw = self.cost(responder, choice)
        self._pay(responder, self._payment_plan(responder, e, pw, choice.domains))
        ps.hand.remove(choice)
        ps.trash.append(choice)
        self.stats["countered"] += 1
        self.log(f"P{responder} kontert {spell.name} mit {choice.name}")
        # Riposte & Co.: Konter mit Bonus-Effekt
        rest = [e for e in script_for(choice).on("resolve") if e[0] != "noop"]
        if rest:
            self._resolve(responder, rest, source=choice, combat_bf=None)
        return True

    def _move(self, p: int, action: Move) -> None:
        ps = self.players[p]
        units = [self.find_unit(uid)[0] for uid in action.unit_ids]
        for u in units:
            assert not u.exhausted and u.owner == p
            u.exhausted = True
            self._trigger(u, "move_from", loc=action.src)
            (ps.base if action.src == -1 else self.battlefields[action.src].units).remove(u)
        if action.dst == -1:
            ps.base.extend(units)
            return
        bf = self.battlefields[action.dst]
        bf.units.extend(units)
        self.log(f"bewegt {units} nach BF{action.dst}")
        for u in units:
            self._trigger(u, "move", loc=action.dst)
        if self.winner is not None:
            return
        if bf.units_of(1 - p) or (bf.units_of(p) and bf.controller != p):
            # Auch ein leeres, fremdes Schlachtfeld löst einen Showdown aus:
            # der Gegner darf mit Reaktionen antworten, bevor erobert wird.
            self._showdown(p, action.dst)

    # ---------- Auslöser & Effekte ----------

    def _trigger(self, u: Unit, event: str, loc: int) -> None:
        effs = u.script.on(event)
        for g in u.gear:
            effs = effs + g.script.on(event)
        if effs:
            self._resolve(u.owner, effs, source=u.card, combat_bf=loc if loc >= 0 else None, me=u)

    def _resolve(self, p: int, effects: list, source: Card, combat_bf: int | None, me: Unit | None = None) -> None:
        for kind, prm in effects:
            if self.winner is not None:
                return
            if prm.get("if_paid") and not (me is not None and me.paid_extra):
                continue
            fn = getattr(self, f"_fx_{kind}", None)
            if fn:
                fn(p, prm, combat_bf, me)
            self._check_deaths()

    def _enemy_targets(self, p: int, combat_bf: int | None, at_bf_only: bool = True) -> list[Unit]:
        if combat_bf is not None:
            us = self.battlefields[combat_bf].units_of(1 - p)
        else:
            us = [u for bf in self.battlefields for u in bf.units_of(1 - p)]
            if not at_bf_only and not us:
                us = self.players[1 - p].base
        return [u for u in us if not u.has("untargetable") and not u.kw("DEFLECT")] or \
               [u for u in us if not u.has("untargetable")]

    def _best_friendly(self, p: int, combat_bf: int | None) -> Unit | None:
        cands = self.battlefields[combat_bf].units_of(p) if combat_bf is not None else self.all_units(p)
        if not cands:
            return None
        return max(cands, key=lambda u: (not u.stunned, self.might(u), u.value))

    def _fx_draw(self, p, prm, bf, me): self._draw(p, prm["n"])
    def _fx_opp_draw(self, p, prm, bf, me): self._draw(1 - p, prm["n"])

    def _fx_loot(self, p, prm, bf, me):
        self._fx_discard(p, {"n": prm["discard"]}, bf, me)
        self._draw(p, prm["draw"])

    def _fx_discard(self, p, prm, bf, me):
        ps = self.players[p]
        for _ in range(prm["n"]):
            if ps.hand:
                c = max(ps.hand, key=lambda c: (c.energy + c.power) * -1)  # günstigste Karte abwerfen
                ps.hand.remove(c)
                ps.trash.append(c)

    def _fx_opp_discard(self, p, prm, bf, me):
        ps = self.players[1 - p]
        for _ in range(prm["n"]):
            if ps.hand:
                c = self.rng.choice(ps.hand)
                ps.hand.remove(c)
                ps.trash.append(c)

    def _fx_opp_strip(self, p, prm, bf, me):
        """Gezielt aus der gegnerischen Hand: teuerste passende Karte abwerfen bzw. recyceln."""
        ps = self.players[1 - p]
        cs = [c for c in ps.hand if not (prm.get("nonunit") and is_unit_card(c))]
        if cs:
            c = max(cs, key=lambda c: c.energy + 1.5 * c.power)
            ps.hand.remove(c)
            (ps.library.insert(0, c) if prm.get("recycle") else ps.trash.append(c))

    def _fx_pump_if_alone(self, p, prm, bf, me):
        """En Garde: zusätzlich +N, wenn die gewählte Einheit allein an ihrem Ort ist."""
        u = self._best_friendly(p, bf)
        if u is not None:
            loc = self.location(u)
            mates = self._units_at(loc) if loc >= 0 else self.players[p].base
            if sum(v.owner == p for v in mates) == 1:
                u.temp += prm["n"]

    def _fx_channel(self, p, prm, bf, me): self._channel(p, prm["n"], prm["exhausted"])

    def _fx_ready_runes(self, p, prm, bf, me):
        for r in [r for r in self.players[p].runes if r.exhausted][:prm["n"]]:
            r.exhausted = False

    def _fx_temp_kw(self, p, prm, bf, me):
        if prm["who"] == "self":
            us = [me] if me is not None else []
        elif prm["who"] == "all":
            us = self.battlefields[bf].units_of(p) if bf is not None else self.all_units(p)
        else:
            u = self._best_friendly(p, bf)
            us = [u] if u else []
            if u:
                self.choose_friendly(u)
        for u in us:   # neues dict: clone() kopiert Einheiten flach
            u.temp_kw = {**u.temp_kw, **{k: u.temp_kw.get(k, 0) + n for k, n in prm["kws"].items()}}

    def _fx_exhaust_own(self, p, prm, bf, me):
        for u in self.all_units(p):
            u.exhausted = True

    def _fx_gold(self, p, prm, bf, me):
        for _ in range(prm.get("count", 1) - 1):
            self.players[p].gear.append(GearInst(gold_card(), exhausted=True))
        if prm.get("opp"):
            self.players[1 - p].gear.append(GearInst(gold_card(), exhausted=True))
            return
        # Gold-Token: "Kill this, exhaust: ADD R" (kommt erschöpft ins Spiel)
        self.players[p].gear.append(GearInst(gold_card(), exhausted=True))

    def _fx_extra_turn(self, p, prm, bf, me): self.players[p].extra_turns += 1

    def _fx_damage(self, p, prm, bf, me):
        for _ in range(prm.get("count", 1)):
            ts = self._enemy_targets(p, bf)
            if not ts:
                return
            killable = [u for u in ts if self.might(u) - u.damage + u.prevent <= prm["n"] or self._deathtouch(p)]
            t = max(killable, key=lambda u: u.value) if killable else max(ts, key=lambda u: self.might(u))
            t.damage += prm["n"]
            self._check_deaths()

    def _fx_damage_all(self, p, prm, bf, me):
        for u in [u for b in self.battlefields for u in b.units_of(1 - p)]:
            u.damage += prm["n"]

    def _fx_kill(self, p, prm, bf, me):
        ts = [u for u in self._enemy_targets(p, bf) if self.might(u) <= prm.get("max_might", 99)]
        if ts:
            self._kill(max(ts, key=lambda u: (u.value, self.might(u))))

    def _fx_cull(self, p, prm, bf, me):
        for q in (p, 1 - p):
            us = self.all_units(q)
            if us:
                self._kill(min(us, key=lambda u: u.value))

    def _fx_bounce(self, p, prm, bf, me):
        ts = [u for u in self._enemy_targets(p, bf) if self.might(u) <= prm.get("max_might", 99)]
        if ts:
            t = max(ts, key=lambda u: (u.value, self.might(u)))
            self._remove_from_board(t)
            if not t.token:
                self.players[t.owner].hand.append(t.card)
            self.players[t.owner].trash.extend(g.card for g in t.gear)

    def _fx_bounce_both(self, p, prm, bf, me):
        self._fx_bounce(p, {}, bf, me)
        self._fx_save(p, {}, bf, me)

    def _fx_save(self, p, prm, bf, me):
        """Eigene Einheit aus dem Kampf retten (zurück auf die Hand bzw. zur Basis)."""
        cands = self.battlefields[bf].units_of(p) if bf is not None else []
        for _ in range(prm.get("count", 1)):
            if not cands:
                return
            u = max(cands, key=lambda u: u.value)
            cands.remove(u)
            self._remove_from_board(u)
            self.players[p].base.append(u)
            u.exhausted = True

    def _fx_displace(self, p, prm, bf, me):
        ts = self._enemy_targets(p, bf)
        if ts:
            t = max(ts, key=lambda u: self.might(u))
            self._remove_from_board(t)
            self.players[t.owner].base.append(t)

    def _fx_fight(self, p, prm, bf, me):
        mine = self._best_friendly(p, bf)
        ts = self._enemy_targets(p, bf)
        if mine and ts:
            t = max([u for u in ts if self.might(u) - u.damage <= self.might(mine)] or ts, key=lambda u: u.value)
            t.damage += self.might(mine)
            mine.damage += self.might(t)

    def _fx_pump(self, p, prm, bf, me):
        chosen = []
        for _ in range(prm.get("count", 1)):
            cands = [v for v in (self.battlefields[bf].units_of(p) if bf is not None else self.all_units(p))
                     if v not in chosen]
            if not cands:
                return
            u = max(cands, key=lambda u: (not u.stunned, self.might(u), u.value))
            chosen.append(u)
            self.choose_friendly(u)
            if prm.get("attack_only"):
                u.temp_attack += prm["n"]
            else:
                u.temp += prm["n"]

    def _fx_prevent(self, p, prm, bf, me):
        """Ki Barrier / Counter Strike: Schaden an der wichtigsten eigenen Einheit im Kampf verhindern."""
        u = self._best_friendly(p, bf)
        if u:
            self.choose_friendly(u)
            u.prevent += prm["n"]

    def _empower(self, u: Unit) -> None:
        """Einheit empowern und "When I become EMPOWERED" auslösen (Tail-Cloaked Matriarch, Mel)."""
        u.empowered += 1
        self._trigger(u, "empowered", loc=self.location(u))

    def _fx_repeat_play(self, p, prm, bf, me):
        """Sprite Fountain: "Repeat this gear's play effect" beim Verlassen."""
        g = self._src_gear
        if g is not None:
            self._resolve(p, [e for e in g.script.on("play") if e[0] != "repeat_play"], source=g.card, combat_bf=bf)

    def _fx_empower_self(self, p, prm, bf, me):
        """Mournful Witness: "empower me" als Auslöser-Wirkung."""
        emp = me.script.static.get("empower") if me is not None else None
        if emp and me.empowered < emp["max"]:
            self._empower(me)

    def _fx_decree(self, p, prm, bf, me):
        """Imperial Decree: bis Zugende stirbt jede Einheit, die Schaden nimmt."""
        self.decree = True

    def _fx_base_might(self, p, prm, bf, me):
        """Dragon Form: Basis-Might einer eigenen Einheit wird N (die mit dem größten Gewinn)."""
        cands = self.battlefields[bf].units_of(p) if bf is not None else self.all_units(p)
        cands = [u for u in cands if u.card.might < prm["n"]]
        if cands:
            u = min(cands, key=lambda u: u.card.might)
            self.choose_friendly(u)
            u.temp += prm["n"] - u.card.might

    def _fx_pump_self(self, p, prm, bf, me):
        if me is not None:
            me.temp += prm["n"]

    def _fx_pump_all(self, p, prm, bf, me):
        for u in self.all_units(p):
            if u is not me and (not prm.get("tag") or prm["tag"] in u.card.tags):
                u.temp += prm["n"]

    def _fx_pump_shrink(self, p, prm, bf, me):
        self._fx_pump(p, prm, bf, me)
        self._fx_shrink(p, {"n": prm["m"]}, bf, me)

    def _fx_shrink(self, p, prm, bf, me):
        ts = self._enemy_targets(p, bf)
        if ts:
            t = max(ts, key=lambda u: self.might(u))
            t.temp -= min(prm["n"], max(0, self.might(t) - 1))

    def _fx_shrink_all(self, p, prm, bf, me):
        bfs = [self.battlefields[bf]] if prm.get("here") and bf is not None else self.battlefields
        for u in [u for b in bfs for u in b.units_of(1 - p)]:
            u.temp -= min(prm["n"], max(0, self.might(u) - 1))

    def _fx_stun(self, p, prm, bf, me):
        ts = [u for u in self._enemy_targets(p, bf) if not u.stunned]
        if ts:
            t = max(ts, key=lambda u: self.might(u))
            t.stunned = True
            self.legends[p].on_stun()

    def choose_friendly(self, u: Unit) -> None:
        """Eine eigene Einheit wurde mit einem Zauber/einer Fähigkeit gewählt."""
        cp = u.script.static.get("chosen_pump")
        if cp:
            u.temp += cp
        self.legends[u.owner].on_friendly_chosen(u)

    def _fx_buff(self, p, prm, bf, me):
        for _ in range(prm.get("count", 1)):
            cands = [u for u in self.all_units(p) if u.buff == 0 and u is not me]
            if not cands:
                return
            u = max(cands, key=lambda u: self.might(u))
            u.buff = 1
            self.choose_friendly(u)

    def _fx_ready(self, p, prm, bf, me):
        if prm.get("self"):
            if me is not None:
                me.exhausted = False
            return
        cands = [u for u in self.all_units(p) if u.exhausted and u is not me]
        if prm.get("all"):
            for u in cands:
                u.exhausted = False
        elif cands:
            u = max(cands, key=lambda u: self.might(u))
            u.exhausted = False
            self.choose_friendly(u)

    def _fx_tokens(self, p, prm, bf, me):
        loc = -1
        if prm.get("here"):
            loc = bf if bf is not None else (self.location(me) if me is not None else -1)
        count = prm["count"]
        if prm.get("per") == "equipment":
            count = len([g for g in self.all_gear(p) if is_gear(g.card)])
        name = SAND_SOLDIER if prm.get("sand") else None
        made = []
        for _ in range(count):
            ready = prm.get("ready") or any(v.script.static.get("tokens_ready") for v in self.all_units(p))
            t = Unit(token_card(prm["might"], prm.get("temporary", False), name, prm.get("tag")), p,
                     exhausted=not ready, token=True, temporary=prm.get("temporary", False))
            self._place(t, loc)
            made.append(t)
            if name and self.legends[p].is_("azir"):
                self._weaponmaster(t)
        self._last_tokens = made

    def _fx_ready_tokens(self, p, prm, bf, me):
        """Arise!: "Then ready two of them." """
        for t in getattr(self, "_last_tokens", [])[:prm["n"]]:
            t.exhausted = False

    # ----- Tausch- und Kopiereffekte (#7) -----

    def _swap_pair(self, p: int, i: int):
        """Switcheroo: schwächste eigene und stärkste gegnerische Einheit am Schlachtfeld, wenn sich der Tausch lohnt."""
        bf = self.battlefields[i]
        mine, theirs = bf.units_of(p), bf.units_of(1 - p)
        if not mine or not theirs:
            return None
        u = min(mine, key=lambda u: self.might(u))
        t = max(theirs, key=lambda t: self.might(t))
        return (u, t) if self.might(t) > self.might(u) else None

    def _fx_swap_might(self, p, prm, bf, me):
        """Switcheroo: "Swap the Mights of two units at the same battlefield this turn." """
        for i in ([bf] if bf is not None else range(len(self.battlefields))):
            pair = self._swap_pair(p, i)
            if pair:
                u, t = pair
                d = self.might(t) - self.might(u)
                u.temp += d
                t.temp -= d
                return

    def _fx_swap_places(self, p, prm, bf, me):
        """Tideturner: "Move me to its location and it to my original location." Nur genutzt, wenn
        Tideturner an einem Schlachtfeld erscheint (verdeckt gespielt) und eine stärkere Einheit in der
        Basis steht: die kommt dann direkt ins Schlachtfeld."""
        if me is None:
            return
        loc = self.location(me)
        if loc < 0:
            return
        cands = [u for u in self.players[p].base if u is not me and self.might(u) > self.might(me)]
        if not cands:
            return
        u = max(cands, key=lambda u: self.might(u))
        self.players[p].base.remove(u)
        self.battlefields[loc].units.remove(me)
        self.battlefields[loc].units.append(u)
        self.players[p].base.append(me)
        self.choose_friendly(u)
        self.log(f"tauscht {me.card.name} mit {u.card.name} (BF{loc})", p)

    def _fx_mirror(self, p, prm, bf, me):
        """Mirror Image: bereite Kopie der stärksten Einheit als Token mit TEMPORARY in die eigene Basis."""
        units = [u for q in (0, 1) for u in self.all_units(q)]
        if not units:
            return
        src = max(units, key=lambda u: u.card.might or 0)
        t = Unit(src.card, p, exhausted=False, token=True, temporary=True)
        self.players[p].base.append(t)
        self.log(f"Spiegelbild von {src.card.name}", p)

    def _weaponmaster(self, u: Unit) -> None:
        """WEAPONMASTER: beim Ausspielen eine eigene Ausrüstung an diese Einheit anlegen
        (Equip-Kosten um R reduziert, hier also kostenlos), auch wenn sie schon angelegt ist.
        Bevorzugt nicht angelegte Ausrüstung, sonst die stärkste von einer Einheit mit mehreren."""
        ps = self.players[u.owner]
        loose = [g for g in ps.gear if g.script.static.get("equip")]
        if loose:
            g = max(loose, key=lambda g: g.might)
            ps.gear.remove(g)
        else:
            donors = [v for v in self.all_units(u.owner) if v is not u and len(v.gear) >= 2]
            if not donors:
                return
            v = max(donors, key=lambda v: len(v.gear))
            g = max(v.gear, key=lambda g: g.might)
            v.gear.remove(g)
        u.gear.append(g)
        self.choose_friendly(u)

    # ---------- Effekte aus dem erweiterten Parser (Stufe 2, #11) ----------

    def _fx_might_damage(self, p, prm, bf, me):
        """'Deal damage equal to my/its Might to an enemy unit'."""
        src = me if prm.get("src") == "me" else self._best_friendly(p, bf)
        if src is None:
            return
        self._fx_damage(p, {"n": self.might(src), "count": 1}, bf if bf is not None else
                        (self.location(src) if self.location(src) >= 0 else None), me)

    def _fx_might_damage_all(self, p, prm, bf, me):
        if me is None:
            return
        loc = self.location(me)
        n = self.might(me)
        for u in [u for u in self._units_at(loc) if u.owner != p]:
            u.damage += n

    def _fx_damage_everyone(self, p, prm, bf, me):
        if prm.get("where") == "base":
            us = self.players[0].base + self.players[1].base
        elif prm.get("where") == "here":       # Kog'Maw: alle Einheiten an meinem Schlachtfeld
            loc = self.location(me) if me is not None else (bf if bf is not None else -1)
            us = list(self.battlefields[loc].units) if loc >= 0 else []
        else:
            us = [u for b in self.battlefields for u in b.units]
        for u in list(us):
            u.damage += prm["n"]

    def _fx_burn(self, p, prm, bf, me):
        """Burn N: der Gegner legt die obersten N Karten seines Decks ab."""
        lib = self.players[1 - p].library
        for _ in range(min(prm["n"], len(lib))):
            self.players[1 - p].trash.append(lib.pop())

    def _fx_enter_ready_turn(self, p, prm, bf, me):
        self.players[p].enter_ready_turn = True

    def _fx_double_might(self, p, prm, bf, me):
        """Last Stand: Might einer eigenen Einheit bis Zugende verdoppeln."""
        u = me if prm.get("self") else self._best_friendly(p, bf)
        if u:
            self.choose_friendly(u)
            u.temp += self.might(u)
            if prm.get("temporary"):
                u.temporary = True               # Last Stand: stirbt zu Beginn des nächsten eigenen Zugs

    def _fx_reveal_draw(self, p, prm, bf, me):
        """Apprentice Smith, Raving Witness: oberste Karte aufdecken; passt sie, ziehen, sonst recyceln."""
        lib = self.players[p].library
        if not lib:
            return
        c = lib[-1]
        f = prm["filter"]
        ok = is_gear(c) if f == "gear" else is_spell(c) if f == "spell" else is_unit_card(c) if f == "unit" else \
            (is_unit_card(c) and (c.might or 0) >= 5)
        lib.pop()
        (self.players[p].hand.append(c) if ok else lib.insert(0, c))

    def _fx_kill_damaged(self, p, prm, bf, me):
        """Warwick: alle beschädigten gegnerischen Einheiten hier töten."""
        loc = bf if bf is not None else (self.location(me) if me is not None else -1)
        if loc >= 0:
            for u in [u for u in self.battlefields[loc].units_of(1 - p) if u.damage > 0]:
                self._kill(u)

    def _fx_kill_all(self, p, prm, bf, me):
        for q in (p, 1 - p):
            for u in list(self.all_units(q)):
                self._kill(u)

    def _fx_banish(self, p, prm, bf, me):
        """Einheit verbannen: aus dem Spiel, ohne DEATHKNELL."""
        ts = [u for u in self._enemy_targets(p, bf) if self.might(u) <= prm.get("max_might", 99)]
        if ts:
            t = max(ts, key=lambda u: (u.value, self.might(u)))
            self._remove_from_board(t)
            self.players[t.owner].trash.extend(g.card for g in t.gear)

    def _fx_tuck(self, p, prm, bf, me):
        """'Its owner places it on the top or bottom of their Main Deck' (wir nehmen: unten)."""
        ts = self._enemy_targets(p, bf)
        if ts:
            t = max(ts, key=lambda u: (u.value, self.might(u)))
            self._remove_from_board(t)
            if not t.token:
                self.players[t.owner].library.insert(0, t.card)
            self.players[t.owner].trash.extend(g.card for g in t.gear)

    def _fx_kill_gear(self, p, prm, bf, me):
        gs = [g for g in self.all_gear(1 - p) if g.card.energy <= prm.get("max_energy", 99)]
        if gs:
            g = max(gs, key=lambda g: g.card.energy + g.card.power)
            self._remove_gear(1 - p, g)

    def _fx_bounce_gear(self, p, prm, bf, me):
        gs = self.all_gear(1 - p)
        if gs:
            g = max(gs, key=lambda g: g.card.energy + g.card.power)
            self._remove_gear(1 - p, g, to="hand")

    def _fx_return_self(self, p, prm, bf, me):
        if me is not None and me in self.all_units(p):
            self._remove_from_board(me)
            self.players[p].trash.extend(g.card for g in me.gear)
            if not me.token:
                self.players[p].hand.append(me.card)

    def _fx_score(self, p, prm, bf, me):
        self._gain_points(p, prm["n"])

    def _fx_regrow(self, p, prm, bf, me):
        test = {"unit": is_unit_card, "gear": is_gear, "spell": is_spell}[prm["type"]]
        cs = [c for c in self.players[p].trash if test(c) and c is not gold_card()]
        if cs:
            c = max(cs, key=lambda c: c.energy + 1.5 * c.power)
            self.players[p].trash.remove(c)
            self.players[p].hand.append(c)

    def _put_unit_free(self, p: int, card: Card) -> None:
        """Einheit ohne Energiekosten in die Basis spielen (Auslöser 'play' greifen)."""
        u = Unit(card, p, exhausted=True)
        self.players[p].base.append(u)
        self.log(f"spielt {card.name} kostenlos", p)
        self._trigger(u, "play", loc=-1)

    def _fx_reanimate(self, p, prm, bf, me):
        ps = self.players[p]
        cs = [c for c in ps.trash if is_unit_card(c) and c.energy <= prm.get("max_energy", 99)
              and self._payment_plan(p, 0, c.power, c.domains) is not None]
        if cs:
            c = max(cs, key=lambda c: (c.energy + 1.5 * c.power, c.might))
            self._pay(p, self._payment_plan(p, 0, c.power, c.domains))
            ps.trash.remove(c)
            self._put_unit_free(p, c)

    def _fx_cheat_unit(self, p, prm, bf, me):
        ps = self.players[p]
        cs = [c for c in ps.hand if is_unit_card(c) and self._payment_plan(p, 0, c.power, c.domains) is not None]
        if cs:
            c = max(cs, key=lambda c: (c.energy + 1.5 * c.power, c.might))
            self._pay(p, self._payment_plan(p, 0, c.power, c.domains))
            ps.hand.remove(c)
            self._put_unit_free(p, c)

    def _fx_recast(self, p, prm, bf, me):
        """Zauber aus dem Abfall ohne Energiekosten wirken (Power wird bezahlt), danach recyceln."""
        ps = self.players[p]
        cs = [c for c in ps.trash if is_spell(c) and c.energy <= prm["max_energy"]
              and self._payment_plan(p, 0, c.power, c.domains) is not None
              and self._effects_have_use(p, script_for(c).on("resolve"), bf)]
        if cs:
            c = max(cs, key=lambda c: c.energy + 1.5 * c.power)
            self._pay(p, self._payment_plan(p, 0, c.power, c.domains))
            ps.trash.remove(c)
            self._resolve(p, script_for(c).on("resolve"), source=c, combat_bf=bf)
            ps.library.insert(0, c)

    def _fx_move_friendly(self, p, prm, bf, me):
        """Zauber bewegt eine eigene Einheit (ohne Erschöpfen): nur im eigenen Zug außerhalb von Kämpfen,
        aus der Basis auf ein Schlachtfeld, das sie erobern oder halten kann."""
        if bf is not None or p != self.active:
            return
        base = [u for u in self.players[p].base if not u.stunned]
        if not base:
            return
        u = max(base, key=lambda u: (u.exhausted, self.might(u)))
        best, score = None, 0.0
        for i, b in enumerate(self.battlefields):
            enemy = sum(self.might(e) for e in b.units_of(1 - p))
            if b.controller == p and not enemy:
                continue
            if self.might(u) + sum(self.might(v) for v in b.units_of(p)) > enemy:
                sc_ = 2.0 - 0.1 * enemy
                if sc_ > score:
                    best, score = i, sc_
        if best is None:
            return
        self.players[p].base.remove(u)
        self.battlefields[best].units.append(u)
        self._trigger(u, "move", loc=best)
        b = self.battlefields[best]
        if self.winner is None and (b.units_of(1 - p) or b.controller != p):
            self._showdown(p, best)

    def _fx_sac_pump(self, p, prm, bf, me):
        """Deathgrip: schwächste eigene Einheit töten, ihre Might einer anderen geben."""
        us = self.battlefields[bf].units_of(p) if bf is not None else self.all_units(p)
        if len(us) < 2:
            return
        target = self._best_friendly(p, bf)
        fodder = min([v for v in us if v is not target], key=lambda v: (v.value, self.might(v)))
        n = self.might(fodder)
        self._kill(fodder)
        if target in self.all_units(p):
            target.temp += n
            self.choose_friendly(target)

    def _fx_cull_gear(self, p, prm, bf, me):
        for q in (p, 1 - p):
            gs = self.all_gear(q)
            if gs:
                self._remove_gear(q, min(gs, key=lambda g: g.card.energy + g.card.power))

    def _fx_kill_all_gear(self, p, prm, bf, me):
        for q in (p, 1 - p):
            for g in list(self.all_gear(q)):
                self._remove_gear(q, g)

    def _fx_wheel(self, p, prm, bf, me):
        """Invert Timeline: beide werfen die Hand ab und ziehen 4."""
        for q in (p, 1 - p):
            ps = self.players[q]
            ps.trash.extend(ps.hand)
            ps.hand = []
            self._draw(q, 4)

    def _fx_recall_self(self, p, prm, bf, me):
        if me is not None and self.location(me) >= 0:
            self._remove_from_board(me)
            self.players[me.owner].base.append(me)

    def _fx_bounce_all(self, p, prm, bf, me):
        for q in (p, 1 - p):
            for u in list(self.all_units(q)):
                if self.might(u) > prm.get("max_might", 99):
                    continue
                self._remove_from_board(u)
                if not u.token:
                    self.players[q].hand.append(u.card)
                self.players[q].hand.extend(g.card for g in u.gear)
            for g in list(self.players[q].gear) if not prm.get("units_only") else ():
                self._remove_gear(q, g, to="hand")

    def _fx_heal_here(self, p, prm, bf, me):
        loc = bf if bf is not None else (self.location(me) if me is not None else -1)
        for u in (self._units_at(loc) if loc >= 0 else self.players[p].base):
            if u.owner == p:
                u.damage = 0

    def _fx_kill_total(self, p, prm, bf, me):
        """Gegnerische Einheiten an einem Schlachtfeld töten, Summe der Might <= n (wertvollste zuerst)."""
        best, best_val = [], 0.0
        for i, b in enumerate(self.battlefields):
            if bf is not None and i != bf:
                continue
            us = [u for u in b.units_of(1 - p) if not u.has("untargetable")][:8]
            for k in range(1, len(us) + 1):      # beste Teilmenge (höchstens 8 Einheiten)
                for combo in itertools.combinations(us, k):
                    if sum(self.might(u) for u in combo) <= prm["n"]:
                        val = sum(u.value for u in combo)
                        if val > best_val:
                            best, best_val = list(combo), val
        for u in best:
            self._kill(u)

    def _fx_damage_split(self, p, prm, bf, me):
        left = prm["n"]
        ts = sorted(self._enemy_targets(p, bf), key=lambda u: -u.value)
        for u in ts:
            need = max(0, self.might(u) - u.damage)
            if 0 < need <= left:
                u.damage += need
                left -= need
        if left and ts:
            max(ts, key=lambda u: self.might(u)).damage += left
        self._check_deaths()

    _src_gear = None   # Ausrüstung, deren Effekt gerade aufgelöst wird ("return this")

    def _deploy_spot(self, p: int, wanted: int | None) -> int:
        """Schlachtfeld für DEPLOY-Ausrüstung: gewünschtes, sonst eins mit eigenen Einheiten/Kontrolle."""
        if wanted is not None and wanted >= 0:
            return wanted
        def score(i):
            b = self.battlefields[i]
            return (bool(b.units_of(p)), b.controller == p, -len(b.units_of(1 - p)))
        return max(range(len(self.battlefields)), key=score)

    def _gear_trigger(self, p: int, event: str, loc: int) -> None:
        """Auslöser von DEPLOY-Ausrüstung an einem Schlachtfeld ("When you hold here" ...)."""
        for g in [g for g in self.players[p].gear if g.loc == loc and g.script.on(event)]:
            if self.winner is not None:
                return
            self._src_gear = g
            self._resolve(p, g.script.on(event), source=g.card, combat_bf=loc)
            self._src_gear = None

    def _fx_pull(self, p, prm, bf, me):
        """Gegnerische Einheit aus ihrer Basis an dieses Schlachtfeld holen (schwächste zuerst)."""
        loc = bf if bf is not None else (self.location(me) if me is not None else -1)
        if loc < 0:
            return
        cands = [u for u in self.players[1 - p].base if not u.has("untargetable")]
        if cands:
            u = min(cands, key=lambda u: (self.might(u), -u.value))
            self.players[1 - p].base.remove(u)
            self.battlefields[loc].units.append(u)

    def _fx_empower_here(self, p, prm, bf, me):
        """Tornado Warrior: eine eigene Einheit hier bis Zugende empowern."""
        loc = self.location(me) if me is not None else (bf if bf is not None else -1)
        here = self._units_at(loc) if loc >= 0 else self.players[p].base
        cands = [u for u in here if u.owner == p and u.script.static.get("empower")
                 and u.empowered < u.script.static["empower"]["max"]]
        if cands:
            u = max(cands, key=lambda u: u.script.static["empower"]["bonus"])
            self._empower(u)
            u.temp_empower += 1

    def _fx_return_this(self, p, prm, bf, me):
        g = self._src_gear
        if g is not None and g in self.players[p].gear:
            self.players[p].gear.remove(g)
            self.players[p].hand.append(g.card)

    def _fx_blink(self, p, prm, bf, me):
        """Verbannen und sofort neu spielen: heilt, löst 'play' erneut aus, Buffs/Ausrüstung fallen ab."""
        own = self.battlefields[bf].units_of(p) if bf is not None else self.all_units(p)
        own = [u for u in own if not u.token]
        cands = [u for u in own if u.damage > 0 or u.stunned or u.script.on("play")]
        if cands:
            u = max(cands, key=lambda u: (u.damage > 0, u.value))
        elif not prm.get("friendly_only"):
            enemy = [u for u in self._enemy_targets(p, bf) if u.buff or u.gear or u.temp > 0]
            if not enemy:
                return
            u = max(enemy, key=lambda u: (u.temp + u.buff + len(u.gear), u.value))
        else:
            return
        loc = -1 if prm.get("where") == "base" else self.location(u)
        self._remove_from_board(u)
        q = u.owner
        self.players[q].gear.extend(GearInst(g.card, exhausted=True) for g in u.gear)
        if u.token:
            return
        n = Unit(u.card, q, exhausted=True)
        self._place(n, loc)
        self._trigger(n, "play", loc=loc)

    # ---------- Tod ----------

    def _kill(self, u: Unit) -> None:
        if u not in self.all_units(u.owner):
            return
        if self.legends[u.owner].save_from_death(u):
            return
        shield = next((g for g in u.gear if g.script.static.get("death_shield")), None)
        if shield is not None:
            u.gear.remove(shield)
            self.players[u.owner].trash.append(shield.card)
            u.damage = 0
            u.exhausted = True
            self._remove_from_board(u)
            self.players[u.owner].base.append(u)
            self.log(f"{shield.card.name} rettet {u.card.name}", u.owner)
            return
        loc = self.location(u)
        self._remove_from_board(u)
        ps = self.players[u.owner]
        if not u.token:
            ps.trash.append(u.card)
        ps.trash.extend(g.card for g in u.gear if g.card is not gold_card())
        self._trigger(u, "death", loc=loc)
        if u.script.on("death") and any(v.script.static.get("deathknell_twice") for v in self.all_units(u.owner)):
            self._trigger(u, "death", loc=loc)       # Karthus: Deathknell ein zweites Mal

    def _lethal(self, u: Unit) -> bool:
        """Tödlicher Schaden: verhinderter Schaden zählt nicht, Imperial Decree tötet bei jedem Schaden."""
        dmg = u.damage - u.prevent
        if dmg <= 0:
            return False
        return getattr(self, "decree", False) or self._deathtouch(1 - u.owner) or dmg >= self.might(u)

    def _deathtouch(self, p: int) -> bool:
        """Elder Dragon: jeder Schaden von p tötet gegnerische Einheiten (Schaden an Einheiten kommt
        praktisch immer vom Gegner; die Quelle wird nicht einzeln verfolgt)."""
        return any(v.script.static.get("deathtouch") for v in self.all_units(p))

    def _empower_energy(self, p: int, emp: dict) -> int:
        """Energiekosten von Empower, ggf. gesenkt nach Runenzahl (Frostcoat Mother, Baccai Sandspinner)."""
        e = emp["energy"]
        red = emp.get("reduce")
        if red:
            n, few = red
            runes = len(self.players[p].runes)
            e -= n * runes if few is None else (n if runes <= few else 0)
        return max(0, e)

    def _empower_payable(self, p: int, u: Unit, emp: dict) -> bool:
        alt = emp.get("alt")
        if alt is None:
            return self._payment_plan(p, self._empower_energy(p, emp), emp["power"], ()) is not None
        if alt == "sac":
            return any(v is not u for v in self.all_units(p))
        if alt == "discard":
            return bool(self.players[p].hand)
        if alt == "discard_spell":
            return any(is_spell(c) for c in self.players[p].hand)
        return False                 # "trigger": nur über den Auslöser

    def _check_deaths(self) -> None:
        for p in (0, 1):
            for u in list(self.all_units(p)):
                if self._lethal(u):
                    self._kill(u)
        for bf in self.battlefields:
            if not bf.units and bf.controller is not None:
                bf.controller = None
            for q in list(bf.hidden):
                if bf.controller != q:
                    self.players[q].trash.append(bf.hidden.pop(q))

    # ---------- Showdown & Kampf ----------

    def _showdown(self, attacker: int, i: int) -> None:
        bf = self.battlefields[i]
        defender = 1 - attacker
        if bf.units_of(defender):
            for u in list(bf.units_of(attacker)):
                self._trigger(u, "attack", loc=i)
            self._gear_trigger(attacker, "attack", i)
        for q in (attacker, defender):
            self.legends[q].on_showdown_start(i, attacker)
        passes, turn, steps = 0, attacker, 0
        while passes < 2 and steps < MAX_SHOWDOWN_STEPS and bf.units_of(attacker):
            bot = self.bots[turn]
            choice = bot.showdown(self, turn, i, self.showdown_options(turn, i)) if bot else None
            if choice is None:
                passes += 1
            else:
                passes = 0
                self.stats["showdown_spells"] += 1
                self.play_card(turn, choice, combat_bf=i)
                if choice.dest == i and is_unit_card(choice.card):
                    pass  # Ambush-Einheit ist jetzt Teil des Kampfes
            turn = 1 - turn
            steps += 1
            if self.winner is not None:
                return
        self._combat(attacker, i)

    def end_of_turn_options(self, p: int) -> list[PlayCard]:
        opts = []
        for c in self.players[p].hand:
            sc = script_for(c)
            if is_spell(c) and sc.speed == "reaction" and self.can_pay(p, c):
                kinds = {k for k, _ in sc.on("resolve")}
                if kinds & {"draw", "channel", "tokens", "loot", "ready_runes"}:
                    opts.append(PlayCard(c))
        return opts

    def showdown_options(self, p: int, i: int) -> list[PlayCard]:
        ps = self.players[p]
        opts = []
        for c in ps.hand:
            sc = script_for(c)
            if is_unit_card(c):
                if sc.static.get("ambush") and self.battlefields[i].units_of(p) and self.can_pay(p, c):
                    opts.append(PlayCard(c, dest=i))
                continue
            if sc.speed in ("action", "reaction") and self.can_pay(p, c) and is_spell(c) \
                    and self._spell_has_use(p, c, combat_bf=i):
                opts.append(PlayCard(c))
        hc = self.battlefields[i].hidden.get(p)
        if hc is not None and self._payment_plan(p, 0, hc.power, hc.domains) is not None:
            if is_unit_card(hc) or (is_gear(hc) and self.battlefields[i].units_of(p)) or \
                    (is_spell(hc) and self._spell_has_use(p, hc, combat_bf=i)):
                opts.append(PlayCard(hc, dest=i, from_hidden=True))
        return opts

    def _assign(self, total: int, targets: list[Unit]) -> None:
        order = sorted(targets, key=lambda u: (u.has("damage_last"), not u.kw("TANK"), u.has("backline"),
                                               self.might(u) - u.damage))
        for u in order:
            if total <= 0:
                break
            lethal = 1 if getattr(self, "decree", False) or self._deathtouch(1 - u.owner) \
                else max(1, self.might(u) - u.damage + u.prevent)
            dealt = min(total, lethal)
            u.damage += dealt
            total -= dealt

    def combat_power(self, u: Unit, attacking: bool) -> int:
        if u.stunned or u.has("no_combat"):
            return 0
        m = self.might(u)
        loc = self.location(u)
        alone = loc >= 0 and len(self.battlefields[loc].units_of(u.owner)) == 1
        m += self.legends[u.owner].combat_bonus(u, attacking, alone)
        return m + (u.kw("ASSAULT") + u.temp_attack if attacking else u.kw("SHIELD"))

    def _combat(self, attacker: int, i: int) -> None:
        bf = self.battlefields[i]
        defender = 1 - attacker
        att, dfn = bf.units_of(attacker), bf.units_of(defender)
        if not att:
            return
        if not dfn:
            if bf.controller != attacker:
                bf.controller = attacker
                self._score(attacker, i, "erobert")
                for u in bf.units_of(attacker):
                    self._trigger(u, "conquer", loc=i)
                self._gear_trigger(attacker, "conquer", i)
                self.legends[attacker].on_conquer(i)
            return
        a_pow = sum(self.combat_power(u, True) for u in att)
        d_pow = sum(self.combat_power(u, False) for u in dfn)
        self._assign(a_pow, dfn)
        self._assign(d_pow, att)
        dead = [u for u in bf.units if self._lethal(u)]
        self.log(f"Kampf BF{i}: {a_pow} vs {d_pow}, tot: {dead}")
        for u in dead:
            self._kill(u)
        for u in bf.units:
            u.damage = 0
        att_left, dfn_left = bf.units_of(attacker), bf.units_of(defender)
        for u in att_left + dfn_left:
            self._trigger(u, "win_combat", loc=i)
            self._trigger(u, "combat_end", loc=i)
        if att_left and not dfn_left:
            self.legends[attacker].on_win_combat(i)
        if dfn_left and not att_left:
            self.legends[defender].on_win_combat(i)
        if att_left and not dfn_left:
            bf.controller = attacker
            self._score(attacker, i, "erobert")
            for u in att_left:
                self._trigger(u, "conquer", loc=i)
            self._gear_trigger(attacker, "conquer", i)
            self.legends[attacker].on_conquer(i)
        elif att_left and dfn_left:
            for u in att_left:
                bf.units.remove(u)
                self.players[attacker].base.append(u)
        elif not att_left and not dfn_left:
            bf.controller = None

    # ---------- Bewertung für Bots ----------

    def combat_value(self, p: int, i: int) -> float:
        """Erwartetes Kampfergebnis an Schlachtfeld i aus Sicht von p (ohne den Zustand zu ändern)."""
        bf = self.battlefields[i]
        attacker = self.active
        defender = 1 - attacker
        att, dfn = bf.units_of(attacker), bf.units_of(defender)
        if not att or not dfn:
            v = 4.0 if (att and attacker == p) or (dfn and defender == p and not att) else 0.0
            return v if p == attacker else -v if att else 0.0
        a_pow = sum(self.combat_power(u, True) for u in att)
        d_pow = sum(self.combat_power(u, False) for u in dfn)
        dmg = {}

        def sim(total, targets):
            order = sorted(targets, key=lambda u: (not u.kw("TANK"), u.has("backline"), self.might(u) - u.damage))
            dead = []
            for u in order:
                if total <= 0:
                    break
                need = max(1, self.might(u) - u.damage)
                if total >= need:
                    dead.append(u)
                total -= need
            return dead
        d_dead = sim(a_pow, dfn)
        a_dead = sim(d_pow, att)
        conquer = len(a_dead) < len(att) and len(d_dead) == len(dfn)
        v_att = sum(u.value for u in d_dead) - sum(u.value for u in a_dead) + (5.0 if conquer else 0.0)
        return v_att if p == attacker else -v_att

    # ---------- Kompletter Ablauf ----------

    def play(self, bots: list) -> int:
        self.bots = bots
        for p in (0, 1):
            self.mulligan(p, bots[p].mulligan(self, p))
        while self.winner is None:
            self.start_turn()
            safety = 0
            while self.winner is None:
                action = bots[self.active].choose(self, self.legal_actions())
                if isinstance(action, Pass):
                    break
                self.apply(action)
                safety += 1
                if safety > 60:
                    break
            if self.winner is None:
                self.end_turn()
        return self.winner
