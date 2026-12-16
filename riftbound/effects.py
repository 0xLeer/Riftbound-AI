"""Kartentexte in ausführbare Effekte übersetzen.

Statt jede Karte einzeln zu programmieren, zerlegt der Parser die Texte in
Auslöser ("When you play me", "When I conquer", "DEATHKNELL", ...) und Sätze,
und ordnet jedem Satz einen Basis-Effekt zu (Ziehen, Schaden, +Might, Stun,
Töten, Zurück auf die Hand, Token, Runen, Konter, ...).

Sätze, die keinem Muster entsprechen, werden ignoriert. Pro Karte wird
festgehalten, wie viel des Textes verstanden wurde (`Script.coverage`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

from .cards import Card

NUM = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}

# Keywords, die nur Zeitpunkt/Spielweise steuern
SPEED_KW = {"ACTION": "action", "REACTION": "reaction"}
STATIC_KW = {"TANK", "BACKLINE", "AMBUSH", "HIDDEN", "TEMPORARY", "DEPLOY", "EQUIP", "QUICK-DRAW",
             "DEFLECT", "GANKING", "ACCELERATE", "ASSAULT", "SHIELD", "VISION", "REPEAT", "UNIQUE"}


@dataclass
class Script:
    speed: str = "normal"                    # normal | action | reaction
    triggers: dict = field(default_factory=dict)   # event -> [(kind, params)]
    static: dict = field(default_factory=dict)
    counter: dict | None = None
    abilities: list = field(default_factory=list)   # aktivierbare Fähigkeiten (siehe parse_ability)
    sentences: int = 0
    understood: int = 0
    unparsed: list = field(default_factory=list)   # nicht verstandene Sätze (für den Abdeckungsbericht)

    @property
    def coverage(self) -> float:
        return 1.0 if self.sentences == 0 else self.understood / self.sentences

    def on(self, event: str) -> list:
        return self.triggers.get(event, [])


def _n(word: str) -> int:
    word = word.lower()
    return NUM.get(word, int(word) if word.isdigit() else 1)


# (regex, Funktion -> Effekt) – Reihenfolge ist wichtig (spezielle Muster zuerst)
PATTERNS: list[tuple[re.Pattern, callable]] = []


def pat(rx: str):
    def deco(fn):
        PATTERNS.append((re.compile(rx, re.I), fn))
        return fn
    return deco


@pat(r"its controller draws (\d+)")
def _p(m): return ("opp_draw", {"n": int(m[1])})

@pat(r"(?:^|\b)draw (\d+)")
def _p(m): return ("draw", {"n": int(m[1])})

@pat(r"discard (\d+), then draw (\d+)")
def _p(m): return ("loot", {"discard": int(m[1]), "draw": int(m[2])})

@pat(r"choose a non-unit card from it, and recycle that card")
def _p(m): return ("opp_strip", {"nonunit": True, "recycle": True})

@pat(r"choose a card from it, and they discard that card")
def _p(m): return ("opp_strip", {"nonunit": False, "recycle": False})

@pat(r"an additional \+(\d+) might this turn if it is the only unit you control there")
def _p(m): return ("pump_if_alone", {"n": int(m[1])})

@pat(r"(?:they|opponent) discards? (\d+)")
def _p(m): return ("opp_discard", {"n": int(m[1])})

@pat(r"^discard (\d+)")
def _p(m): return ("discard", {"n": int(m[1])})

@pat(r"channels? (\d+) runes? exhausted")
def _p(m): return ("channel", {"n": int(m[1]), "exhausted": True})

@pat(r"channels? (\d+) runes?")
def _p(m): return ("channel", {"n": int(m[1]), "exhausted": False})

@pat(r"ready up to (\d+) runes")
def _p(m): return ("ready_runes", {"n": int(m[1])})

@pat(r"do\s+this (\d+) times?: deal (\d+) to a unit")
def _p(m): return ("damage", {"n": int(m[2]), "count": int(m[1]), "who": "enemy"})

@pat(r"deal (\d+) to (?:each of )?up to (\w+) units")
def _p(m): return ("damage", {"n": int(m[1]), "count": _n(m[2]), "who": "enemy"})

@pat(r"deal (\d+) to each enemy unit|deal (\d+) to all enemy units")
def _p(m): return ("damage_all", {"n": int(m[1] or m[2])})

@pat(r"deal (\d+) to (?:up to one (?:other |enemy )?unit|an enemy unit|a unit|it|an enemy|them|that unit)")
def _p(m): return ("damage", {"n": int(m[1]), "count": 1, "who": "enemy"})

@pat(r"deal (\d+) to all units (at battlefields|in bases|at my battlefield)")
def _p(m): return ("damage_everyone", {"n": int(m[1]), "where": "here" if "my battlefield" in m[2].lower()
                                         else "bf" if "battlefield" in m[2].lower() else "base"})

@pat(r"kill all damaged enemy units here")
def _p(m): return ("kill_damaged", {})

@pat(r"deal damage equal to my might to all enemy units here")
def _p(m): return ("might_damage_all", {})

@pat(r"(?:deal|it deals) damage equal to (my|its) might to (?:an enemy unit|a unit)")
def _p(m): return ("might_damage", {"src": "me" if m[1].lower() == "my" else "friendly"})

@pat(r"they deal damage equal to their mights to each other")
def _p(m): return ("fight", {})

@pat(r"give enemy units( there| here)? -(\d+) might")
def _p(m): return ("shrink_all", {"n": int(m[2]), "here": bool(m[1])})

@pat(r"give (?:a unit|an enemy unit|it) -(\d+) might")
def _p(m): return ("shrink", {"n": int(m[1])})

@pat(r"give your ([a-z]+?)s \+(\d+) might this turn")
def _p(m): return ("pump_all", {"n": int(m[2]), "tag": m[1].title()})

@pat(r"give two friendly units each \+(\d+) might this turn")
def _p(m): return ("pump", {"n": int(m[1]), "count": 2})

@pat(r"give your other units \+(\d+) might|other friendly units (?:here )?have \+(\d+) might|give friendly units \+(\d+) might this turn")
def _p(m): return ("pump_all", {"n": int(m[1] or m[2] or m[3])})

@pat(r"give (?:a|another|a friendly|another friendly) unit \+(\d+) might this turn and another unit -(\d+) might")
def _p(m): return ("pump_shrink", {"n": int(m[1]), "m": int(m[2])})

@pat(r"give (?:a unit|a friendly unit|another friendly unit|another unit|the friendly unit|it) \+(\d+) might")
def _p(m): return ("pump", {"n": int(m[1])})

@pat(r"give one of them \+(\d+) might")
def _p(m): return ("pump", {"n": int(m[1])})

@pat(r"^empower something here$")
def _p(m): return ("empower_here", {})

@pat(r"^disempower it at end of turn$")
def _p(m): return ("noop", {})      # gehört zu empower_here (Engine nimmt es am Zugende zurück)

@pat(r"^return this to its owner's hand$")
def _p(m): return ("return_this", {})

@pat(r"give (?:me|myself) \+(\d+) might")
def _p(m): return ("pump_self", {"n": int(m[1])})

@pat(r"give (a unit|a friendly unit|it|me|friendly units there|friendly units here|your other units here) "
     r"((?:(?:ganking|tank|deflect|shield|assault)(?: \d+)?(?:,? and |, )?)+) this turn")
def _p(m):
    kws = {k.upper(): int(n or 1) for k, n in re.findall(r"(ganking|tank|deflect|shield|assault)(?: (\d+))?", m[2], re.I)}
    who = m[1].lower()
    return ("temp_kw", {"kws": kws, "who": "self" if who == "me" else "all" if "units" in who else "one"})

@pat(r"its controller plays a gold gear token")
def _p(m): return ("gold", {"opp": True})

@pat(r"^exhaust all friendly units$")
def _p(m): return ("exhaust_own", {})

@pat(r"give (?:a unit|a friendly unit) assault (\d+)")
def _p(m): return ("pump", {"n": int(m[1]), "attack_only": True})

@pat(r"buff up to (two|three|four) (?:other )?friendly units")
def _p(m): return ("buff", {"count": _n(m[1])})

@pat(r"buff (?:a|another|a friendly|another friendly) (?:friendly )?unit|buff me")
def _p(m): return ("buff", {})

@pat(r"stun (?:a unit|an enemy unit|it|an enemy unit here|an attacking (?:enemy )?unit)|^stun$|stun a unit|stun a friendly unit and an enemy unit at the same battlefield")
def _p(m): return ("stun", {})

@pat(r"kill it if it has (\d+) might or less")
def _p(m): return ("kill", {"max_might": int(m[1])})

@pat(r"kill (?:a|an enemy) gear(?: with energy cost (\d+) or less)?")
def _p(m): return ("kill_gear", {"max_energy": int(m[1]) if m[1] else 99})

@pat(r"return (?:a|an enemy) gear to its owner's hand")
def _p(m): return ("bounce_gear", {})

@pat(r"^blink (a|a friendly) unit to (the same location|any battlefield|base)$")
def _p(m): return ("blink", {"friendly_only": "friendly" in m[1].lower(),
                             "where": "base" if m[2].lower() == "base" else "same"})

@pat(r"^each player kills one of their gear$")
def _p(m): return ("cull_gear", {})

@pat(r"^return all units and gear to their owners' hands$")
def _p(m): return ("bounce_all", {})

@pat(r"^heal your units here$")
def _p(m): return ("heal_here", {})

@pat(r"kill any number of units at a battlefield with total might (\d+) or less")
def _p(m): return ("kill_total", {"n": int(m[1])})

@pat(r"deal (\d+) damage split among any number of enemy units")
def _p(m): return ("damage_split", {"n": int(m[1])})

@pat(r"^banish a unit with (\d+) might or less or a gear$")
def _p(m): return ("banish", {"max_might": int(m[1])})

@pat(r"^ready up to (\d+) units, gear, and/or runes$")
def _p(m): return ("ready_runes", {"n": int(m[1])})

@pat(r"^kill it$")
def _p(m): return ("kill", {})

@pat(r"^kill all units$")
def _p(m): return ("kill_all", {})

@pat(r"banish an enemy unit(?: at a battlefield)?(?: with (\d+) might or less)?")
def _p(m): return ("banish", {"max_might": int(m[1]) if m[1] else 99})

@pat(r"its owner places it on the top or bottom of their main deck")
def _p(m): return ("tuck", {})

@pat(r"each player kills one of their units")
def _p(m): return ("cull", {})

@pat(r"kill a unit(?: or gear)?(?: at a battlefield)?|kill an enemy unit")
def _p(m): return ("kill", {})

@pat(r"return (?:another|a) friendly unit and an enemy unit to their owners' hands")
def _p(m): return ("bounce_both", {})

@pat(r"return (?:another|a) unit at a battlefield with (\d+) might or less to its owner's hand")
def _p(m): return ("bounce", {"max_might": int(m[1])})

@pat(r"return (?:(?:a|another) unit at a battlefield|an enemy unit(?: there| here)?|a unit|a non-dragon unit) to its owner's hand")
def _p(m): return ("bounce", {})

@pat(r"return me to my owner's hand")
def _p(m): return ("return_self", {})

@pat(r"return a (unit|gear|spell)(?: or gear)? from your trash to your hand|return up to \d+ (unit)s from trashes to their owners' hands")
def _p(m): return ("regrow", {"type": (m[1] or m[2]).lower()})

@pat(r"play a unit (?:with cost |costing )?(?:no more than (\d+)[^,]*? )?from your trash")
def _p(m): return ("reanimate", {"max_energy": int(m[1]) if m[1] else 99})

@pat(r"play a unit from your hand to your base, ignoring its energy cost")
def _p(m): return ("cheat_unit", {})

@pat(r"play a spell from your trash with energy cost no more than (\d+), ignoring its energy cost")
def _p(m): return ("recast", {"max_energy": int(m[1])})

@pat(r"recycle that spell after you play it")   # gehört zu "recast", das den Zauber recycelt
def _p(m): return ("noop", {})

@pat(r"prevent the next (\d+) damage that would be dealt to it")
def _p(m): return ("prevent", {"n": int(m[1])})

@pat(r"the next time that unit would be dealt damage this turn, prevent it")
def _p(m): return ("prevent", {"n": 99})

@pat(r"when any unit takes damage this turn, kill it")
def _p(m): return ("decree", {})                  # Imperial Decree

@pat(r"its base might becomes (\d+) this turn")
def _p(m): return ("base_might", {"n": int(m[1])})

@pat(r"^(?:they )?burn (\d+)$")
def _p(m): return ("burn", {"n": int(m[1])})          # Gegner legt die obersten N Karten ab

@pat(r"^(?:friendly )?units (?:you play this turn )?enter ready(?: this turn)?$|^friendly units enter ready this turn$")
def _p(m): return ("enter_ready_turn", {})

@pat(r"double my might this turn")
def _p(m): return ("double_might", {"self": True})       # Vi - Hotheaded

@pat(r"move me to your base")
def _p(m): return ("recall_self", {})

@pat(r"kill all gear")
def _p(m): return ("kill_all_gear", {})                  # Thermo Beam

@pat(r"return all units with (\d+) might or less to their owners' hands")
def _p(m): return ("bounce_all", {"max_might": int(m[1]), "units_only": True})   # Angler Beast

@pat(r"each player discards their hand")
def _p(m): return ("wheel", {})                          # Invert Timeline (zieht danach)

@pat(r"^draws (\d+)$")
def _p(m): return ("noop", {})                           # gehört zu "wheel"

@pat(r"double (?:a|a friendly) unit's might this turn( and give it temporary)?")
def _p(m): return ("double_might", {"temporary": bool(m[1])})

@pat(r"reveal the top card of your main deck and draw it if it's (a gear|a unit|a spell|mighty), otherwise recycle it")
def _p(m): return ("reveal_draw", {"filter": m[1].lower().split()[-1]})

@pat(r"^(?:you )?score (\d+) points?$")
def _p(m): return ("score", {"n": int(m[1])})

@pat(r"return a friendly unit(?: at a battlefield)? to its owner's hand")
def _p(m): return ("save", {})

@pat(r"move up to (\d+) friendly units to base")
def _p(m): return ("save", {"count": int(m[1])})

@pat(r"swap the mights? of two units")
def _p(m): return ("swap_might", {})              # Switcheroo

@pat(r"move me to its location and it to my original location")
def _p(m): return ("swap_places", {})             # Tideturner

@pat(r"play a ready reflection unit token to your base")
def _p(m): return ("mirror", {})                  # Mirror Image (Kopie mit TEMPORARY)

@pat(r"^move (?:a friendly unit|it to a battlefield)$")
def _p(m): return ("move_friendly", {})

@pat(r"move any number of friendly units at a battlefield to their base")
def _p(m): return ("save", {"count": 9})

@pat(r"kill a friendly unit to give \+might equal to its might to another friendly unit")
def _p(m): return ("sac_pump", {})

@pat(r"it deals damage equal to its might split among enemy units")
def _p(m): return ("might_damage", {"src": "friendly"})

@pat(r"move (?:an|up to one) enemy unit to (?:this battlefield|here|that battlefield)")
def _p(m): return ("pull", {})

@pat(r"move an enemy unit|move up to one enemy unit|move an enemy unit at a different location|move a unit from a battlefield to its base")
def _p(m): return ("displace", {})

@pat(r"move a friendly unit and ready it")
def _p(m): return ("ready", {})

@pat(r"ready (?:a|another|a friendly|another friendly) (?:friendly )?(?:unit|mech)|ready me|ready your units")
def _p(m): return ("ready", {"all": "your units" in m[0].lower(), "self": m[0].lower() == "ready me"})

@pat(r"(?:play|create) (a|an|one|two|three|four) (ready )?(\d+) might [\w' ]*?unit tokens?(?: with temporary)?(?: to your base| here| there)?")
def _p(m):
    prm = {"count": _n(m[1]), "might": int(m[3]), "ready": bool(m[2]),
           "temporary": "temporary" in m[0].lower(), "here": m[0].lower().endswith(("here", "there"))}
    full = m.string.lower()
    if "sand soldier" in m[0].lower():
        prm["sand"] = True                       # Azir: Sand Soldiers haben WEAPONMASTER
    tag = re.search(r"\d+ might ([a-z]+) unit token", m[0].lower())
    if tag and not prm.get("sand"):
        prm["tag"] = tag[1].title()              # "3 Might Mech unit token" -> Typ Mech
    if "for each equipment you control" in full:
        prm["per"] = "equipment"                 # Arise!
    return ("tokens", prm)

@pat(r"then ready (two|three) of them")
def _p(m): return ("ready_tokens", {"n": _n(m[1])})

@pat(r"(?:play|create) (two|three|four|a) (ready )?(\d+) might")
def _p(m): return ("tokens", {"count": _n(m[1]), "might": int(m[3]), "ready": bool(m[2])})

@pat(r"(?:play|create) (two|three|four) gold gear tokens(?: exhausted)?")
def _p(m): return ("gold", {"count": _n(m[1])})

@pat(r"(?:play|create) a gold gear token")
def _p(m): return ("gold", {})

@pat(r"^add (\d+|r)")
def _p(m): return ("gold", {})

@pat(r"(?:reveal|choose) [^.]*?and draw it|you may choose a card from among them and draw it")
def _p(m): return ("draw", {"n": 1})

@pat(r"take a turn after this one")
def _p(m): return ("extra_turn", {})

@pat(r"repeat this gear's play effect")
def _p(m): return ("repeat_play", {})

@pat(r"^empower me$")
def _p(m): return ("empower_self", {})

@pat(r"gain (\d+) xp|reveal their hand|look at|predict|recycle the rest|put the rest|banish this|"
     r"you may play it|disempower|empower me|they can't move it|it can't move|can't be chosen this turn|"
     r"it can't be chosen")
def _p(m): return ("noop", {})


def parse_cost(cost: str) -> dict | None:
    """'1R, exhaust, Kill this' -> {'energy': 1, 'power': 1, 'exhaust': True, 'kill_self': True}"""
    c = {"energy": 0, "power": 0, "exhaust": False, "kill_self": False}
    for part in [x.strip() for x in cost.split(",") if x.strip()]:
        pl = part.lower()
        if pl == "exhaust":
            c["exhaust"] = True
        elif pl == "kill this":
            c["kill_self"] = True
        elif re.fullmatch(r"(\d*)(R*)", part):
            m = re.fullmatch(r"(\d*)(R*)", part)
            c["energy"] += int(m[1] or 0)
            c["power"] += len(m[2])
        elif pl.startswith(("recycle", "banish", "spend", "discard")):
            c["extra"] = pl          # Zusatzkosten, die wir nicht genau abbilden
        elif pl.startswith(("disempower", "exhaust a friendly")):
            return None
        else:
            return None
    return c


def parse_ability(line: str) -> dict | None:
    """Aktivierbare Fähigkeit 'KOSTEN: EFFEKT' (z. B. 'exhaust: REACTION — ADD R')."""
    if ":" not in line:
        return None
    cost, eff = line.split(":", 1)
    if len(cost) > 45 or "When" in cost or "While" in cost:
        return None
    c = parse_cost(cost)
    if c is None or not (c["exhaust"] or c["energy"] or c["power"] or c["kill_self"]):
        return None
    eff = re.sub(r"^\s*(?:ACTION|REACTION)\s*", "", eff.replace("—", " ")).strip()
    speed = "reaction" if "REACTION" in line else "action" if "ACTION" in line else "normal"
    if re.fullmatch(r"kill this\.?", eff.strip(), re.I):
        return {**c, "kill_self": True, "speed": speed, "effects": [], "sacrifice": True, "line": line.strip()}
    m = re.search(r"ADD (\d+)", eff)
    if m:
        return {**c, "add_energy": int(m[1]), "speed": speed, "effects": []}
    m = re.search(r"ADD (R+)", eff)
    if m:
        return {**c, "add_power": len(m[1]), "speed": speed, "effects": []}
    effects = []
    for sentence in re.split(r"(?<=[.!])\s+|\.$|, then ", eff):
        sentence = re.sub(r"^(?:you may |if [^,]+, )", "", sentence.strip(), flags=re.I)
        effects += [e for e in parse_sentence(sentence) if e[0] != "noop"]
    if not effects:
        return None
    return {**c, "speed": speed, "effects": effects}


def parse_sentence(s: str) -> list:
    s = s.strip(" .;:—-")
    if not s:
        return []
    found = []
    rest = s
    for rx, fn in PATTERNS:
        m = rx.search(rest)
        if m:
            found.append(fn(m))
            rest = rest[:m.start()] + " " + rest[m.end():]
    return found


# Statische Sätze: Satzmuster -> Schlüssel in Script.static, der die Wirkung trägt.
# Ein solcher Satz zählt nur als verstanden, wenn der Schlüssel auch gesetzt wurde.
STATIC_SENTENCES = [
    (r"can't be chosen by enemy spells", "untargetable"),
    (r"other friendly units (?:here )?have \+\d+ might", "aura"),
    (r"when an opponent plays a unit while i'm at a battlefield, stun it", "vex_stun"),
    (r"can be played to a battlefield", "play_to_enemy_bf"),
    (r"^i cost \d+ less", "legion_discount"),
    (r"i enter ready(?! if)", "enter_ready"),
    (r"^(?:if i would die, )?kill [\w' ]+ instead|^heal me, exhaust me, and recall me", "death_shield"),
    (r"^while i'm mighty, i have", "mighty_kw"),
    (r"^attach it to a unit you control", "equip"),
    (r"as an additional cost to play me$", "opt_cost"),
    (r"^this enters exhausted$", "enters_exhausted"),
    (r"^friendly units here have ", "here_kw"),
    (r"^while i'm empowered (?:\w+ times)?, i have ", "empowered_kw"),
    (r"^when you play your first card each turn, if i'm at a battlefield, your next card costs", "next_card_discount"),
    (r"as an additional cost to play me$", "opt_kill"),
    (r"^i have an additional \+\d+ might$", "attach_bonus"),
    (r"^ignore this spell's cost$", "buff_free"),
    (r"^any amount of your damage is enough to kill enemy units$", "deathtouch"),
    (r"^play me to an open battlefield$", "play_to_open"),
    (r"^i don't deal combat damage$", "no_combat"),
    (r"^(?:other friendly|your other) units here have (?:(?:deflect|ganking|shield|assault|tank)(?: \d+)?(?:, and |, | and )?)+$", "unit_here_kw"),
    (r"^other friendly units enter ready$", "others_enter_ready"),
    (r"^your [a-z]+?s (?:each )?have (?:(?:deflect|ganking|shield|assault|tank)(?: \d+)?(?:, and |, | and )?)+$", "tribe_kw"),
    (r"^your (?:[a-z]+?s|token units) have \+\d+ might(?: \(including me\))?$", "tribe_might"),
    (r"^your [a-z]+?s' energy costs are reduced by \d+, to a minimum of 1$", "tribe_discount"),
    (r"^i enter ready if you control another [a-z]+$", "enter_ready_if"),
    (r"^i must be assigned combat damage last$", "damage_last"),
    (r"^friendly units may be played to open battlefields$", "play_to_open_all"),
    (r"^this costs \d+ less if you've played a unit or gear to a battlefield this turn$", "self_discount"),
    (r"^i cost \d+ less for each (?:card you've played this turn|battlefield you've conquered this turn|of your mighty units|"
     r"exhausted unit you control|gear you control|card in your trash|card with my name in your trash)(?:, to a minimum of 1)?$", "self_discount"),
    (r"^friendly units have (?:(?:deflect|ganking|shield|assault|tank)(?: \d+)?(?:, and |, | and )?)+$", "all_kw"),
    (r"^a unit may have no more than one buff at a time$", "buff_rule"),
    (r"^your units have \+\d+ might$", "team_might"),
    (r"^your token units have (?:tank|deflect|ganking|assault|shield)$", "tribe_kw"),
    (r"^your tokens enter ready$", "tokens_ready"),
    (r"^while i'm at a battlefield, opponents can't score points$", "no_opp_score"),
    (r"^your deathknell effects trigger an additional time$", "deathknell_twice"),
    (r"^other buffed friendly units at my battlefield have \+\d+ might$", "buffed_aura"),
    (r"^when you play a unit, kill this$", "kill_on_unit_play"),
    (r"^i cost \d+ less to play from anywhere other than your hand$", "discount_not_hand"),
    (r"^this costs \d+ less if you control an? \w+$", "self_discount"),
    (r"^(?:this|i) costs? \d+ less$|energy cost is reduced by the highest might|"
     r"^this costs \d+ less if you control something that's empowered$", "self_discount"),
    (r"^i can be empowered up to|^i have \+\d+ might for each time i'm empowered|^i have \+\d+ might$", "empower"),
    (r"^i have (?:\+\d+ might)?(?:,? and |, )?(?:(?:deflect|ganking|shield|assault|tank)(?: \d+)?(?:, and |, | and )?)+$", "empowered_kw"),
    (r"^this ability costs \d+ less (?:for each rune you control|if you control \d+ or fewer runes)$", "empower"),
]

# Bedingte Might-Boni: (Satzmuster, Bedingung). Gruppe "n" = Bonus.
COND_MIGHT = [
    (r"^while i'm at a battlefield, i have \+(?P<n>\d+) might$", "at_bf"),
    (r"^i have \+(?P<n>\d+) might while i'm at a battlefield$", "at_bf"),
    (r"^while you have another unit here, i have \+(?P<n>\d+) might$", "other_here"),
    (r"^while there's a stunned enemy unit here, i have \+(?P<n>\d+) might$", "stunned_enemy_here"),
    (r"^i have \+(?P<n>\d+) might while i'm at a battlefield with exactly one other unit you control$",
     "exactly_one_other"),
    (r"^i have \+(?P<n>\d+) might for each token unit you control$", "per_token"),
    (r"^i have \+(?P<n>\d+) might while i'm attacking$|^while i'm attacking, i have \+(?P<n2>\d+) might$", "attacking"),
    (r"^i have \+(?P<n>\d+) might for each friendly gear$", "per_gear"),
    (r"^my might is increased by your points$", "per_point"),
    (r"^my might is increased by the number of cards in your trash$", "per_trash"),
    (r"^i have \+(?P<n>\d+) might for each other exhausted unit you control$", "per_exhausted_other"),
    (r"^while i'm buffed, i have an additional \+(?P<n>\d+) might$", "buffed"),
    (r"^while i'm attacking or defending alone, i have \+(?P<n>\d+) might$", "alone_bf"),
    (r"^while there are (?P<k>\d+) or more other friendly units and/or gear at my battlefield, i have \+(?P<n>\d+) might$",
     "crowd2"),
    (r"^i have \+(?P<n>\d+) might while i'm attacking with another unit$", "attacking_with_other"),
    (r"^i get \+(?P<n>\d+) might for each buffed friendly unit at my battlefield$", "per_buffed_here"),
    (r"^while you have (?P<k>\d+)\+ runes, i have \+(?P<n>\d+) might$", "runes"),
    (r"^i have \+(?P<n>\d+) might for each of your units with temporary at my battlefield$", "per_temp_here"),
    (r"^i have \+(?P<n>\d+) might for each other unit you control here with my name$", "per_name_here"),
    (r"^while there's a friendly gear with deploy at my battlefield, i have \+(?P<n>\d+) might$", "deploy_gear_here"),
]

# Kostensenkung der Karte selbst: (Muster im ganzen Text, Bedingung)
SELF_DISCOUNT = [
    (r"If an opponent's score is within (\d+) points of the Victory Score, this costs (\d+) less", "opp_near_win"),
    (r"This costs (\d+) less if you control something that's EMPOWERED", "own_empowered"),
    (r"This costs (\d+) less if you've played a unit or gear to a battlefield this turn", "played_to_bf"),
]

# Kostenzeilen von Keywords (EQUIP, EMPOWER): Parameter, keine Effektsätze
KEYWORD_COST_LINE = re.compile(r"^(?:spend \d+ xp|equip [\dR]+|[\dR]+(?: (?:or|/) [\dR]+)+|\d+\.|"
                               r"[\dR]+ or exhaust a friendly unit)\.?$", re.I)

TRIGGERS = [
    (r"^when you play me or i attack,?", ["play", "attack"]),
    (r"^when you play this or when you conquer here,?", ["play", "conquer"]),
    (r"^when you play (?:me|this)(?: from face down)?(?: on your turn)?(?: to a battlefield)?,?", ["play"]),
    (r"^when (?:i|this) enters?(?: from face down)?(?: on your turn)?(?: at a battlefield)?,?", ["play"]),  # Legacy-Wortlaut
    (r"^when (?:i|you) conquer(?: here)?,?", ["conquer"]),
    (r"^when i attack(?: or defend)?,?", ["attack"]),
    (r"^when i hold|^when you hold here,?", ["hold"]),
    (r"^when one or more friendly units attack here,?", ["attack"]),        # DEPLOY-Ausrüstung
    (r"^when i move from a location,?", ["move_from"]),
    (r"^when i move(?: to a battlefield)?,?", ["move"]),
    (r"^when you play a spell,?", ["spell_cast"]),
    (r"^when i win a combat,?", ["win_combat"]),
    (r"^when a combat that i was in ends,?", ["combat_end"]),
    (r"^when i become empowered,?", ["empowered"]),
    (r"^when this leaves the board,?", ["death"]),
]


@lru_cache(maxsize=None)
def script_for(card: Card) -> Script:
    sc = Script()
    text = card.text or ""
    # "STUN\na unit." / "BUFF\na friendly unit" wieder zu einem Satz zusammenfügen
    text = re.sub(r"\b(STUN|BUFF)\s*\n\s*(?=[a-z])", lambda m: m[1].lower() + " ", text)
    kws = set(re.findall(r"\b([A-Z][A-Z\-]{3,})\b", text))
    for kw, sp in SPEED_KW.items():
        if re.search(rf"(^|\n){kw}\b", text):
            sc.speed = sp if sc.speed != "reaction" else sc.speed
    for kw in STATIC_KW:
        if kw in kws:
            sc.static[kw.lower()] = True
    m = re.search(r"LEGION\s*\n?\s*—?\s*I cost (\d+) less", text)
    if m:
        sc.static["legion_discount"] = int(m[1])
    if re.search(r"can't be chosen by enemy spells", text):
        sc.static["untargetable"] = True
    if re.search(r"If I would die, kill [\w' ]+ instead", text):
        sc.static["death_shield"] = True          # Guardian Angel & Co.
    if re.search(r"When you choose or ready me, give me \+(\d+) Might", text):
        sc.static["chosen_pump"] = int(re.search(r"give me \+(\d+) Might", text)[1])
    m = re.search(r"While I'm MIGHTY, I have ([A-Z ,and]+)", text)
    if m:
        sc.static["mighty_kw"] = [k.strip() for k in re.split(r",| and ", m[1]) if k.strip()]
    if re.search(r"I enter ready(?! if)", text):
        sc.static["enter_ready"] = True
    if re.search(r"When an opponent plays a unit while I'm at a battlefield, STUN it", text):
        sc.static["vex_stun"] = True
    if re.search(r"can be played to a battlefield (?:where there are enemy units|you're attacking)", text):
        sc.static["play_to_enemy_bf"] = True
    m = re.search(r"Other friendly units have \+(\d+) Might", text)
    if m:
        sc.static["aura"] = int(m[1])
    m = re.search(r"Counter a spell that costs no more than (\d+)(?: and no more than (R+))?", text)
    if m:
        sc.counter = {"max_energy": int(m[1]), "max_power": len(m[2] or "R" * 9)}
    elif re.search(r"Counter a spell with Power cost R(R*) or more", text):
        sc.counter = {"min_power": 1 + len(re.search(r"Power cost R(R*)", text)[1])}
    elif re.search(r"Counter a spell with Power cost (\d+) or more", text):
        sc.counter = {"min_power": int(re.search(r"Power cost (\d+) or more", text)[1])}
    elif re.search(r"Counter an enemy spell or ability that chooses", text):
        sc.counter = {"protect": True}
    elif re.search(r"Counter (?:a|that) spell|\bcounter it\b", text):
        sc.counter = {}

    for rx, cond in SELF_DISCOUNT:
        m = re.search(rx, text)
        if m:
            nums = [int(x) for x in m.groups()]
            sc.static.setdefault("self_discount", []).append((cond, nums[-1], nums[0] if len(nums) > 1 else 0))
    if re.search(r"Energy cost is reduced by the highest Might among units you control", text):
        sc.static.setdefault("self_discount", []).append(("highest_might", 0, 0))
    m = re.search(r"(?:You may )?pay (\d*)(R*) as an additional cost to play me", text, re.I)
    if m and (m[1] or m[2]):
        sc.static["opt_cost"] = {"energy": int(m[1] or 0), "power": len(m[2])}
    m = re.search(r"When you play your first card each turn, if I'm at a battlefield, your next card costs (\d*)(R*) less", text)
    if m:
        sc.static["next_card_discount"] = {"energy": int(m[1] or 0), "power": len(m[2])}   # Astral Heron
    if re.search(r"You may kill a friendly unit or gear as an additional cost to play me", text):
        sc.static["opt_kill"] = True                                                       # Shimmering Swimmer
    m = re.search(r"Friendly units here have ((?:(?:GANKING|SHIELD|ASSAULT|TANK|DEFLECT)(?: \d+)?(?:, and |, | and )?)+)", text)
    if m:   # DEPLOY-Ausrüstung: Keywords für eigene Einheiten an ihrem Schlachtfeld
        sc.static["here_kw"] = {k: int(n or 1) for k, n in re.findall(r"([A-Z]+)(?: (\d+))?", m[1])}
    m = re.search(r"While I'm EMPOWERED (?:(\w+) times)?, I have ((?:(?:DEFLECT|GANKING|SHIELD|ASSAULT|TANK)(?: \d+)?(?:, and |, | and )?)+)", text)
    if m:   # Kayle: Keywords ab N-mal Empowered
        sc.static["empowered_kw"] = {"times": _n(m[1]) if m[1] else 1,
                                     "kws": {k: int(n or 1) for k, n in re.findall(r"([A-Z]+)(?: (\d+))?", m[2])}}
    for tag, kwl in re.findall(r"Your ([A-Z][a-z]+?)s (?:each )?have ((?:(?:DEFLECT|GANKING|SHIELD|ASSAULT|TANK)(?: \d+)?(?:, and |, | and )?)+)(?:\.|$|\s*\()", text):
        sc.static.setdefault("tribe_kw", []).append((tag, {k: int(n or 1) for k, n in re.findall(r"([A-Z]+)(?: (\d+))?", kwl)}))
    m = re.search(r"Your token units have (TANK|DEFLECT|GANKING|ASSAULT|SHIELD)", text)
    if m:   # Lillia
        sc.static.setdefault("tribe_kw", []).append(("__token__", {m[1]: 1}))
    if re.search(r"Your tokens enter ready", text):
        sc.static["tokens_ready"] = True                  # Renata Glasc
    if re.search(r"While I'm at a battlefield, opponents can't score points", text):
        sc.static["no_opp_score"] = True                  # Tianna Crownguard
    if re.search(r"Your DEATHKNELL effects trigger an additional time", text):
        sc.static["deathknell_twice"] = True              # Karthus
    m = re.search(r"Other buffed friendly units at my battlefield have \+(\d+) Might", text)
    if m:
        sc.static["buffed_aura"] = int(m[1])              # Lee Sin - Centered
    for tag, n in re.findall(r"Your ([A-Z][a-z]+?s|token units) have \+(\d+) Might", text):
        sc.static.setdefault("tribe_might", []).append(("__token__" if tag == "token units" else tag[:-1], int(n)))
    m = re.search(r"Your ([A-Z][a-z]+?)s' Energy costs are reduced by (\d+), to a minimum of 1", text)
    if m:
        sc.static["tribe_discount"] = (m[1], int(m[2]))   # Herald of Scales
    m = re.search(r"I enter ready if you control another ([A-Z][a-z]+)", text)
    if m:
        sc.static["enter_ready_if"] = m[1]                 # Direwing, Breakneck Mech
    m = re.search(r"(?:Other friendly|your other) units here have ((?:(?:DEFLECT|GANKING|SHIELD|ASSAULT|TANK)(?: \d+)?(?:, and |, | and )?)+)", text)
    if m:   # Captain Farron, Allay: Keywords für andere eigene Einheiten am selben Ort
        sc.static["unit_here_kw"] = {k: int(n or 1) for k, n in re.findall(r"([A-Z]+)(?: (\d+))?", m[1])}
    m = re.search(r"^Friendly units have ((?:(?:DEFLECT|GANKING|SHIELD|ASSAULT|TANK)(?: \d+)?(?:, and |, | and )?)+)", text, re.M)
    if m:   # Petricite Monument: Keywords für alle eigenen Einheiten
        sc.static["all_kw"] = {k: int(n or 1) for k, n in re.findall(r"([A-Z]+)(?: (\d+))?", m[1])}
    if re.search(r"A unit may have no more than one buff at a time", text):
        sc.static["buff_rule"] = True                      # Regelhinweis; Engine erlaubt ohnehin nur 1 Buff
    m = re.search(r"Your units have \+(\d+) Might\.(?: If I'm EMPOWERED, they have \+(\d+) Might instead)?", text)
    if m:   # Ephemeral Ward, Rage Amplifier: alle eigenen Einheiten stärker
        sc.static["team_might"] = (int(m[1]), int(m[2] or m[1]))
    if re.search(r"When you play a unit, kill this", text):
        sc.static["kill_on_unit_play"] = True              # Ephemeral Ward
    if re.search(r"I cost \d+ less to play from anywhere other than your hand", text):
        sc.static["discount_not_hand"] = True              # Sim spielt sie nur aus der Hand -> ohne Wirkung
    m = re.search(r"This costs (\d+) less if you control an? (\w+)", text)
    if m and m[2].lower() not in ("unit", "gear"):
        sc.static.setdefault("self_discount", []).append(("ctrl_tag:" + m[2].rstrip("s"), int(m[1]), 0))
    if re.search(r"Other friendly units enter ready", text):
        sc.static["others_enter_ready"] = True             # Magma Wurm
    for rx, cond in ((r"I cost (\d+) less for each card you've played this turn", "per_card_played"),
                     (r"I cost (\d+) less for each battlefield you've conquered this turn", "per_conquered"),
                     (r"I cost (\d+) less for each of your MIGHTY units", "per_mighty"),
                     (r"I cost (\d+) less for each exhausted unit you control", "per_exhausted"),
                     (r"I cost (\d+) less for each gear you control", "per_gear"),
                     (r"I cost (\d+) less for each card in your trash", "per_trash"),
                     (r"I cost (\d+) less for each card with my name in your trash", "per_name_trash")):
        m = re.search(rx, text, re.I)
        if m:
            sc.static.setdefault("self_discount", []).append((cond, int(m[1]), 0))
    if re.search(r"I don't deal combat damage", text):
        sc.static["no_combat"] = True                  # Ezreal - Dashing
    if re.search(r"I must be assigned combat damage last", text):
        sc.static["damage_last"] = True                # Caitlyn - Patrolling
    if re.search(r"You may play me to an open battlefield", text):
        sc.static["play_to_open"] = True               # Sneaky Deckhand, Ocean Drake
    if re.search(r"Friendly units may be played to open battlefields", text):
        sc.static["play_to_open_all"] = True           # Miss Fortune - Buccaneer
    if re.search(r"Any amount of your damage is enough to kill enemy units", text):
        sc.static["deathtouch"] = True                 # Elder Dragon
    if re.search(r"This enters exhausted", text):
        sc.static["enters_exhausted"] = True
    m = re.search(r"If this was attached to me this turn, I have an additional \+(\d+) Might", text)
    if m:
        sc.static["attach_bonus"] = int(m[1])          # Brutalizer: +N im Zug des Anlegens
    if re.search(r"you may spend a buff as an additional cost\. If you do, ignore this spell's cost", text):
        sc.static["buff_free"] = True                  # Call to Glory

    # Empower: "EMPOWER\n7" (Kosten) und "EMPOWERED\n[>] I have +7 Might"
    m = re.search(r"EMPOWER\s*\n?\s*—?\s*(\d*)(R*)(?: or [\dR]+)?\.?\s*(?:\(|\n|$|This ability costs)", text)  # "1 or R": Energie-Variante
    # "EMPOWERED\n[>] I have +2 Might and GANKING" / "I have DEFLECT and SHIELD 3": Keywords nur im Empowered-Zustand
    ekw = re.search(r"EMPOWERED\s*\n?\s*(?:\[>\])?\s*I have (?:\+\d+ Might)?(?:,? and |, )?"
                    r"((?:(?:DEFLECT|GANKING|SHIELD|ASSAULT|TANK)(?: \d+)?(?:, and |, | and )?)+)", text)
    if ekw and "empowered_kw" not in sc.static:
        sc.static["empowered_kw"] = {"times": 1, "kws": {k: int(n or 1) for k, n in re.findall(r"([A-Z]+)(?: (\d+))?", ekw[1])}}
    if m and (m[1] or m[2]):
        bonus = re.search(r"EMPOWERED\s*\n?\s*(?:\[>\])?\s*I have \+(\d+) Might", text)
        each = re.search(r"\+(\d+) Might for each time I'm EMPOWERED", text)
        times = re.search(r"EMPOWERED up to (\w+) times", text)
        on_emp = re.search(r"When I become EMPOWERED", text)
        if bonus or each or on_emp or ekw:
            sc.static["empower"] = {"energy": int(m[1] or 0), "power": len(m[2]),
                                    "bonus": int((bonus or each)[1]) if (bonus or each) else 0,
                                    "max": _n(times[1]) if times else 1}
            red = re.search(r"This ability costs (\d+) less (for each rune you control|if you control (\d+) or fewer runes)", text)
            if red:   # Frostcoat Mother / Grumpy Rockbear: -1 je Rune; Baccai Sandspinner: -3 bei <= 4 Runen
                sc.static["empower"]["reduce"] = (int(red[1]), int(red[3]) if red[3] else None)
    else:
        bonus = re.search(r"EMPOWERED\s*\n?\s*(?:\[>\])?\s*I have \+(\d+) Might", text)
        alt = re.search(r"EMPOWER\s*\n\s*—\s*(Kill a friendly unit|Discard 1|Discard a spell)\s*(?:\(|\n|$)", text)
        trig = re.search(r"When a combat that I was in ends, empower me", text)
        on_emp = re.search(r"When I become EMPOWERED", text)
        if (bonus or on_emp) and (alt or trig):
            # Empower ohne Energiekosten: Einheit opfern / Karte abwerfen (Grayback, Poro) oder Auslöser (Witness)
            cost = None if not alt else {"kill a friendly unit": "sac", "discard 1": "discard",
                                         "discard a spell": "discard_spell"}[alt[1].lower()]
            sc.static["empower"] = {"energy": 0, "power": 0, "bonus": int(bonus[1]) if bonus else 0, "max": 1,
                                    "alt": cost or "trigger"}

    for sent in re.split(r"(?<=[.!])\s+|\n", re.sub(r"\([^)]*\)", "", text)):
        sent = sent.replace("[>]", "").strip(" .").lower()
        for rx, cond in COND_MIGHT:
            m = re.match(rx, sent)
            if m:
                gd = m.groupdict()
                c2 = f"runes{gd['k']}" if cond == "runes" else cond
                sc.static.setdefault("cond_might", []).append((c2, int(gd.get("n") or gd.get("n2") or 1)))
                break

    # Erinnerungstext und Keyword-Zeilen entfernen
    body = re.sub(r"\([^)]*\)", "", text)
    lines = [l.strip() for l in body.split("\n")]
    pending_death = False
    prev_kw = None
    for line in lines:
        clean = re.sub(r"\s+", " ", line.replace("[>]", "").replace("→", "").replace("—", "")).strip().lstrip(", ")
        if clean.lower() in ("ganking", "hidden", "tank", "deflect"):
            clean = clean.upper()                         # Keyword in gemischter Schreibweise
        if not clean:
            continue
        if prev_kw == "EMPOWER" and re.fullmatch(r"kill a friendly unit|discard 1|discard a spell", clean, re.I):
            prev_kw = None
            continue        # alternative Empower-Kosten, keine Effektzeile
        prev_kw = clean
        if re.fullmatch(r"[A-Z\- 0-9R]+", clean) or KEYWORD_COST_LINE.match(clean):
            if "DEATHKNELL" in clean:
                pending_death = True
            continue
        if clean.startswith("DEATHKNELL"):
            pending_death = True
            clean = clean[len("DEATHKNELL"):].strip(" —")
        ab = parse_ability(clean)
        if ab is not None:
            sc.abilities.append(ab)
            sc.sentences += 1
            sc.understood += 1
            continue
        clean = re.sub(r"^(?:ACTION|REACTION|HIDDEN|LEGION)\s*", "", clean)
        events = None
        if pending_death:
            events, pending_death = ["death"], False
        for rx, ev in TRIGGERS:
            m = re.match(rx, clean, re.I)
            if m:
                events = ev
                clean = clean[m.end():].strip(" ,")
                break
        if events is None:
            if "Spell" in card.card_type:
                events = ["resolve"]
            elif "Gear" in card.card_type and re.match(r"(Deal|Give|Draw|Play|Return|Kill|Stun)", clean):
                events = ["resolve"]
            else:
                events = ["static"]
        clean = re.sub(r"you may choose a unit in your trash with Energy cost no more than (\d+) and Power cost no more than R+\. "
                       r"Play it to your base, ignoring its cost", r"play a unit with cost no more than \1 from your trash",
                       clean, flags=re.I)
        clean = re.sub(r"Banish (a|a friendly) unit, then (?:its owner )?plays? it to (the same location|any battlefield|base), "
                       r"ignoring its cost", lambda m: f"blink {m[1].lower()} unit to {m[2]}", clean, flags=re.I)
        clean = re.sub(r"reveal the top card of your Main Deck\. If it's (a gear|a unit|a spell|MIGHTY), draw it\. Otherwise, recycle it",
                       r"reveal the top card of your Main Deck and draw it if it's \1, otherwise recycle it", clean, flags=re.I)
        clean = re.sub(r"(Play a ready Reflection unit token to your base)\. It becomes a copy of that unit\. Give it TEMPORARY",
                       r"\1 as a temporary copy of that unit", clean, flags=re.I)
        clean = re.sub(r"(Double a friendly unit's Might this turn)\. Give it TEMPORARY", r"\1 and give it TEMPORARY",
                       clean, flags=re.I)
        prelude = None      # "Choose a unit." – Zielwahl, deren Wirkung im nächsten Satz steht
        for sentence in re.split(r"(?<=[.!])\s+|\.$|, then ", clean):
            if_paid = bool(re.match(r"(?:you may )?if you paid the additional cost", sentence.strip(), re.I))
            sentence = re.sub(r"^(?:you may |if [^,]+, )", "", sentence.strip(), flags=re.I)
            if re.fullmatch(r"\d+\.?", sentence) and "empower" in sc.static:
                continue        # Empower-Kosten "12. This ability costs ..."
            if not sentence or sentence.lower().startswith(("as you play", "as an additional cost",
                                                              "choose a friendly unit and an enemy unit")):
                continue
            sc.sentences += 1
            effs = parse_sentence(sentence)
            if if_paid and ("opt_cost" in sc.static or "opt_kill" in sc.static):
                effs = [(k, {**prm, "if_paid": True}) for k, prm in effs]
            low = sentence.lower().strip(" .")
            if not effs and prelude is None and re.match(r"^choose (?:an?|up to one|another|one) [^.]*$", low):
                prelude = sentence
                continue
            static_hit = any(key in sc.static and re.search(rx, low) for rx, key in STATIC_SENTENCES) or \
                any(re.match(rx, low) for rx, _ in COND_MIGHT)
            counter_hit = sc.counter is not None and "counter" in low
            ok = bool(effs) or static_hit or counter_hit
            if ok:
                sc.understood += 1
            else:
                sc.unparsed.append(sentence)
            if prelude is not None:
                if ok:
                    sc.understood += 1      # die Zielwahl gehört zum verstandenen Effekt
                else:
                    sc.unparsed.insert(len(sc.unparsed) - 1, prelude)
                prelude = None
            for ev in events:
                if ev != "static":
                    sc.triggers.setdefault(ev, []).extend(e for e in effs if e[0] != "noop")
        if prelude is not None:
            sc.unparsed.append(prelude)
    if "Spell" in card.card_type and sc.counter is not None:
        sc.triggers.setdefault("resolve", [])
    for ab in [a for a in sc.abilities if a.get("sacrifice")]:
        # "R, exhaust: Kill this" – Wirkung sind die Effekte beim Verlassen des Spielfelds
        ab["effects"] = list(sc.on("death"))
        if not ab["effects"]:
            sc.abilities.remove(ab)
            sc.understood -= 1
            sc.unparsed.append(ab["line"])
    return sc


def coverage(cards) -> float:
    """Durchschnittlich verstandener Textanteil (gewichtet nach Anzahl Sätze)."""
    tot = und = 0
    for c in cards:
        s = script_for(c)
        tot += s.sentences
        und += s.understood
    return und / tot if tot else 1.0
