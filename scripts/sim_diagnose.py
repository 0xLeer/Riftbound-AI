"""Simulator-Diagnose (#56): Wie viele Karteneffekte wirken in der Simulation wirklich?

Nur Analyse, keine Änderung an riftbound/. Das Skript spielt 20 Partien mit Top-Decks
(LookaheadBot, die 5 meistgespielten Legenden aus data/winrate_matrix.json, je ihr
bestplatziertes Turnierdeck, jedes Paar zweimal mit getauschten Plätzen) und protokolliert
dabei per Monkeypatch nur in der echten Partie (nicht in den Vorausrechnungen des Bots):

- Gelegenheiten: Ereignisse, bei denen eine Karte laut Kartentext etwas tun müsste.
  * Einheit/Ausrüstung: die Engine meldet ein Ereignis (ausgespielt, Angriff, Eroberung, Halten,
    Bewegen, Tod, Zauber gewirkt, ...); erwartet wird ein Effekt, wenn der Kartentext einen
    Auslöser für dieses Ereignis hat (eigene Text-Erkennung, unabhängig vom Parser).
  * Zauber und Ausrüstung beim Ausspielen: erwartet, wenn der Text Effekt-Sätze ohne Auslöser hat.
- Ausgelöst: Während die Engine die Effekte der Karte abarbeitet, wurde mindestens ein
  Effekt-Handler (`Game._fx_<art>`) wirklich aufgerufen. Ob der Effekt das Richtige tut (oder
  mangels Ziel nichts), prüft das Skript nicht (dafür gibt es das Gold-Set, #50): "ausgelöst"
  ist also eine Obergrenze. Gekonterte Zauber zählen weder als Gelegenheit noch als ausgelöst.
- Auslöser, die die Engine gar nicht als Ereignis meldet ("When I become exhausted", "When an
  opponent plays a unit", ...), können nicht als Gelegenheit erscheinen; sie werden getrennt
  als "nicht messbar" gezählt.
- Satz-Anteil: bei Zaubern ausgeführte Effekte je Effekt-Satz des Kartentexts (höchstens 1).

Nicht gemessen: statische Effekte (Auren, "Friendly units have ..."), aktivierte Fähigkeiten
(ob der Bot sie hätte nutzen sollen, ist nicht entscheidbar; gezählt wird nur, wie oft er es tut),
Legenden-Fähigkeiten.

Aufruf:
  python scripts/sim_diagnose.py              # -> results/sim_diagnose_<hash>.{json,md}
  python scripts/sim_diagnose.py --entwurf    # nur Konsole
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from riftbound.bots import LookaheadBot  # noqa: E402
from riftbound.cards import load_cards  # noqa: E402
from riftbound.effects import script_for  # noqa: E402
from riftbound.engine import Game, is_gear, is_spell, is_unit_card  # noqa: E402
from riftbound.meta import load_meta_decks  # noqa: E402

RESULTS = ROOT / "results"
N_LEGENDS = 5
SEED = 1

# Auslöser im Kartentext (eigene Erkennung, absichtlich nicht aus riftbound/effects.py übernommen)
TEXT_TRIGGERS = [
    ("play", r"\bwhen (?:you play (?:me|this)|i enter|this enters|i'm played)\b|\bwhen you play me or i attack\b"),
    ("attack", r"\bwhen i attack\b|\bor i attack\b|\bwhen one or more friendly units attack here\b"),
    ("conquer", r"\bwhen (?:i|you) conquer\b"),
    ("hold", r"\bwhen (?:i|you) hold\b"),
    ("move_from", r"\bwhen i move from\b"),
    ("move", r"\bwhen i move\b(?! from)|\bthe (?:first|second|third) time i move\b"),
    ("death", r"\bdeathknell\b|\bwhen i die\b|\bwhen this leaves the board\b"),
    ("spell_cast", r"\bwhen you play a spell\b"),
    ("win_combat", r"\bwhen i win a combat\b"),
    ("combat_end", r"\bwhen a combat that i was in ends\b"),
    ("empowered", r"\bwhen i become empowered\b"),
]
# Kosten einer aktivierten Fähigkeit vor dem Doppelpunkt ("exhaust:", "1R:", "Discard 1, 1R:");
# "Do this 2 times:" ist keine Fähigkeit.
ABILITY_COST = re.compile(r"^(?:\s|,|\d|R\b|exhaust\b|discard \d+|kill this|spend [\w ]+?|recycle [\w ]+?|pay [\w ]+?)+:", re.I)
GEAR_IMPERATIVE = re.compile(r"^(?:deal|draw|give|play|return|kill|stun|channel|ready|move|recall|buff|banish|look|"
                             r"reveal|discard|choose|attach|score|gain|add|counter)\b", re.I)
TRIGGER_START = re.compile(r"^(?:when|whenever|the (?:first|second|third) time|at the (?:start|end) of)\b", re.I)


def text_sentences(text: str) -> list[str]:
    body = re.sub(r"\([^)]*\)", "", text or "")
    out = []
    for line in body.split("\n"):
        line = re.sub(r"\s+", " ", line.replace("[>]", "").replace("→", "").replace("—", "")).strip()
        if not line or re.fullmatch(r"[A-Z][A-Z\- 0-9R]*", line):
            continue
        out += [s.strip(" .") for s in re.split(r"(?<=[.!])\s+", line) if s.strip(" .")]
    return out


def text_events(text: str) -> set[str]:
    low = (text or "").lower()
    return {ev for ev, rx in TEXT_TRIGGERS if re.search(rx, low)}


def sentence_kind(card, s: str) -> str:
    """Satzart: Auslöser, Fähigkeit, sofortiger Effekt (beim Ausspielen) oder statisch."""
    if TRIGGER_START.match(s) or re.search(r"\bdeathknell\b", s, re.I):
        return "ausloeser"
    if ABILITY_COST.match(s):
        return "faehigkeit"
    if is_spell(card) or (is_gear(card) and GEAR_IMPERATIVE.match(s)):
        if not re.match(r"^(?:as an additional|you may pay|if you paid|this costs|i cost)", s, re.I):
            return "sofort"
    return "statisch"


def resolve_sentences(card) -> int:
    """Sätze, die beim Ausspielen eines Zaubers oder einer Ausrüstung wirken müssen."""
    n = 0
    for s in text_sentences(card.text):
        if sentence_kind(card, s) != "sofort":
            continue
        if re.match(r"^(?:i |my |friendly units |your |other |while |this costs|i cost|as an additional|"
                    r"you may pay|if you paid)", s, re.I):
            continue
        n += 1
    return n


def has_handler(effs) -> int:
    return sum(1 for k, _ in effs if getattr(Game, f"_fx_{k}", None) is not None)


class Recorder:
    def __init__(self):
        self.game = None
        self.opp = Counter()            # (karte, ereignis) -> Gelegenheiten mit erwartetem Effekt
        self.fired = Counter()          # (karte, ereignis) -> davon ausgelöst
        self.extra = Counter()          # (karte, ereignis) -> ausgelöst, obwohl der Text nichts erwartet
        self.events = Counter()         # ereignis -> alle gemeldeten Ereignisse
        self.spell_sent = defaultdict(lambda: [0, 0])   # karte -> [Effekt-Sätze, ausgeführte Effekte] je Wirkung
        self.activations = Counter()
        self.plays = Counter()
        self.countered = Counter()      # gekonterte Zauber: weder Gelegenheit noch ausgelöst
        self.kind = {}
        self.fx = Counter()             # tatsächlich aufgerufene Effekt-Handler je Art
        self.exec = Counter()           # tatsächlich aufgerufene Handler je Quellkarte
        self.stack: list[str] = []      # Quellkarten der laufenden _resolve-Aufrufe

    def note(self, card, event, fired: bool):
        if card is None:
            return
        expected = event in text_events(card.text) if event != "resolve" else resolve_sentences(card) > 0
        key = (card.name, event)
        self.events[event] += 1
        if expected:
            self.opp[key] += 1
            self.fired[key] += bool(fired)
        elif fired:
            self.extra[key] += 1


REC: Recorder | None = None
_ORIG: dict = {}


def _live(game) -> bool:
    return REC is not None and game is REC.game


def install() -> None:
    """Zählwerk in Game einhängen (ohne aktiven Recorder reichen die Hüllen nur durch).

    "Ausgelöst" heißt: Während die Engine die Effekte dieser Karte abarbeitet (`_resolve` mit
    dieser Karte als Quelle), wird mindestens ein `_fx_`-Handler wirklich aufgerufen.
    """
    if _ORIG:
        return
    names = ["_trigger", "_gear_trigger", "play_card", "activate", "_resolve"] + \
        [n for n in dir(Game) if n.startswith("_fx_")]
    _ORIG.update({n: getattr(Game, n) for n in names})
    o = _ORIG

    def make_fx(name, fn):
        def wrapped(self, *args, **kw):
            if _live(self) and REC.stack:
                REC.exec[REC.stack[-1]] += 1
                REC.fx[name[4:]] += 1
            return fn(self, *args, **kw)
        return wrapped

    for n in names:
        if n.startswith("_fx_"):
            setattr(Game, n, make_fx(n, o[n]))

    def _resolve(self, p, effects, source, combat_bf, me=None):
        if not _live(self):
            return o["_resolve"](self, p, effects, source, combat_bf, me)
        REC.stack.append(source.name if source is not None else "?")
        try:
            return o["_resolve"](self, p, effects, source, combat_bf, me)
        finally:
            REC.stack.pop()

    def _trigger(self, u, event, loc):
        if not _live(self):
            return o["_trigger"](self, u, event, loc)
        before = REC.exec[u.card.name]
        res = o["_trigger"](self, u, event, loc)
        REC.note(u.card, event, REC.exec[u.card.name] > before)
        for g in u.gear:   # angelegte Ausrüstung läuft unter der Einheit als Quelle: Parser-Sicht
            REC.note(g.card, event, has_handler(g.script.on(event)) > 0)
        return res

    def _gear_trigger(self, p, event, loc):
        if not _live(self):
            return o["_gear_trigger"](self, p, event, loc)
        gears = [g for g in self.players[p].gear if g.loc == loc]
        before = {g.card.name: REC.exec[g.card.name] for g in gears}
        res = o["_gear_trigger"](self, p, event, loc)
        for g in gears:
            REC.note(g.card, event, REC.exec[g.card.name] > before[g.card.name])
        return res

    def play_card(self, p, a, combat_bf=None):
        if not _live(self):
            return o["play_card"](self, p, a, combat_bf)
        card = a.card
        before, countered = REC.exec[card.name], self.stats.get("countered", 0)
        ok = o["play_card"](self, p, a, combat_bf)
        if not ok:
            return ok
        done = REC.exec[card.name] - before
        REC.plays[card.name] += 1
        if is_spell(card):
            REC.kind[card.name] = "Zauber"
            if self.stats.get("countered", 0) > countered:
                REC.countered[card.name] += 1
                return ok
            REC.note(card, "resolve", done > 0)
            n = resolve_sentences(card)
            if n:
                REC.spell_sent[card.name][0] += n
                REC.spell_sent[card.name][1] += min(n, done)
        elif is_gear(card):
            REC.kind[card.name] = "Ausrüstung"
            REC.note(card, "resolve", done > 0)
        elif is_unit_card(card):
            REC.kind[card.name] = "Einheit"
        return ok

    def activate(self, p, a, combat_bf=None):
        ok = o["activate"](self, p, a, combat_bf)
        if ok and _live(self):
            src = next((s for s, _ in self._ability_sources(p) if s.uid == a.source_uid), None)
            REC.activations[src.card.name if src else "?"] += 1
        return ok

    Game._resolve, Game._trigger, Game._gear_trigger, Game.play_card, Game.activate = \
        _resolve, _trigger, _gear_trigger, play_card, activate


def uninstall() -> None:
    """Originale wiederherstellen (für Tests)."""
    for n, fn in _ORIG.items():
        setattr(Game, n, fn)
    _ORIG.clear()


def top_decks(n: int = N_LEGENDS):
    from matchups import load_real, matrix_key
    decks, _ = load_meta_decks(load_cards())
    rows, _, _ = load_real()
    by = defaultdict(list)
    for d in decks:
        by[matrix_key(d.legend.name)].append(d)
    legends = [k for k in sorted(rows, key=lambda k: -rows[k]["overall"]["n"]) if k in by][:n]
    return [min(by[k], key=lambda d: (d.info.get("place") or 99, -(d.info.get("players") or 0))) for k in legends]


def run(seed: int = SEED) -> dict:
    global REC
    install()
    decks = top_decks()
    REC = Recorder()
    games, winners = [], []
    k = 0
    for i, a in enumerate(decks):
        for b in decks[i + 1:]:
            for swap in (False, True):
                da, db = (b, a) if swap else (a, b)
                s = seed * 100_003 + k
                g = Game(da, db, seed=s)
                REC.game = g
                w = g.play([LookaheadBot(seed=s), LookaheadBot(seed=s + 1)])
                games.append((da.name, db.name))
                winners.append(w)
                k += 1
    REC.game = None
    return summarize(REC, decks, games, winners, seed)


def summarize(rec: Recorder, decks, games, winners, seed: int = SEED) -> dict:
    opp, fired = sum(rec.opp.values()), sum(rec.fired.values())
    by_event = {}
    for (card, ev), n in rec.opp.items():
        e = by_event.setdefault(ev, [0, 0])
        e[0] += n
        e[1] += rec.fired[(card, ev)]
    by_card = []
    cards = {c for c, _ in rec.opp} | {c for c, _ in rec.extra}
    for c in sorted(cards):
        o = sum(n for (cc, _), n in rec.opp.items() if cc == c)
        f = sum(rec.fired[(cc, ev)] for (cc, ev) in rec.opp if cc == c)
        x = sum(n for (cc, _), n in rec.extra.items() if cc == c)
        evs = sorted({ev for (cc, ev) in rec.opp if cc == c})
        by_card.append({"karte": c, "typ": rec.kind.get(c, "Einheit"), "ereignisse": evs, "gelegenheiten": o,
                        "ausgeloest": f, "quote": round(f / o, 3) if o else None, "ohne_textausloeser": x,
                        "gespielt": rec.plays.get(c, 0)})
    by_card.sort(key=lambda r: (-(r["gelegenheiten"] - r["ausgeloest"]), r["karte"]))
    sent_tot = sum(v[0] for v in rec.spell_sent.values())
    sent_exec = sum(v[1] for v in rec.spell_sent.values())
    played_cards = set(rec.plays)
    with_effect_text = {c for c, _ in rec.opp}
    never_fired = sorted(f"{c} ({ev}, 0/{n})" for (c, ev), n in rec.opp.items() if rec.fired[(c, ev)] == 0)
    kinds = Counter()
    unmodelled: set[str] = set()
    never_played = {}
    for d in decks:
        cnt = Counter(c.name for c in d.main + [d.champion])
        byname = {c.name: c for c in d.main + [d.champion]}
        for name, n in cnt.items():
            for snt in text_sentences(byname[name].text):
                k = sentence_kind(byname[name], snt)
                if k == "ausloeser" and not any(re.search(rx, snt.lower()) for _, rx in TEXT_TRIGGERS):
                    k = "ausloeser_nicht_messbar"
                    unmodelled.add(f"{name}: {snt}")
                kinds[k] += n
        never_played[d.name] = sorted(n for n in cnt if rec.plays.get(n, 0) == 0)
    tot_k = sum(kinds.values())
    return {
        "satzarten_in_decks": {k: {"saetze_kopien": v, "anteil": round(v / tot_k, 4)} for k, v in kinds.most_common()},
        "nie_gespielt_je_deck": never_played,
        "ausloeser_nicht_messbar": sorted(unmodelled),
        "gekonterte_zauber": sum(rec.countered.values()),
        "effektarten_ausgefuehrt": dict(rec.fx.most_common()),
        "partien": len(games), "bot": "lookahead", "seed": seed,
        "decks": [d.name for d in decks],
        "siege_erster_sitz": sum(1 for w in winners if w == 0),
        "gelegenheiten": opp, "ausgeloest": fired, "quote": round(fired / opp, 4) if opp else None,
        "ausgeloest_ohne_textausloeser": sum(rec.extra.values()),
        "je_ereignis": {ev: {"gelegenheiten": o, "ausgeloest": f, "quote": round(f / o, 4) if o else None}
                        for ev, (o, f) in sorted(by_event.items(), key=lambda x: -x[1][0])},
        "zauber_saetze": sent_tot, "zauber_saetze_ausgefuehrt": sent_exec,
        "zauber_satz_quote": round(sent_exec / sent_tot, 4) if sent_tot else None,
        "gespielte_karten": len(played_cards), "karten_mit_erwartetem_effekt": len(with_effect_text),
        "karten_nie_ausgeloest": never_fired,
        "aktivierungen": dict(rec.activations.most_common()),
        "je_karte": by_card,
    }


def markdown(res: dict) -> str:
    def p(x):
        return "–" if x is None else f"{100 * x:.0f} %"
    L = ["# Simulator-Diagnose: Wie viele Karteneffekte wirken?", "",
         f"Commit `{res.get('commit', '?')[:7]}` · {res.get('datum', '')} · {res['partien']} Partien, LookaheadBot, "
         f"Seed {res['seed']} · Decks: {', '.join(res['decks'])}.", "",
         "Die Simulation ist ein Forschungswerkzeug ohne Vorhersagekraft für Matchups (kreuzvalidiert). "
         "\"Ausgelöst\" heißt: Beim Abarbeiten der Karte wurde mindestens ein Effekt-Handler der Engine "
         "wirklich aufgerufen. Ob er das Richtige tut, misst das Gold-Set (#50); die Quote ist also eine "
         "**Obergrenze**. Auslöser, die die Engine nicht als Ereignis kennt, fehlen im Nenner (siehe unten).", "",
         "## Gesamt", "",
         f"- Gelegenheiten, bei denen der Kartentext einen Effekt verlangt: **{res['gelegenheiten']}**",
         f"- davon hat die Engine etwas ausgeführt: **{res['ausgeloest']} ({p(res['quote'])})**",
         f"- Zauber: {res['zauber_saetze_ausgefuehrt']} von {res['zauber_saetze']} Effekt-Sätzen ausgeführt "
         f"({p(res['zauber_satz_quote'])})",
         f"- ausgeführt, obwohl die Text-Erkennung keinen Auslöser sieht: {res['ausgeloest_ohne_textausloeser']}",
         f"- gekonterte Zauber (nicht gezählt): {res['gekonterte_zauber']}",
         f"- Karte/Ereignis-Paare ohne eine einzige Auslösung: {len(res['karten_nie_ausgeloest'])} "
         f"({', '.join(res['karten_nie_ausgeloest']) or 'keine'})", "",
         "## Je Ereignis", "", "| Ereignis | Gelegenheiten | ausgelöst | Quote |", "|---|---|---|---|"]
    for ev, v in res["je_ereignis"].items():
        L.append(f"| {ev} | {v['gelegenheiten']} | {v['ausgeloest']} | {p(v['quote'])} |")
    L += ["", "## Karten mit den meisten verpassten Effekten", "",
          "| Karte | Typ | Ereignisse laut Text | Gelegenheiten | ausgelöst | Quote |", "|---|---|---|---|---|---|"]
    for r in res["je_karte"][:25]:
        L.append(f"| {r['karte']} | {r['typ']} | {', '.join(r['ereignisse'])} | {r['gelegenheiten']} | "
                 f"{r['ausgeloest']} | {p(r['quote'])} |")
    L += ["", "## Was die Messung nicht abdeckt", "",
          "Effekt-Sätze der 5 Decks nach Art (gewichtet nach Kopien). Gemessen werden nur Auslöser und "
          "sofortige Effekte; statische Sätze (Auren, Bedingungen, Kostenänderungen) und Fähigkeiten nicht.", "",
          "| Satzart | Sätze × Kopien | Anteil |", "|---|---|---|"]
    names = {"ausloeser": "Auslöser (gemessen)", "ausloeser_nicht_messbar": "Auslöser ohne Engine-Ereignis (nicht messbar)",
             "sofort": "sofort beim Ausspielen", "statisch": "statisch", "faehigkeit": "Fähigkeit"}
    for k, v in res["satzarten_in_decks"].items():
        L.append(f"| {names.get(k, k)} | {v['saetze_kopien']} | {p(v['anteil'])} |")
    if res["ausloeser_nicht_messbar"]:
        L += ["", "Nicht messbare Auslöser: " + " · ".join(res["ausloeser_nicht_messbar"])]
    L += ["", "Karten der Decks, die in 20 Partien nie gespielt wurden: " + "; ".join(
        f"{d}: {len(v)}" for d, v in res["nie_gespielt_je_deck"].items()), "",
          "Ausgeführte Effektarten: " + ", ".join(f"{k} {v}" for k, v in list(res["effektarten_ausgefuehrt"].items())[:15])]
    if res["aktivierungen"]:
        L += ["", "## Aktivierte Fähigkeiten (vom Bot genutzt)", "",
              ", ".join(f"{k} {v}×" for k, v in res["aktivierungen"].items())]
    L.append("")
    return "\n".join(L)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Simulator-Diagnose (nur Analyse)")
    ap.add_argument("--entwurf", action="store_true", help="nur Konsole, keine Ergebnisdatei")
    a = ap.parse_args(argv)
    if not a.entwurf and git("status", "--porcelain", "--", "scripts", "riftbound", "data"):
        sys.exit("Ungespeicherte Änderungen in scripts/, riftbound/ oder data/: erst committen.")
    res = run()
    if a.entwurf:
        print(markdown(res))
        return 0
    short = git("rev-parse", "--short=7", "HEAD")
    res = {"commit": git("rev-parse", "HEAD"), "datum": dt.date.today().isoformat()} | res
    out = RESULTS / f"sim_diagnose_{short}.json"
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    out.with_suffix(".md").write_text(markdown(res), encoding="utf-8")
    print(markdown(res))
    print(f"-> {out.relative_to(ROOT)}, {out.with_suffix('.md').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
