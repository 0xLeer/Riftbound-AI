"""Spieler-Bots.

RandomBot   – zufällige legale Züge (Untergrenze / Engine-Stresstest)
GreedyBot   – Heuristik: Kurve ausspielen, Ausrüstung anlegen, Entfernung auf
              gegnerische Einheiten an Schlachtfeldern, freie Felder nehmen,
              nur gewinnbare Angriffe, im Showdown Zauber nur dann, wenn sie das
              Kampfergebnis verbessern, Konter gegen wertvolle Zauber.
Später kommen hier MCTS- und RL-Agenten dazu.
"""
from __future__ import annotations

import random

from .effects import script_for
from .engine import Activate, Empower, Game, GearInst, Hide, Move, Pass, PlayCard, UseLegend, is_gear, is_spell, is_unit_card

CHEAP_VALUE = {"draw", "channel", "tokens", "gold", "ready_runes", "loot", "extra_turn", "opp_discard", "mirror"}
REMOVAL = {"kill", "bounce", "damage", "displace", "fight", "bounce_both", "damage_all", "stun", "shrink_all"}


class RandomBot:
    name = "Random"

    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    def mulligan(self, game: Game, p: int):
        return []

    def choose(self, game: Game, actions):
        if len(actions) > 1 and self.rng.random() < 0.85:
            return self.rng.choice(actions[1:])
        return Pass()

    def showdown(self, game, p, i, options):
        return self.rng.choice(options) if options and self.rng.random() < 0.3 else None

    def counter(self, game, p, spell, options):
        return None


class GreedyBot:
    name = "Greedy"

    def mulligan(self, game: Game, p: int):
        hand = game.players[p].hand
        return sorted([c for c in hand if c.energy >= 5], key=lambda c: -c.energy)[:2]

    # ----- Hilfen -----

    def _eff(self, game, units, attacking: bool) -> int:
        return sum(game.combat_power(u, attacking) for u in units)

    def _kills(self, game, total: int, targets) -> int:
        n = 0
        for u in sorted(targets, key=lambda u: (not u.kw("TANK"), game.might(u))):
            m = max(1, game.might(u))
            if total >= m:
                total -= m
                n += 1
            elif u.kw("TANK"):
                break
        return n

    # ----- Hauptphase -----

    # Wie viel Energie für Reaktionen im gegnerischen Zug zurückhalten?
    RESERVE_CARDS = 1

    def reserve(self, game: Game, p: int) -> int:
        me = game.players[p]
        costs = []
        for c in me.hand:
            sc = script_for(c)
            useful = sc.counter is not None or (
                sc.speed == "reaction" and {k for k, _ in sc.on("resolve")} &
                {"pump", "shrink", "stun", "pump_shrink", "save", "kill", "bounce", "damage", "bounce_both"})
            if useful:
                costs.append(c.energy)
        costs.sort()
        return sum(costs[:self.RESERVE_CARDS])

    def _within_reserve(self, game: Game, p: int, a: PlayCard, reserve: int) -> bool:
        """Lässt der Zug noch genug bereite Runen für Reaktionen übrig?"""
        if reserve <= 0:
            return True
        e, _ = game.cost(p, a.card, a.accelerate)
        return game.ready_resources(p) - e >= reserve

    def choose(self, game: Game, actions):
        p = game.active
        me = game.players[p]
        reserve = self.reserve(game, p)
        n_units = len(game.all_units(p))
        plays = [a for a in actions if isinstance(a, PlayCard) and (
            self._within_reserve(game, p, a, reserve)
            or (is_unit_card(a.card) and n_units < 2)                       # ohne Einheiten nichts zu verteidigen
            or (is_spell(a.card) and {k for k, _ in script_for(a.card).on("resolve")} & REMOVAL))]

        # 0) Azir: nach einer gespielten Ausrüstung sofort einen Sand-Soldaten erzeugen (WEAPONMASTER holt sie)
        if game.legends[p].is_("azir") and me.gear_played:
            legend = [a for a in actions if isinstance(a, UseLegend)]
            if legend:
                return legend[0]

        # 1) Entfernung gegen Einheiten an Schlachtfeldern (macht Felder frei / schützt eigene)
        removal = [a for a in plays if is_spell(a.card) and
                   {k for k, _ in script_for(a.card).on("resolve")} & REMOVAL]
        if removal:
            enemy_on_bf = [u for bf in game.battlefields for u in bf.units_of(1 - p)]
            if enemy_on_bf:
                return min(removal, key=lambda a: a.card.energy + a.card.power)

        # 2) Einheiten (teuerste zuerst, Champion bevorzugt) und Ausrüstung
        units = [a for a in plays if is_unit_card(a.card)]
        gear = [a for a in plays if is_gear(a.card) and (game.all_units(p) or game.legends[p].is_("azir"))]
        if units or gear:
            def value(a: PlayCard):
                c = a.card
                v = c.energy + c.power + (2 if a.from_champion_zone else 0) + (0.5 if a.accelerate else 0)
                if is_gear(c):
                    v -= 1.5
                if a.dest >= 0 and game.battlefields[a.dest].units_of(1 - p):  # direkt in einen Kampf
                    v += 1 if game.combat_value(p, a.dest) >= 0 else -10
                elif a.dest >= 0:  # auf eigenes Schlachtfeld: lohnt bei Riven oder wenn bedroht
                    riven = game.legends[p].is_("riven")
                    threat = sum(game.combat_power(u, True) for u in game.players[1 - p].base if not u.exhausted)
                    have = sum(game.combat_power(u, False) for u in game.battlefields[a.dest].units_of(p))
                    v += 0.6 if riven or threat >= have else -0.3
                return v
            best = max(units + gear, key=value)
            if value(best) > -5:
                return best

        # 3a) Aktivierbare Fähigkeiten (Token, Karten ziehen ...) und Empower
        acts = [a for a in actions if isinstance(a, Activate)]
        if acts:
            return acts[0]
        emp = [a for a in actions if isinstance(a, Empower)]
        if emp:
            return emp[0]

        # 3) Legenden-Fähigkeit (Token usw.) vor den Angriffen nutzen
        legend = [a for a in actions if isinstance(a, UseLegend)]
        if legend:
            return legend[0]

        # 4) Angriffe / Felder nehmen
        mv = self._best_move(game, p, actions)
        if mv is not None:
            return mv

        # 3b) Verdeckt gelegte Karten aufdecken, wenn sie jetzt etwas bewirken (Entfernung, Einheit, Ausrüstung)
        from_hidden = [a for a in actions if isinstance(a, PlayCard) and a.from_hidden and (
            not is_spell(a.card) or {k for k, _ in script_for(a.card).on("resolve")} & REMOVAL)]
        if from_hidden and not game.battlefields[from_hidden[0].dest].units_of(1 - p):
            return from_hidden[0]

        # 4) Übrige Ressourcen: Karten ziehen, Token, Runen
        COMBAT = {"pump", "shrink", "stun", "pump_shrink", "save", "pump_all"}
        cheap = [a for a in plays if is_spell(a.card) and
                 {k for k, _ in script_for(a.card).on("resolve")} & CHEAP_VALUE and
                 not ({k for k, _ in script_for(a.card).on("resolve")} & COMBAT
                      and script_for(a.card).speed != "normal")]
        if cheap:
            # zwei Ressourcen für Reaktionen zurückhalten, wenn Reaktionen auf der Hand sind
            reactions = [c for c in me.hand if script_for(c).speed == "reaction" or script_for(c).counter is not None]
            spare = game.ready_resources(p) - (2 if reactions else 0)
            cheap = [a for a in cheap if a.card.energy <= spare]
            if cheap:
                return max(cheap, key=lambda a: a.card.energy)
        # 5) Am Zugende: eine Karte mit HIDDEN verdeckt an ein eigenes Schlachtfeld legen
        hides = [a for a in actions if isinstance(a, Hide)]
        if hides:
            def hv(a):
                c = a.card
                sc = script_for(c)
                v = c.energy + 2 * c.power
                if sc.speed in ("reaction", "action") or is_unit_card(c):
                    v += 3
                # bedrohtes Feld bevorzugen
                threat = sum(game.might(u) for u in game.players[1 - p].base)
                return v + 0.2 * threat
            return max(hides, key=hv)
        return Pass()

    def _best_move(self, game: Game, p: int, actions):
        me = game.players[p]
        moves = [a for a in actions if isinstance(a, Move) and a.src == -1]
        ready = [u for u in me.base if not u.exhausted]
        if not ready:
            return None
        best, best_score = None, 0.0
        for a in moves:
            units = [game.find_unit(uid)[0] for uid in a.unit_ids]
            bf = game.battlefields[a.dst]
            enemies = bf.units_of(1 - p)
            if not enemies:
                if bf.controller != p:
                    score = 10 - 0.1 * sum(game.might(u) for u in units)
                else:
                    threat = self._eff(game, game.players[1 - p].base, True)
                    have = self._eff(game, bf.units_of(p), False)
                    score = 3 if threat >= have and len(units) == len(ready) else 0
            else:
                att = self._eff(game, units, True)
                dfn = self._eff(game, enemies, False)
                # Kampftricks auf der Hand grob einrechnen
                tricks = sum(prm.get("n", 0) for c in me.hand for k, prm in script_for(c).on("resolve")
                             if k == "pump" and script_for(c).speed != "normal" and game.can_pay(p, c))
                if att + min(tricks, 5) >= sum(max(1, game.might(u)) for u in enemies):
                    my_losses = self._kills(game, dfn, units)
                    score = 12 - 2 * my_losses + 0.01 * att
                else:
                    trade = self._kills(game, att, enemies) - self._kills(game, dfn, units)
                    score = 1 + trade if trade > 0 else 0
            if score > best_score:
                best, best_score = a, score
        return best

    # ----- Showdown -----

    SHOWDOWN_THRESHOLD = 0.8

    def showdown(self, game: Game, p: int, i: int, options):
        if not options:
            return None
        base = game.combat_value(p, i)
        best, best_gain = None, self.SHOWDOWN_THRESHOLD
        for a in options:
            if isinstance(a, Activate):              # Fähigkeit im Showdown (L5)
                ab = game.ability_of(p, a)
                if ab is None:
                    continue
                effs = ab["effects"]
                gain = self._estimate(game, p, i, a, effs) - base
                cost = 0.4 * (ab["energy"] + ab["power"])
            else:
                effs = script_for(a.card).on("resolve")
                gain = self._estimate(game, p, i, a) - base
                cost = 0.4 * (a.card.energy + a.card.power)
            if {k for k, _ in effs} & {"draw", "loot"}:
                cost -= 1.0          # Karte ersetzt sich selbst
            if gain - cost > best_gain:
                best, best_gain = a, gain - cost
        return best

    def _estimate(self, game: Game, p: int, i: int, a, effs=None) -> float:
        """Kampfwert nach dem Zauber (oder den Effekten effs einer Fähigkeit), grob über temporäre
        Änderungen geschätzt."""
        bf = game.battlefields[i]
        mine, theirs = bf.units_of(p), bf.units_of(1 - p)
        saved = [(u, u.temp, u.stunned) for u in mine + theirs]
        removed = []
        try:
            if effs is None and is_unit_card(a.card):
                return game.combat_value(p, i) + game.might_card(a.card) if hasattr(game, "might_card") \
                    else game.combat_value(p, i) + a.card.might * 0.8
            if effs is None and is_gear(a.card):     # QUICK-DRAW: probeweise an die beste Einheit hier (L30)
                t = game._best_friendly(p, i)
                if t is None:
                    return game.combat_value(p, i)
                gi = GearInst(a.card)
                t.gear.append(gi)
                try:
                    return game.combat_value(p, i)
                finally:
                    t.gear.remove(gi)
            for kind, prm in (script_for(a.card).on("resolve") if effs is None else effs):
                if kind in ("pump", "pump_shrink") and mine:
                    max(mine, key=lambda u: (not u.stunned, game.might(u))).temp += prm["n"]
                if kind in ("shrink", "pump_shrink") and theirs:
                    n = prm.get("m", prm.get("n"))
                    t = max(theirs, key=lambda u: game.might(u))
                    t.temp -= min(n, max(0, game.might(t) - 1))
                if kind == "shrink_all":
                    for t in theirs:
                        t.temp -= min(prm["n"], max(0, game.might(t) - 1))
                if kind == "swap_might":
                    pair = game._swap_pair(p, i)
                    if pair:
                        u, t = pair
                        d = game.might(t) - game.might(u)
                        u.temp += d
                        t.temp -= d
                if kind == "stun" and theirs:
                    max(theirs, key=lambda u: game.might(u)).stunned = True
                if kind in ("kill", "bounce", "displace", "bounce_both") and theirs:
                    ts = [u for u in theirs if game.might(u) <= prm.get("max_might", 99) and u not in removed]
                    if ts:
                        t = max(ts, key=lambda u: u.value)
                        removed.append(t)
                        bf.units.remove(t)
                if kind == "damage" and theirs:
                    ts = [u for u in theirs if game.might(u) <= prm["n"] and u not in removed]
                    if ts:
                        t = max(ts, key=lambda u: u.value)
                        removed.append(t)
                        bf.units.remove(t)
                if kind == "save" and mine:
                    return game.combat_value(p, i) + 0.6 * max(u.value for u in mine)
            v = game.combat_value(p, i) + sum(u.value for u in removed) * 0.5
            return v
        finally:
            for u, t, s in saved:
                u.temp, u.stunned = t, s
            for u in removed:
                bf.units.append(u)

    # ----- Konter -----

    def counter(self, game: Game, p: int, spell, options):
        if spell.energy + spell.power < 2:
            return None
        return min(options, key=lambda c: c.energy + c.power)


# ---------------------------------------------------------------------------
# Vorausschauender Bot
# ---------------------------------------------------------------------------

WEIGHTS = {"points": 10.0, "late": 6.0, "control": 4.0, "might": 0.7, "value": 0.15, "hand": 1.0,
           "runes": 0.8, "champion": 1.5}


def evaluate(game: Game, p: int, w: dict | None = None) -> float:
    """Bewertung eines Spielstands aus Sicht von p (größer = besser für p)."""
    w = w or WEIGHTS
    if game.winner == p:
        return 1000.0
    if game.winner == 1 - p:
        return -1000.0
    o = 1 - p
    me, op = game.players[p], game.players[o]
    v = w["points"] * (me.points - op.points)
    # Punkte zählen gegen Spielende mehr (wer kurz vor 8 steht, ist sehr nah am Sieg)
    v += w["late"] * (max(0, me.points - 5) - max(0, op.points - 5))
    for bf in game.battlefields:
        mine, theirs = bf.units_of(p), bf.units_of(o)
        if bf.controller == p and mine:
            v += w["control"]
        elif bf.controller == o and theirs:
            v -= w["control"]
    v += w["might"] * (sum(game.might(u) for u in game.all_units(p)) - sum(game.might(u) for u in game.all_units(o)))
    v += w["value"] * (sum(u.value for u in game.all_units(p)) - sum(u.value for u in game.all_units(o)))
    v += w["hand"] * (len(me.hand) - len(op.hand))
    v += w["runes"] * (len(me.runes) - len(op.runes))
    v += w["champion"] * ((len(me.champion_zone) == 0) - (len(op.champion_zone) == 0))
    return v


def _play_out_turn(g: Game, max_steps: int = 40) -> None:
    for _ in range(max_steps):
        if g.winner is not None:
            return
        a = g.bots[g.active].choose(g, g.legal_actions())
        if isinstance(a, Pass):
            return
        g.apply(a)


def rollout_value(g: Game, p: int, turn_over: bool = False, w: dict | None = None) -> float:
    """Rest des eigenen Zugs + kompletter Gegnerzug + Beginn des eigenen nächsten Zugs (Halten)."""
    g.bots = [GreedyBot(), GreedyBot()]
    if not turn_over:
        _play_out_turn(g)
    if g.winner is None:
        g.end_turn()
    guard = 0
    while g.winner is None and g.active != p and guard < 3:
        g.start_turn()
        _play_out_turn(g)
        if g.winner is None:
            g.end_turn()
        guard += 1
    if g.winner is None and g.active == p:
        g.start_turn()
    return evaluate(g, p, w)


def _action_key(a) -> tuple:
    if isinstance(a, PlayCard):
        return ("play", a.card.name, a.from_champion_zone, a.accelerate, a.dest)
    if isinstance(a, Move):
        return ("move", tuple(sorted(a.unit_ids)), a.src, a.dst)
    if isinstance(a, Activate):
        return ("act", a.source_uid, a.index)
    if isinstance(a, Empower):
        return ("emp", a.unit_uid)
    return (type(a).__name__,)


class LookaheadBot(GreedyBot):
    """Spielt jeden Kandidatenzug mehrfach im Kopf durch und nimmt den besten.

    1. Alle legalen Züge werden einen Schritt weit bewertet (Kopie, Zug ausführen,
       Stellung bewerten). Die besten `width` Züge plus der Zug des GreedyBots
       und "Passen" kommen in die engere Wahl.
    2. Für jeden Kandidaten werden `samples` Zukünfte simuliert: verdeckte
       Karten werden neu gemischt, dann spielen zwei GreedyBots den Rest des
       Zugs und den Gegnerzug, bis zum Halten am Beginn des eigenen Zugs.
    3. Der Zug mit der besten Durchschnittsbewertung wird gespielt.

    Showdowns und Konter entscheidet weiterhin die GreedyBot-Logik.
    """
    name = "Lookahead"

    def __init__(self, width: int = 6, samples: int = 3, seed: int = 0, weights: dict | None = None):
        self.width, self.samples = width, samples
        self.w = {**WEIGHTS, **(weights or {})}
        self.rng = random.Random(seed)
        self.decisions = 0

    def choose(self, game: Game, actions):
        if len(actions) <= 1:
            return actions[0] if actions else Pass()
        p = game.active
        greedy = GreedyBot.choose(self, game, actions)
        uniq = {}
        for a in actions:
            uniq.setdefault(_action_key(a), a)
        cands = list(uniq.values())

        # 1-Schritt-Vorfilter
        scored = []
        for a in cands:
            g = game.clone()
            g.bots = [GreedyBot(), GreedyBot()]
            g.apply(a)
            scored.append((evaluate(g, p, self.w), a))
        scored.sort(key=lambda x: -x[0])
        short = [a for _, a in scored[:self.width]]
        for extra in (greedy, Pass()):
            if all(_action_key(extra) != _action_key(a) for a in short):
                short.append(extra)

        # Simulationen
        best, best_v = greedy, float("-inf")
        for a in short:
            total = 0.0
            for _ in range(self.samples):
                g = game.clone()
                g.determinize(p, self.rng)
                g.bots = [GreedyBot(), GreedyBot()]
                g.apply(a)
                total += (rollout_value(g, p, turn_over=isinstance(a, Pass), w=self.w) if g.winner is None
                          else evaluate(g, p, self.w))
            v = total / self.samples + (0.3 if a is greedy else 0.0)  # kleine Vorliebe für den bewährten Zug
            if v > best_v:
                best, best_v = a, v
        self.decisions += 1
        return best
