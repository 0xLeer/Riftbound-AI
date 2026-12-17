"""Karten bewerten ohne Simulation (#51).

Frage: Lässt sich aus Kartentext und Kosten vorhersagen, wie oft eine neue Karte
in Turnierdecks gespielt wird, bevor es Turniere mit ihr gibt?

Vorgehen (ohne Engine, nur Kartendaten und echte Turnierlisten):

1. Effizienz-Kurve: Auf den Karten der älteren Sets (alles außer dem neuesten Set)
   werden die Kosten (Energie + Power) per Ridge-Regression auf die Effekte
   zurückgeführt: Might, Karten ziehen, Schaden, Entfernen, Schlüsselwörter, ...
   Der Koeffizient eines Effekts ist sein Preis in Kosten-Punkten; der Kehrwert ist
   der Wert pro Kosten-Punkt. Effizienz-Überschuss einer Karte = erwartete Kosten
   laut Kurve − tatsächliche Kosten (positiv = billiger als üblich).
2. Spielrate (Zielgröße): Anteil der Turnierdecks, die die Karte spielen könnten
   (Domänen der Legende passen, Signature-Karten nur für ihren Champion), und sie
   im Hauptdeck oder als Champion führen. Quelle: data/meta_decks.json.
3. Bewertungsmodell: Ridge-Regression der Spielrate auf Effizienz-Überschuss,
   Kosten, Typ, Seltenheit und Effekt-Merkmale, trainiert nur auf Karten älterer
   Sets. Die Regularisierung wird per Leave-one-set-out über die älteren Sets
   gewählt, ohne das neueste Set anzusehen.
4. Test auf dem neuesten Set (Radiance): Spearman der Vorhersage mit der echten
   Spielrate, verglichen mit der Baseline Might/Kosten. Bootstrap über die Karten
   (2000 Ziehungen, Seed 1) gibt ein 95-%-Intervall für die Differenz.

Vorab festgelegtes Kriterium "Baseline klar geschlagen": Die untere Grenze des
95-%-Intervalls der Differenz (Modell − Baseline) liegt über 0, und zwar für alle
Karten des neuesten Sets UND für dessen Einheiten allein (dort ist Might/Kosten
überhaupt erst aussagekräftig). Die erste Auswertung auf dem neuesten Set zählt.

Einschränkung: Turnierlisten gibt es im Repo nur aus dem Radiance-Meta (nach dem
Bann vom 23.11.2026). "Ältere Sets" heißt deshalb: Spielrate der Karten älterer
Sets im aktuellen Meta, nicht Turnierdecks aus früheren Meta-Phasen. Gebannte
Karten werden ausgelassen.

Aufruf:
  python scripts/karten_bewertung.py            # volle Auswertung -> results/karten_bewertung_<hash>.{json,md}
  python scripts/karten_bewertung.py --nur-cv   # nur Leave-one-set-out auf älteren Sets, neuestes Set bleibt verdeckt
  python scripts/karten_bewertung.py --entwurf  # wie --nur-cv, auch bei ungespeichertem Stand (neuestes Set bleibt verdeckt)

Das neueste Set wird nur im vollen Lauf ausgewertet, und der schreibt immer eine Ergebnisdatei
mit Commit-Hash; ein zweiter Lauf auf demselben Stand bricht ab.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import random
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARDS_FILE = ROOT / "data" / "playriftbound-cards.json"
DECKS_FILE = ROOT / "data" / "meta_decks.json"
SETS_FILE = ROOT / "data" / "sets.json"
RESULTS = ROOT / "results"

MAIN_SECTIONS = ("champion", "unit", "gear", "spell")
PLAYABLE_TYPES = {"unit", "spell", "gear"}
RARITY_RANK = {"common": 0, "uncommon": 1, "rare": 2, "epic": 3}
# Set-Gruppen für Leave-one-set-out: Proving Grounds ist ein Starter-Ableger von Origins.
SET_GROUP = {"OGS": "OGN"}

# Bannliste Standard, Stand 16.12.2026 (riftbound.gg/rules/banned-cards, offizielle
# Ankündigung vom 13.11.2026, gültig ab 23.11.2026). Gebannte Karten haben im Meta
# Spielrate 0, ohne dass das etwas über ihre Stärke sagt.
BANNED = {
    "Baited Hook", "Dazzling Aurora", "Scrapheap", "Zhonya's Hourglass",
    "Called Shot", "Fight or Flight", "Stacked Deck",
    "Brynhir Thundersong", "Draven - Vanquisher", "Ekko - Recurrent", "Nocturne - Horrifying",
    "Rhasa the Sunderer", "Riven - Broken Blade", "Stealthy Pursuer", "Stellacorn Herder",
}

_TAG = re.compile(r"<[^>]+>")
_REMINDER = re.compile(r"\([^)]*\)")
_NUM_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


def key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def clean(text: str | None) -> str:
    t = html.unescape(_TAG.sub(" ", text or ""))
    t = _REMINDER.sub(" ", t)
    t = re.sub(r":rb_might:", " might ", t)
    t = re.sub(r":rb_[a-z_0-9]+:", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _n(word: str) -> int:
    w = word.lower()
    return int(w) if w.isdigit() else _NUM_WORDS.get(w, 1)


# ---------------------------------------------------------------- Merkmale

# Schlüsselwörter in eckigen Klammern: (Name im Text, Merkmal, hat Zahl)
KEYWORDS = [
    ("Assault", "assault", True), ("Shield", "shield", True), ("Deflect", "deflect", True),
    ("Tank", "tank", False), ("Ganking", "ganking", False), ("Accelerate", "accelerate", False),
    ("Hidden", "hidden", False), ("Legion", "legion", False), ("Deathknell", "deathknell", False),
    ("Deploy", "deploy", False), ("Ambush", "ambush", False), ("Reaction", "reaction", False),
    ("Action", "action", False), ("Temporary", "temporary", False), ("Vision", "vision", False),
    ("Predict", "predict", True), ("Level", "level", True), ("Weaponmaster", "weaponmaster", False),
    ("Equip", "equip", False), ("Mighty", "mighty", False), ("Backline", "backline", False),
    ("Hunt", "hunt", True), ("Quick-Draw", "quickdraw", False), ("Empower", "empower", False),
    ("Flow", "flow", False), ("Repeat", "repeat", False), ("Show Off", "showoff", False),
    ("Unique", "unique", False), ("Stun", "stun", False), ("Buff", "buff", False),
    ("Add", "add", False), ("Disarm", "disarm", True), ("Burn", "burn", True),
]

# Effekte aus dem Fließtext: (Merkmal, Muster, Wert aus Gruppe 1 oder 1)
EFFECTS = [
    ("draw", r"\bdraw (\d+|a|an|one|two|three)\b"),
    ("damage", r"\bdeal (\d+) (?:damage|might|to)"),
    ("kill", r"\bkill (?:a|an|any|target|up to|all|each|another)?\s*(?:\w+\s){0,3}?(?:unit|units|gear)"),
    ("banish", r"\bbanish (?:a|an|any|target|all)"),
    ("bounce", r"\breturn (?:a|an|another|target|any|that|up to)?\s*(?:\w+\s){0,3}?(?:unit|units|gear)? ?to (?:its|their) owner'?s?'? hand"),
    ("recall", r"\brecall\b"),
    ("move", r"\bmove (?:a|an|any|up to|another|target|it|me|them|all)\b"),
    ("channel", r"\bchannel (\d+|a|an|one|two)"),
    ("token", r"\bplay (?:a|an|one|two|three|\d+) [^.]*?token"),
    ("counter", r"\bcounter (?:a|an|target)"),
    ("ready", r"\bready (?:a|an|me|it|your|up to|another|target|all)"),
    ("might_plus", r"\+(\d+) might"),
    ("might_minus", r"-(\d+) might"),
    ("score", r"\bscore (\d+|a|an|one) points?"),
    ("recycle", r"\brecycle\b"),
    ("discard", r"\bdiscard (\d+|a|an|one|two)"),
    ("cost_reduce", r"\bcosts? (?:\w+ ){0,3}(?:less|reduced)|reduce (?:its|the|my) cost"),
    ("each_enemy", r"\b(?:each|all) (?:enemy|enemies|units)\b"),
]

MAX_EFFECTS = {"draw", "damage"}

FEATURE_NAMES = (
    ["might"]
    + [f"kw_{f}" for _, f, _ in KEYWORDS]
    + [f"fx_{f}" for f, _ in EFFECTS]
    + ["is_unit", "is_spell", "is_gear", "is_champion", "is_signature", "n_domains", "power", "words"]
)

# Merkmale für die Effizienz-Kurve (Preis in Kosten-Punkten). Die Kurve wird je
# Kartentyp getrennt gerechnet; Typ, Länge und Domänenzahl sind kein Effekt, den man bezahlt.
CURVE_FEATURES = [f for f in FEATURE_NAMES
                  if f not in ("power", "words", "n_domains", "is_unit", "is_spell", "is_gear")]


def features(card: dict) -> dict[str, float]:
    k = id(card)
    if k not in _FEATURE_CACHE:
        _FEATURE_CACHE[k] = (card, _features(card))
    return _FEATURE_CACHE[k][1]


_FEATURE_CACHE: dict[int, tuple[dict, dict[str, float]]] = {}


def _features(card: dict) -> dict[str, float]:
    text = clean(card.get("text"))
    low = text.lower()
    f = {n: 0.0 for n in FEATURE_NAMES}
    f["might"] = float(card.get("might") or 0)
    for name, feat, has_num in KEYWORDS:
        for m in re.finditer(r"\[" + re.escape(name) + r"(?:\s+(\d+))?\]", text):
            f[f"kw_{feat}"] += float(m.group(1)) if (has_num and m.group(1)) else 1.0
    for feat, pat in EFFECTS:
        for m in re.finditer(pat, low):
            v = float(_n(m.group(1))) if m.groups() and m.group(1) else 1.0
            # Schaden und Ziehen: größter Wert statt Summe, weil Texte oft Alternativen nennen
            # ("Deal 2 ... If ..., deal 4 to it instead").
            f[f"fx_{feat}"] = max(f[f"fx_{feat}"], v) if feat in MAX_EFFECTS else f[f"fx_{feat}"] + v
    types = [card_type(card)]
    sup = card.get("supertype") or []
    f["is_unit"] = float("unit" in types)
    f["is_spell"] = float("spell" in types)
    f["is_gear"] = float("gear" in types)
    f["is_champion"] = float("champion" in sup)
    f["is_signature"] = float("signature" in sup)
    f["n_domains"] = float(len(card.get("domains") or []))
    f["power"] = float(card.get("power") or 0)
    f["words"] = float(len(text.split()))
    return f


def cost(card: dict) -> float:
    return float((card.get("energy") or 0) + (card.get("power") or 0))


def might_per_cost(card: dict) -> float:
    """Baseline: Might / Kosten. Zauber haben 0; Ausrüstung zählt mit ihrem Might-Bonus."""
    return float(card.get("might") or 0) / max(cost(card), 1.0)


# ---------------------------------------------------------------- Daten

def card_type(card: dict) -> str | None:
    """Kartentyp; einige Radiance-Karten haben im Galerie-Export keinen Typ.

    Dann: mit Might -> Einheit, mit Erschöpfen-Fähigkeit oder [Equip] -> Ausrüstung,
    sonst Zauber. Karten ohne Energiekosten (Regel-Hilfskarten) -> None.
    """
    types = [t for t in (card.get("type") or []) if t in PLAYABLE_TYPES]
    if types:
        return types[0]
    if card.get("type") or card.get("energy") is None:
        return None
    raw = card.get("text") or ""
    if "[Equip]" in raw or "[Quick-Draw]" in raw:
        return "gear"  # Ausrüstung mit Might-Bonus (z. B. Protector's Shield) zuerst
    if card.get("might") is not None:
        return "unit"
    if ":rb_exhaust:" in raw:
        return "gear"
    return "spell"


def full_name(card: dict) -> str:
    return card["name"] + (f" - {card['subtitle']}" if card.get("subtitle") else "")


def load_cards(path: Path = CARDS_FILE) -> list[dict]:
    """Spielbare Karten (Einheit, Zauber, Ausrüstung), eine Zeile je Karte.

    Showcase-/Alternativ-Drucke werden zusammengefasst; Set ist der früheste Druck.
    """
    raw = json.loads(path.read_text(encoding="utf-8"))["cards"]
    sets = [s["id"] for s in json.loads(SETS_FILE.read_text(encoding="utf-8"))]
    order = {s: i for i, s in enumerate(sets)}
    best: dict[str, dict] = {}
    for c in raw:
        if card_type(c) is None:
            continue
        if "token" in (c.get("supertype") or []):
            continue
        k = key(full_name(c))
        old = best.get(k)
        rank = (c.get("rarity") == "showcase", order.get(c.get("set"), 99))
        if old is None or rank < (old.get("rarity") == "showcase", order.get(old.get("set"), 99)):
            best[k] = c
    out = []
    for c in best.values():
        if c.get("rarity") == "showcase":
            continue  # nur als Showcase-Druck bekannt: Seltenheit unklar, sehr selten
        if full_name(c) in BANNED:
            continue
        if not c.get("domains"):
            # Galerie-Export ohne Domänen (11 Radiance-Karten, Stand 14.12.2026): die Karte
            # sähe farblos und für jedes Deck spielbar aus, Spielrate und n_domains wären falsch.
            continue
        out.append(c)
    return out


def legend_index(path: Path = CARDS_FILE) -> dict[str, dict]:
    """'Evelynn, Agony's Embrace' -> Legendenkarte (Name in der Galerie ist nur der Titel)."""
    raw = json.loads(path.read_text(encoding="utf-8"))["cards"]
    return {key(t + c["name"]): c for c in raw if "legend" in (c.get("type") or []) for t in (c.get("tags") or [])}


def play_rates(cards: list[dict], decks: list[dict], legends: dict[str, dict]) -> dict[str, tuple[int, int]]:
    """Karte -> (Decks mit der Karte, Decks, die sie spielen könnten)."""
    deck_info = []
    for d in decks:
        s = d.get("sections") or {}
        if not s.get("legend"):
            continue
        leg = legends.get(key(s["legend"][0][1]))
        if leg is None:
            continue
        names = {key(n) for sec in MAIN_SECTIONS for _, n in (s.get(sec) or [])}
        deck_info.append((set(leg.get("domains") or []), {key(t) for t in leg.get("tags") or []}, names))
    out = {}
    for c in cards:
        doms = set(c.get("domains") or [])
        sig = "signature" in (c.get("supertype") or [])
        k1, k2 = key(full_name(c)), key(c["name"] + ", " + (c.get("subtitle") or ""))
        if sig:
            k2 = key(c["name"])  # Signature-Karten: Untertitel ist der Champion, Decklisten nennen nur den Namen
        has = elig = 0
        champs = {key(t) for t in c.get("tags") or []}
        for ldoms, lchamps, names in deck_info:
            if not doms <= ldoms:
                continue
            if sig and not champs & lchamps:
                continue
            elig += 1
            has += (k1 in names or k2 in names)
        out[full_name(c)] = (has, elig)
    return out


# ---------------------------------------------------------------- Statistik

def ranks(xs: list[float]) -> list[float]:
    idx = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx) and xs[idx[j + 1]] == xs[idx[i]]:
            j += 1
        for k in range(i, j + 1):
            r[idx[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pearson(a: list[float], b: list[float]) -> float:
    n = len(a)
    if n < 2:
        return 0.0
    ma, mb = sum(a) / n, sum(b) / n
    sa = math.sqrt(sum((x - ma) ** 2 for x in a))
    sb = math.sqrt(sum((y - mb) ** 2 for y in b))
    if sa == 0 or sb == 0:
        return 0.0
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb)


def spearman(a: list[float], b: list[float]) -> float:
    return pearson(ranks(a), ranks(b))


def solve(A: list[list[float]], b: list[float]) -> list[float]:
    """Gauß-Elimination mit Pivotsuche (A quadratisch, positiv definit durch Ridge)."""
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        if abs(piv) < 1e-12:
            continue
        for r in range(n):
            if r != c and M[r][c]:
                fct = M[r][c] / piv
                for k in range(c, n + 1):
                    M[r][k] -= fct * M[c][k]
    return [M[i][n] / M[i][i] if abs(M[i][i]) > 1e-12 else 0.0 for i in range(n)]


class Ridge:
    """Lineare Ridge-Regression auf standardisierten Merkmalen, Achsenabschnitt frei."""

    def __init__(self, lam: float):
        self.lam = lam

    def fit(self, X: list[list[float]], y: list[float]) -> "Ridge":
        n, d = len(X), len(X[0])
        self.mu = [sum(r[j] for r in X) / n for j in range(d)]
        self.sd = [math.sqrt(sum((r[j] - self.mu[j]) ** 2 for r in X) / n) or 1.0 for j in range(d)]
        Z = [[(r[j] - self.mu[j]) / self.sd[j] for j in range(d)] for r in X]
        self.y0 = sum(y) / n
        yc = [v - self.y0 for v in y]
        A = [[sum(Z[i][a] * Z[i][b] for i in range(n)) + (self.lam if a == b else 0.0) for b in range(d)]
             for a in range(d)]
        rhs = [sum(Z[i][a] * yc[i] for i in range(n)) for a in range(d)]
        self.w = solve(A, rhs)
        return self

    def predict(self, X: list[list[float]]) -> list[float]:
        return [self.y0 + sum(w * (r[j] - m) / s for j, (w, m, s) in enumerate(zip(self.w, self.mu, self.sd)))
                for r in X]

    def raw_coef(self) -> list[float]:
        """Koeffizienten in Originaleinheiten (pro Einheit des Merkmals)."""
        return [w / s for w, s in zip(self.w, self.sd)]


def bootstrap_diff(y: list[float], a: list[float], b: list[float], n: int = 2000, seed: int = 1) -> tuple[float, float]:
    """95-%-Intervall von spearman(a, y) − spearman(b, y) über Ziehen mit Zurücklegen."""
    rng = random.Random(seed)
    m = len(y)
    diffs = []
    for _ in range(n):
        idx = [rng.randrange(m) for _ in range(m)]
        yy = [y[i] for i in idx]
        diffs.append(spearman([a[i] for i in idx], yy) - spearman([b[i] for i in idx], yy))
    diffs.sort()
    return diffs[int(0.025 * n)], diffs[int(0.975 * n) - 1]


# ---------------------------------------------------------------- Modell

# Karten, die weniger als 5 Turnierdecks überhaupt spielen könnten, sind zu verrauscht.
MIN_ELIGIBLE = 5
LAMBDAS = [1.0, 10.0, 100.0, 300.0, 1000.0, 3000.0, 10000.0]
CURVE_LAMBDA = 1.0


class Curve:
    """Effizienz-Kurve: erwartete Kosten aus den Effekten, je Kartentyp eine Ridge-Regression."""

    def __init__(self, train: list[dict]):
        self.by_type = {}
        for t in sorted(PLAYABLE_TYPES):
            part = [c for c in train if card_type(c) == t]
            X = [[features(c)[f] for f in CURVE_FEATURES] for c in part]
            self.by_type[t] = Ridge(CURVE_LAMBDA).fit(X, [cost(c) for c in part])

    def expected(self, card: dict) -> float:
        f = features(card)
        return self.by_type[card_type(card)].predict([[f[n] for n in CURVE_FEATURES]])[0]

    def summary(self, cards: list[dict]) -> dict:
        out = {}
        for t, r in self.by_type.items():
            part = [c for c in cards if card_type(c) == t]
            coef = r.raw_coef()
            out[t] = {
                "n": len(part),
                "achsenabschnitt": round(r.y0 - sum(w * m for w, m in zip(coef, r.mu)), 3),
                "r_kosten": round(pearson([self.expected(c) for c in part], [cost(c) for c in part]), 3),
                "kosten_punkte_je_einheit": {f: round(w, 3) for f, w in zip(CURVE_FEATURES, coef)
                                             if any(features(c)[f] for c in part)},
            }
        return out


def fit_curve(train: list[dict]) -> Curve:
    return Curve(train)


def model_row(card: dict, curve: Curve) -> list[float]:
    f = features(card)
    expected = curve.expected(card)
    c = cost(card)
    rar = RARITY_RANK.get(card.get("rarity"), 1)
    return [expected - c, c, might_per_cost(card), float(rar)] + [f[n] for n in FEATURE_NAMES]


MODEL_FEATURES = ["surplus", "cost", "might_per_cost", "rarity"] + FEATURE_NAMES


def fit_model(train: list[dict], target: dict[str, float], lam: float) -> tuple[Curve, Ridge]:
    curve = fit_curve(train)
    X = [model_row(c, curve) for c in train]
    return curve, Ridge(lam).fit(X, [target[full_name(c)] for c in train])


def predict(cards: list[dict], curve: Curve, model: Ridge) -> list[float]:
    return model.predict([model_row(c, curve) for c in cards])


def scores(cards: list[dict], pred: list[float], target: dict[str, float], curve: Curve) -> dict:
    y = [target[full_name(c)] for c in cards]
    base = [might_per_cost(c) for c in cards]
    surplus = [model_row(c, curve)[0] for c in cards]
    rarity = [float(RARITY_RANK.get(c.get("rarity"), 1)) for c in cards]
    out = {"n": len(cards), "gespielt": sum(v > 0 for v in y),
           "modell": spearman(pred, y), "baseline_might_kosten": spearman(base, y),
           "effizienz_ueberschuss": spearman(surplus, y), "seltenheit": spearman(rarity, y)}
    return out


def split_sets(cards: list[dict], newest: str) -> tuple[list[dict], list[dict]]:
    return [c for c in cards if c["set"] != newest], [c for c in cards if c["set"] == newest]


def leave_one_set_out(old: list[dict], target: dict[str, float], lam: float) -> dict:
    groups = sorted({SET_GROUP.get(c["set"], c["set"]) for c in old})
    per = {}
    for g in groups:
        tr = [c for c in old if SET_GROUP.get(c["set"], c["set"]) != g]
        te = [c for c in old if SET_GROUP.get(c["set"], c["set"]) == g]
        curve, model = fit_model(tr, target, lam)
        pred = predict(te, curve, model)
        per[g] = scores(te, pred, target, curve)
        u = [i for i, c in enumerate(te) if card_type(c) == "unit"]
        per[g]["einheiten"] = scores([te[i] for i in u], [pred[i] for i in u], target, curve)
    return per


def choose_lambda(old: list[dict], target: dict[str, float]) -> tuple[float, dict]:
    table = {}
    for lam in LAMBDAS:
        per = leave_one_set_out(old, target, lam)
        table[lam] = sum(v["modell"] for v in per.values()) / len(per)  # nur alle Karten, wie vorab festgelegt
    return max(LAMBDAS, key=lambda l: (table[l], l)), table


# ---------------------------------------------------------------- Ablauf

def newest_set(cards: list[dict]) -> str:
    sets = json.loads(SETS_FILE.read_text(encoding="utf-8"))
    present = {c["set"] for c in cards}
    dated = [s for s in sets if not s.get("promo") and s["id"] in present and s.get("releaseDate")]
    return max(dated, key=lambda s: s["releaseDate"])["id"]


def prepare() -> tuple[list[dict], dict[str, float], dict[str, tuple[int, int]], str]:
    cards = load_cards()
    decks = json.loads(DECKS_FILE.read_text(encoding="utf-8"))["decks"]
    rates = play_rates(cards, decks, legend_index())
    cards = [c for c in cards if rates[full_name(c)][1] >= MIN_ELIGIBLE]
    target = {n: h / e for n, (h, e) in rates.items() if e >= MIN_ELIGIBLE}
    return cards, target, rates, newest_set(cards)


def _rounded(x):
    if isinstance(x, float):
        return round(x, 4)
    if isinstance(x, dict):
        return {k: _rounded(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_rounded(v) for v in x]
    return x


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def run(nur_cv: bool) -> dict:
    cards, target, rates, newest = prepare()
    old, new = split_sets(cards, newest)
    lam, lam_table = choose_lambda(old, target)
    res = {
        "neuestes_set": newest, "karten_alt": len(old), "karten_neu": len(new),
        "decks": len(json.loads(DECKS_FILE.read_text(encoding="utf-8"))["decks"]),
        "lambda": lam, "lambda_cv_spearman": {str(k): round(v, 4) for k, v in lam_table.items()},
        "leave_one_set_out": _rounded(leave_one_set_out(old, target, lam)),
    }
    curve, model = fit_model(old, target, lam)
    res["effizienz_kurve"] = curve.summary(old)
    res["modell_gewichte_standardisiert"] = {f: round(w, 4) for f, w in zip(MODEL_FEATURES, model.w)}
    if nur_cv:
        return res
    pred = predict(new, curve, model)
    units = [i for i, c in enumerate(new) if card_type(c) == "unit"]
    y = [target[full_name(c)] for c in new]
    base = [might_per_cost(c) for c in new]
    test = {"alle": scores(new, pred, target, curve),
            "einheiten": scores([new[i] for i in units], [pred[i] for i in units], target, curve)}
    lo, hi = bootstrap_diff(y, pred, base)
    test["alle"]["diff_ci95"] = [lo, hi]
    lo_u, hi_u = bootstrap_diff([y[i] for i in units], [pred[i] for i in units], [base[i] for i in units])
    test["einheiten"]["diff_ci95"] = [lo_u, hi_u]
    for part in test.values():
        for k, v in list(part.items()):
            if isinstance(v, float):
                part[k] = round(v, 4)
            elif isinstance(v, list):
                part[k] = [round(x, 4) for x in v]
    test["baseline_klar_geschlagen"] = lo > 0 and lo_u > 0
    res["test_neuestes_set"] = test
    order = sorted(range(len(new)), key=lambda i: -pred[i])
    res["top_vorhersage"] = [
        {"karte": full_name(new[i]), "vorhersage": round(pred[i], 3), "spielrate": round(y[i], 3),
         "decks": list(rates[full_name(new[i])])} for i in order[:15]]
    real = sorted(range(len(new)), key=lambda i: -y[i])
    res["top_echt"] = [
        {"karte": full_name(new[i]), "vorhersage_rang": order.index(i) + 1, "spielrate": round(y[i], 3),
         "decks": list(rates[full_name(new[i])])} for i in real[:15]]
    return res


def markdown(res: dict) -> str:
    def pct(v):
        return f"{v:+.2f}".replace(".", ",")
    L = [f"# Karten-Bewertung ohne Simulation (#51)", "",
         f"Commit `{res.get('commit', '?')[:7]}` · {res.get('datum', '')} · neuestes Set **{res['neuestes_set']}** · "
         f"{res['decks']} Turnierdecks (Radiance nach Bann) · {res['karten_alt']} Karten älterer Sets, "
         f"{res['karten_neu']} Karten des neuesten Sets.", ""]
    t = res.get("test_neuestes_set")
    if t:
        L += ["## Test auf dem neuesten Set (Spearman mit echter Spielrate)", "",
              "| Karten | n | gespielt | Modell | Baseline Might/Kosten | Differenz 95-%-KI | Effizienz-Überschuss | Seltenheit |",
              "|---|---|---|---|---|---|---|---|"]
        for name, s in (("alle", t["alle"]), ("nur Einheiten", t["einheiten"])):
            lo, hi = s["diff_ci95"]
            L.append(f"| {name} | {s['n']} | {s['gespielt']} | {pct(s['modell'])} | {pct(s['baseline_might_kosten'])} | "
                     f"{pct(lo)} bis {pct(hi)} | {pct(s['effizienz_ueberschuss'])} | {pct(s['seltenheit'])} |")
        L += ["", f"**Baseline klar geschlagen: {'ja' if t['baseline_klar_geschlagen'] else 'nein'}** "
              "(vorab festgelegt: untere KI-Grenze der Differenz > 0 für alle Karten und für Einheiten).", ""]
    L += ["## Leave-one-set-out auf den älteren Sets", "",
          f"Regularisierung λ = {res['lambda']} (gewählt nach mittlerem Spearman über die Sets).", "",
          "| Test-Set | Karten | n | gespielt | Modell | Baseline Might/Kosten | Effizienz-Überschuss | Seltenheit |",
          "|---|---|---|---|---|---|---|---|"]
    for g, s0 in res["leave_one_set_out"].items():
        for name, s in (("alle", s0), ("Einheiten", s0["einheiten"])):
            L.append(f"| {g} | {name} | {s['n']} | {s['gespielt']} | {pct(s['modell'])} | {pct(s['baseline_might_kosten'])} | "
                     f"{pct(s['effizienz_ueberschuss'])} | {pct(s['seltenheit'])} |")
    L += ["", "## Effizienz-Kurve (Kosten-Punkte je Effekt-Einheit, ältere Sets)", "",
          "Kosten = Energie + Power, je Kartentyp eine Regression. Preis = Kosten-Punkte je Einheit des "
          "Effekts; Wert pro Kosten-Punkt = 1 / Preis (nur sinnvoll bei positivem Preis). Negative Preise "
          "heißen: Karten mit diesem Merkmal sind bei sonst gleichen Effekten billiger (Nachteil oder Bedingung).", ""]
    for t, k in res["effizienz_kurve"].items():
        L += [f"**{t}** (n = {k['n']}, Kurve vs. echte Kosten r = {k['r_kosten']:+.2f}, Grundkosten "
              f"{k['achsenabschnitt']:.2f})", "", "| Merkmal | Preis | Wert pro Kosten-Punkt |", "|---|---|---|"]
        for f, w in sorted(k["kosten_punkte_je_einheit"].items(), key=lambda x: -abs(x[1]))[:12]:
            L.append(f"| {f} | {w:+.2f} | {(1 / w) if w > 0.05 else float('nan'):+.2f} |".replace("nan", "–"))
        L.append("")
    if t:
        L += ["", "## Höchste Vorhersagen im neuesten Set", "", "| Karte | Vorhersage | echte Spielrate | Decks |", "|---|---|---|---|"]
        for r in res["top_vorhersage"]:
            L.append(f"| {r['karte']} | {r['vorhersage']:.2f} | {r['spielrate']:.2f} | {r['decks'][0]}/{r['decks'][1]} |")
        L += ["", "## Meistgespielte Karten des neuesten Sets", "", "| Karte | Rang der Vorhersage | echte Spielrate | Decks |", "|---|---|---|---|"]
        for r in res["top_echt"]:
            L.append(f"| {r['karte']} | {r['vorhersage_rang']} | {r['spielrate']:.2f} | {r['decks'][0]}/{r['decks'][1]} |")
    L += ["", "Spielrate = Anteil der Turnierdecks mit passenden Domänen, die die Karte im Hauptdeck "
          "oder als Champion führen. Gebannte Karten sind ausgelassen. Die Turnierdecks stammen alle aus "
          "dem Radiance-Meta; \"ältere Sets\" heißt Spielrate älterer Karten im aktuellen Meta.", ""]
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--nur-cv", action="store_true", help="nur ältere Sets auswerten, neuestes Set verdeckt lassen")
    ap.add_argument("--entwurf", action="store_true", help="wie --nur-cv, auch bei ungespeichertem Stand")
    a = ap.parse_args()
    if not (a.nur_cv or a.entwurf):
        if git("status", "--porcelain", "--", "scripts", "data"):
            sys.exit("Ungespeicherte Änderungen in scripts/ oder data/: erst committen (Ergebnis trägt den Commit-Hash).")
        short = git("rev-parse", "--short=7", "HEAD")
        out = RESULTS / f"karten_bewertung_{short}.json"
        if out.exists():
            sys.exit(f"{out.name} existiert schon: dieser Stand ist ausgewertet (kein Nachmessen).")
    res = run(a.nur_cv or a.entwurf)
    if a.nur_cv or a.entwurf:
        print(json.dumps(res, indent=1, ensure_ascii=False))
        return
    res = {"commit": git("rev-parse", "HEAD"), "datum": dt.date.today().isoformat()} | res
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    md = out.with_suffix(".md")
    md.write_text(markdown(res), encoding="utf-8")
    print(markdown(res))
    print(f"\n-> {out.relative_to(ROOT)}, {md.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
