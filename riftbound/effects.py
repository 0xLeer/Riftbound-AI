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

@pat(r"(?:they|opponent) discards? (\d+)")
def _p(m): return ("opp_discard", {"n": int(m[1])})

@pat(r"^discard (\d+)")
def _p(m): return ("discard", {"n": int(m[1])})

@pat(r"channel (\d+) runes? exhausted")
def _p(m): return ("channel", {"n": int(m[1]), "exhausted": True})

@pat(r"channel (\d+) runes?")
def _p(m): return ("channel", {"n": int(m[1]), "exhausted": False})

@pat(r"ready up to (\d+) runes")
def _p(m): return ("ready_runes", {"n": int(m[1])})

@pat(r"do\s+this (\d+) times?: deal (\d+) to a unit")
def _p(m): return ("damage", {"n": int(m[2]), "count": int(m[1]), "who": "enemy"})

@pat(r"deal (\d+) to (?:each of )?up to (\w+) units")
def _p(m): return ("damage", {"n": int(m[1]), "count": _n(m[2]), "who": "enemy"})

@pat(r"deal (\d+) to each enemy unit|deal (\d+) to all enemy units")
def _p(m): return ("damage_all", {"n": int(m[1] or m[2])})

@pat(r"deal (\d+) to (?:an enemy unit|a unit|it|an enemy)")
def _p(m): return ("damage", {"n": int(m[1]), "count": 1, "who": "enemy"})

@pat(r"they deal damage equal to their mights to each other")
def _p(m): return ("fight", {})

@pat(r"give enemy units -(\d+) might")
def _p(m): return ("shrink_all", {"n": int(m[1])})

@pat(r"give (?:a unit|an enemy unit|it) -(\d+) might")
def _p(m): return ("shrink", {"n": int(m[1])})

@pat(r"give your other units \+(\d+) might|other friendly units (?:here )?have \+(\d+) might")
def _p(m): return ("pump_all", {"n": int(m[1] or m[2])})

@pat(r"give (?:a|another|a friendly|another friendly) unit \+(\d+) might this turn and another unit -(\d+) might")
def _p(m): return ("pump_shrink", {"n": int(m[1]), "m": int(m[2])})

@pat(r"give (?:a unit|a friendly unit|another friendly unit|another unit|the friendly unit|it) \+(\d+) might")
def _p(m): return ("pump", {"n": int(m[1])})

@pat(r"give (?:me|myself) \+(\d+) might")
def _p(m): return ("pump_self", {"n": int(m[1])})

@pat(r"give (?:a unit|a friendly unit) assault (\d+)")
def _p(m): return ("pump", {"n": int(m[1]), "attack_only": True})

@pat(r"buff (?:a|another|a friendly|another friendly) (?:friendly )?unit|buff me")
def _p(m): return ("buff", {})

@pat(r"stun (?:a unit|an enemy unit|it|an enemy unit here)|^stun$|stun a unit")
def _p(m): return ("stun", {})

@pat(r"each player kills one of their units")
def _p(m): return ("cull", {})

@pat(r"kill a unit(?: or gear)?(?: at a battlefield)?|kill an enemy unit")
def _p(m): return ("kill", {})

@pat(r"return a friendly unit and an enemy unit to their owners' hands")
def _p(m): return ("bounce_both", {})

@pat(r"return a unit at a battlefield with (\d+) might or less to its owner's hand")
def _p(m): return ("bounce", {"max_might": int(m[1])})

@pat(r"return (?:a unit at a battlefield|an enemy unit(?: there| here)?|a unit) to its owner's hand")
def _p(m): return ("bounce", {})

@pat(r"return a friendly unit(?: at a battlefield)? to its owner's hand")
def _p(m): return ("save", {})

@pat(r"move up to (\d+) friendly units to base")
def _p(m): return ("save", {"count": int(m[1])})

@pat(r"move an enemy unit|move up to one enemy unit|move an enemy unit at a different location")
def _p(m): return ("displace", {})

@pat(r"move a friendly unit and ready it")
def _p(m): return ("ready", {})

@pat(r"ready (?:a|another|a friendly|another friendly) (?:friendly )?unit|ready me|ready your units")
def _p(m): return ("ready", {"all": "your units" in m[0].lower()})

@pat(r"play (a|an|one|two|three|four) (ready )?(\d+) might [\w' ]*?unit tokens?(?: with temporary)?(?: to your base| here| there)?")
def _p(m):
    prm = {"count": _n(m[1]), "might": int(m[3]), "ready": bool(m[2]),
           "temporary": "temporary" in m[0].lower(), "here": m[0].lower().endswith(("here", "there"))}
    full = m.string.lower()
    if "sand soldier" in m[0].lower():
        prm["sand"] = True                       # Azir: Sand Soldiers haben WEAPONMASTER
    if "for each equipment you control" in full:
        prm["per"] = "equipment"                 # Arise!
    return ("tokens", prm)

@pat(r"then ready (two|three) of them")
def _p(m): return ("ready_tokens", {"n": _n(m[1])})

@pat(r"play (two|three|four|a) (ready )?(\d+) might")
def _p(m): return ("tokens", {"count": _n(m[1]), "might": int(m[3]), "ready": bool(m[2])})

@pat(r"play a gold gear token")
def _p(m): return ("gold", {})

@pat(r"^add (\d+|r)")
def _p(m): return ("gold", {})

@pat(r"(?:reveal|choose) [^.]*?and draw it|you may choose a card from among them and draw it")
def _p(m): return ("draw", {"n": 1})

@pat(r"take a turn after this one")
def _p(m): return ("extra_turn", {})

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


TRIGGERS = [
    (r"^when you play me or i attack,?", ["play", "attack"]),
    (r"^when you play (?:me|this)(?: from face down)?(?: on your turn)?(?: to a battlefield)?,?", ["play"]),
    (r"^when you play this or when you conquer here,?", ["play", "conquer"]),
    (r"^when (?:i|you) conquer(?: here)?,?", ["conquer"]),
    (r"^when i attack(?: or defend)?,?", ["attack"]),
    (r"^when i hold|^when you hold here", ["hold"]),
    (r"^when i move from a location,?", ["move_from"]),
    (r"^when i move(?: to a battlefield)?,?", ["move"]),
    (r"^when you play a spell,?", ["spell_cast"]),
    (r"^when i win a combat,?", ["win_combat"]),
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
    if re.search(r"I enter ready", text):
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
    elif re.search(r"Counter an enemy spell or ability that chooses", text):
        sc.counter = {"protect": True}
    elif re.search(r"Counter a spell", text):
        sc.counter = {}

    # Empower: "EMPOWER\n7" (Kosten) und "EMPOWERED\n[>] I have +7 Might"
    m = re.search(r"EMPOWER\s*\n?\s*—?\s*(\d*)(R*)\s*(?:\(|\n|$)", text)
    if m and (m[1] or m[2]):
        bonus = re.search(r"EMPOWERED\s*\n?\s*(?:\[>\])?\s*I have \+(\d+) Might", text)
        each = re.search(r"\+(\d+) Might for each time I'm EMPOWERED", text)
        times = re.search(r"EMPOWERED up to (\w+) times", text)
        if bonus or each:
            sc.static["empower"] = {"energy": int(m[1] or 0), "power": len(m[2]),
                                    "bonus": int((bonus or each)[1]),
                                    "max": _n(times[1]) if times else 1}

    # Erinnerungstext und Keyword-Zeilen entfernen
    body = re.sub(r"\([^)]*\)", "", text)
    lines = [l.strip() for l in body.split("\n")]
    pending_death = False
    for line in lines:
        clean = line.replace("[>]", "").replace("—", "").strip()
        if not clean:
            continue
        if re.fullmatch(r"[A-Z\- 0-9R]+", clean):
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
        for sentence in re.split(r"(?<=[.!])\s+|\.$|, then ", clean):
            sentence = re.sub(r"^(?:you may |if [^,]+, )", "", sentence.strip(), flags=re.I)
            if not sentence or sentence.lower().startswith(("as you play", "as an additional cost",
                                                              "choose a friendly unit and an enemy unit")):
                continue
            sc.sentences += 1
            effs = parse_sentence(sentence)
            static_hit = events == ["static"] and any(k in sc.static for k in
                                                       ("untargetable", "aura", "vex_stun", "play_to_enemy_bf",
                                                        "legion_discount", "enter_ready"))
            if effs or static_hit or sc.counter and "counter" in sentence.lower():
                sc.understood += 1
            else:
                sc.unparsed.append(sentence)
            for ev in events:
                if ev != "static":
                    sc.triggers.setdefault(ev, []).extend(e for e in effs if e[0] != "noop")
    if "Spell" in card.card_type and sc.counter is not None:
        sc.triggers.setdefault("resolve", [])
    return sc


def coverage(cards) -> float:
    """Durchschnittlich verstandener Textanteil (gewichtet nach Anzahl Sätze)."""
    tot = und = 0
    for c in cards:
        s = script_for(c)
        tot += s.sentences
        und += s.understood
    return und / tot if tot else 1.0
