"""Deck-Baukasten ohne Simulation (#58): Notfallplan für ein neues Set (Legacy, Januar 2027).

Baut für jede Legende ein Deck nur aus Kartendaten, ohne Turnierlisten und ohne Simulation:

1. Wert je Karte = Effizienz-Überschuss aus `scripts/karten_bewertung.py` (#51): erwartete Kosten
   laut Effizienz-Kurve minus echte Kosten. Die Kurve wird nur auf den älteren Sets gelernt,
   also ohne das neueste Set (Radiance), wie in #51.
2. Deckregeln: 39 Karten Hauptdeck + 1 gewählter Champion (Champion-Einheit der Legende),
   höchstens 3 Kopien je Karte (Champion eingeschlossen), nur Karten aus den Domänen der Legende,
   Signature-Karten nur für den eigenen Champion und höchstens 3, keine gebannten Karten.
3. Kostenkurve (vorab festgelegt, nicht aus Turnierlisten gelernt): Kosten (Energie + Power)
   0–2: 12, 3: 9, 4: 8, 5: 5, 6+: 5 Karten; mindestens 16 Einheiten. Gefüllt wird gierig nach Wert,
   je Karte 3 Kopien; Reste mit den besten übrigen Karten.

Rückwärtstest auf dem neuesten Set: Für jede Legende mit mindestens 3 Turnierdecks
(data/meta_decks.json, Radiance nach Bann) wird gemessen, wie stark der Vorschlag mit den echten
Decks überlappt:
- Überlappung = Σ min(Kopien im Vorschlag, mittlere Kopien in den echten Decks) / 40,
- Radiance-Karten: Trefferquote (Anteil der vorgeschlagenen Radiance-Karten, die in mindestens
  25 % der echten Decks der Legende stehen) und Abdeckung (Anteil dieser echten Radiance-Karten,
  die der Vorschlag enthält).
Vergleich mit zwei Baselines, die genauso bauen: Wert = Might/Kosten, und Zufallswert
(Mittel über 20 Zufallsdecks, Seed 1). Der Vorschlag hilft nur, wenn er beide klar schlägt.

Aufruf:
  python scripts/deck_baukasten.py             # -> results/deck_baukasten_<hash>.{json,md}
  python scripts/deck_baukasten.py --entwurf   # nur Konsole
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import karten_bewertung as kb  # noqa: E402

RESULTS = ROOT / "results"
MAIN = 39
MAX_COPIES = 3
MAX_SIGNATURE = 3
MIN_UNITS = 16
CURVE = [((0, 2), 12), ((3, 3), 9), ((4, 4), 8), ((5, 5), 5), ((6, 99), 5)]
MIN_DECKS = 3
REAL_SHARE = 0.25
N_RANDOM = 20


def bucket(card: dict) -> int:
    c = kb.cost(card)
    return next(i for i, ((lo, hi), _) in enumerate(CURVE) if lo <= c <= hi)


def legal_pool(cards: list[dict], legend: dict) -> list[dict]:
    doms = set(legend.get("domains") or [])
    champs = {kb.key(t) for t in legend.get("tags") or []}
    out = []
    for c in cards:
        if not set(c.get("domains") or []) <= doms:
            continue
        if "signature" in (c.get("supertype") or []) and not {kb.key(t) for t in c.get("tags") or []} & champs:
            continue
        out.append(c)
    return out


def champion_options(pool: list[dict], legend: dict) -> list[dict]:
    champs = {kb.key(t) for t in legend.get("tags") or []}
    return [c for c in pool if "champion" in (c.get("supertype") or []) and kb.card_type(c) == "unit"
            and {kb.key(t) for t in c.get("tags") or []} & champs]


def build(pool: list[dict], legend: dict, value) -> tuple[dict | None, Counter]:
    """Gieriger Bau nach `value(card)`; Rückgabe (gewählter Champion, Kopien je Kartenname im Hauptdeck)."""
    ranked = sorted(pool, key=lambda c: (-value(c), kb.full_name(c)))
    champs = champion_options(pool, legend)
    champion = max(champs, key=lambda c: (value(c), kb.full_name(c))) if champs else None
    deck: Counter = Counter()
    if champion is not None:
        deck[kb.full_name(champion)] = 0   # Platzhalter: Champion zählt bei den Kopien mit
    room = [n for _, n in CURVE]
    sig = 0
    units = 0

    def copies_left(c):
        used = deck[kb.full_name(c)] + (1 if champion is not None and c is champion else 0)
        n = MAX_COPIES - used
        if "signature" in (c.get("supertype") or []):
            n = min(n, MAX_SIGNATURE - sig)
        return max(n, 0)

    def add(c, n):
        nonlocal sig, units
        deck[kb.full_name(c)] += n
        if "signature" in (c.get("supertype") or []):
            sig += n
        if kb.card_type(c) == "unit":
            units += n

    total = lambda: sum(deck.values())  # noqa: E731
    # 1. Einheiten bis zur Mindestzahl, dann 2. Kostenkurve, 3. Rest
    for phase in ("units", "curve", "rest"):
        for c in ranked:
            if total() >= MAIN:
                break
            if phase == "units" and (units >= MIN_UNITS or kb.card_type(c) != "unit"):
                continue
            n = min(copies_left(c), MAIN - total())
            if phase in ("units", "curve"):
                n = min(n, room[bucket(c)])
            if n <= 0:
                continue
            add(c, n)
            room[bucket(c)] -= n
    deck = Counter({k: v for k, v in deck.items() if v > 0})
    return champion, deck


def real_profile(decks: list[dict], names: dict[str, str]) -> tuple[Counter, Counter]:
    """Mittlere Kopien (Hauptdeck + Champion) und Anteil der Decks je Karte."""
    copies, share = Counter(), Counter()
    for d in decks:
        seen = Counter()
        for sec in kb.MAIN_SECTIONS:
            for n, name in d["sections"].get(sec) or []:
                full = names.get(kb.key(name))
                if full:
                    seen[full] += n
        for k, v in seen.items():
            copies[k] += v / len(decks)
            share[k] += 1 / len(decks)
    return copies, share


def overlap(champion, deck: Counter, copies: Counter) -> float:
    sug = Counter(deck)
    if champion is not None:
        sug[kb.full_name(champion)] += 1
    return sum(min(v, copies.get(k, 0.0)) for k, v in sug.items()) / (MAIN + 1)


def rad_scores(champion, deck: Counter, share: Counter, set_of: dict[str, str], newest: str) -> tuple[float, float, int, int]:
    sug = set(deck) | ({kb.full_name(champion)} if champion is not None else set())
    sug_new = {k for k in sug if set_of.get(k) == newest}
    real_new = {k for k, v in share.items() if v >= REAL_SHARE and set_of.get(k) == newest}
    hit = len(sug_new & real_new)
    prec = hit / len(sug_new) if sug_new else 0.0
    rec = hit / len(real_new) if real_new else 0.0
    return prec, rec, len(sug_new), len(real_new)


def run() -> dict:
    cards = kb.load_cards()
    by_name = {kb.full_name(c): c for c in cards}
    names = {}
    for c in cards:
        names[kb.key(kb.full_name(c))] = kb.full_name(c)
        names.setdefault(kb.key(c["name"] + ", " + (c.get("subtitle") or "")), kb.full_name(c))
        if "signature" in (c.get("supertype") or []):
            names.setdefault(kb.key(c["name"]), kb.full_name(c))
    set_of = {kb.full_name(c): c["set"] for c in cards}
    newest = kb.newest_set(cards)
    old = [c for c in cards if c["set"] != newest]
    curve = kb.fit_curve(old)
    surplus = {kb.full_name(c): curve.expected(c) - kb.cost(c) for c in cards}

    legends = kb.legend_index()
    decks = json.loads(kb.DECKS_FILE.read_text(encoding="utf-8"))["decks"]
    by_leg = defaultdict(list)
    for d in decks:
        by_leg[kb.key(d["sections"]["legend"][0][1])].append(d)

    rng = random.Random(1)
    rows = []
    for lk, ds in sorted(by_leg.items(), key=lambda x: (-len(x[1]), x[0])):
        if len(ds) < MIN_DECKS or lk not in legends:
            continue
        leg = legends[lk]
        pool = legal_pool(cards, leg)
        copies, share = real_profile(ds, names)
        res = {"legende": ds[0]["sections"]["legend"][0][1], "decks": len(ds), "pool": len(pool)}
        for label, value in (("effizienz", lambda c: surplus[kb.full_name(c)]),
                             ("might_kosten", kb.might_per_cost)):
            ch, deck = build(pool, leg, value)
            p, r, ns, nr = rad_scores(ch, deck, share, set_of, newest)
            res[label] = {"ueberlappung": round(overlap(ch, deck, copies), 4), "rad_treffer": round(p, 4),
                          "rad_abdeckung": round(r, 4), "rad_vorgeschlagen": ns, "rad_echt": nr}
            if label == "effizienz":
                res["vorschlag"] = {"champion": kb.full_name(ch) if ch else None,
                                    "karten": sorted(deck.items(), key=lambda x: (-surplus[x[0]], x[0]))}
        acc = Counter()
        for _ in range(N_RANDOM):
            vals = {kb.full_name(c): rng.random() for c in pool}
            ch, deck = build(pool, leg, lambda c: vals[kb.full_name(c)])
            p, r, _, _ = rad_scores(ch, deck, share, set_of, newest)
            acc["ueberlappung"] += overlap(ch, deck, copies) / N_RANDOM
            acc["rad_treffer"] += p / N_RANDOM
            acc["rad_abdeckung"] += r / N_RANDOM
        res["zufall"] = {k: round(v, 4) for k, v in acc.items()}
        rows.append(res)

    def mean(label, key):
        return round(sum(r[label][key] for r in rows) / len(rows), 4) if rows else 0.0
    summary = {lab: {k: mean(lab, k) for k in ("ueberlappung", "rad_treffer", "rad_abdeckung")}
               for lab in ("effizienz", "might_kosten", "zufall")}
    beats = {k: sum(r["effizienz"][k] > max(r["might_kosten"][k], r["zufall"][k]) for r in rows)
             for k in ("ueberlappung", "rad_treffer", "rad_abdeckung")}
    return {"neuestes_set": newest, "legenden": len(rows), "turnierdecks": len(decks),
            "regeln": {"hauptdeck": MAIN, "max_kopien": MAX_COPIES, "max_signature": MAX_SIGNATURE,
                       "min_einheiten": MIN_UNITS, "kostenkurve": [[lo, hi, n] for (lo, hi), n in CURVE]},
            "mittel": summary, "effizienz_besser_als_beide_baselines": beats, "je_legende": rows}


def markdown(res: dict) -> str:
    def p(x):
        return f"{100 * x:.0f} %"
    m = res["mittel"]
    n = res["legenden"]
    L = ["# Deck-Baukasten ohne Simulation: Rückwärtstest", "",
         f"Commit `{res.get('commit', '?')[:7]}` · {res.get('datum', '')} · neuestes Set **{res['neuestes_set']}** · "
         f"{n} Legenden mit mindestens {MIN_DECKS} Turnierdecks ({res['turnierdecks']} Decks, Radiance nach Bann).", "",
         "Wert je Karte = Effizienz-Überschuss (#51, Kurve ohne das neueste Set gelernt). Kostenkurve und "
         "Deckregeln vorab festgelegt, nicht aus Turnierlisten gelernt. Keine Simulation.", "",
         "## Mittel über alle Legenden", "",
         "| Wert | Überlappung mit echten Decks | Radiance: Trefferquote | Radiance: Abdeckung |", "|---|---|---|---|"]
    for lab, name in (("effizienz", "Effizienz-Überschuss"), ("might_kosten", "Baseline Might/Kosten"),
                      ("zufall", f"Zufall (Mittel aus {N_RANDOM})")):
        L.append(f"| {name} | {p(m[lab]['ueberlappung'])} | {p(m[lab]['rad_treffer'])} | {p(m[lab]['rad_abdeckung'])} |")
    b = res["effizienz_besser_als_beide_baselines"]
    L += ["", f"Effizienz besser als beide Baselines: Überlappung bei {b['ueberlappung']} von {n} Legenden, "
          f"Radiance-Trefferquote bei {b['rad_treffer']}, Radiance-Abdeckung bei {b['rad_abdeckung']}.", "",
          "Überlappung = Σ min(Kopien im Vorschlag, mittlere Kopien in den echten Decks) / 40. "
          f"Echte Radiance-Karten = in mindestens {int(REAL_SHARE * 100)} % der Decks der Legende.", "",
          "## Je Legende", "",
          "| Legende | Decks | Überlappung Effizienz / Might / Zufall | Radiance Treffer Effizienz / Might / Zufall | Radiance Abdeckung Effizienz / Might / Zufall |",
          "|---|---|---|---|---|"]
    for r in res["je_legende"]:
        e, mk, z = r["effizienz"], r["might_kosten"], r["zufall"]
        L.append(f"| {r['legende']} | {r['decks']} | {p(e['ueberlappung'])} / {p(mk['ueberlappung'])} / {p(z['ueberlappung'])} | "
                 f"{p(e['rad_treffer'])} / {p(mk['rad_treffer'])} / {p(z['rad_treffer'])} | "
                 f"{p(e['rad_abdeckung'])} / {p(mk['rad_abdeckung'])} / {p(z['rad_abdeckung'])} |")
    if res["je_legende"]:
        r = res["je_legende"][0]
        L += ["", f"## Beispiel-Vorschlag: {r['legende']}", "",
              f"Champion: {r['vorschlag']['champion']}", "",
              ", ".join(f"{v}× {k}" for k, v in r["vorschlag"]["karten"])]
    L.append("")
    return "\n".join(L)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Deck-Baukasten ohne Simulation mit Rückwärtstest")
    ap.add_argument("--entwurf", action="store_true", help="nur Konsole, keine Ergebnisdatei")
    a = ap.parse_args(argv)
    if not a.entwurf and git("status", "--porcelain", "--", "scripts", "data"):
        sys.exit("Ungespeicherte Änderungen in scripts/ oder data/: erst committen.")
    res = run()
    if a.entwurf:
        print(markdown(res))
        return 0
    short = git("rev-parse", "--short=7", "HEAD")
    out = RESULTS / f"deck_baukasten_{short}.json"
    if out.exists():
        sys.exit(f"{out.name} existiert schon: dieser Stand ist ausgewertet (kein Nachmessen).")
    res = {"commit": git("rev-parse", "HEAD"), "datum": dt.date.today().isoformat()} | res
    out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    out.with_suffix(".md").write_text(markdown(res), encoding="utf-8")
    print(markdown(res))
    print(f"-> {out.relative_to(ROOT)}, {out.with_suffix('.md').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
