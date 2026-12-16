"""Meta-Radar: Was ist im aktuellen Meta am stärksten – und wie entwickelt es sich?

Grundlage: echte Partien (data/winrate_matrix.json, Export mit
scripts/browser/3_siegquoten.js) und die bestplatzierten Turnierlisten
(data/meta_decks.json, Export mit scripts/browser/2_turnierlisten.js).

Aufruf:
    python scripts/meta_radar.py                 # Gesamtbericht
    python scripts/meta_radar.py --legend Sett   # zusätzlich Fokus auf deine Legende

Ausgabe: results/meta_radar.md und results/meta_radar.html
Jede neue winrate_matrix.json wird automatisch in data/history/ archiviert,
damit Trends (Veränderung seit dem letzten Stand) sichtbar werden.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import random
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from consensus_list import consensus  # noqa: E402

PRIOR = 20          # Glättung kleiner Matchup-Stichproben (in Partien)
MIN_MATCHES = 200   # Legenden mit weniger Partien erscheinen nur im Anhang
TIERS = [(0.55, "S"), (0.53, "A"), (0.51, "B"), (0.49, "C"), (0.0, "D")]


# ---------- Daten ----------

def load_matrix(path: Path):
    d = json.loads(path.read_text(encoding="utf-8"))
    H = d["header"]
    rows = {r["name"]: r for r in d["rows"]}
    total = sum(r["overall"]["n"] for r in d["rows"])
    share = {r["name"]: r["overall"]["n"] / total for r in d["rows"]}
    return d, H, rows, share


def archive(path: Path) -> list[Path]:
    """Aktuelle Matrix in data/history/ ablegen (nur wenn neu); liefert alle Stände sortiert."""
    hist = ROOT / "data" / "history"
    hist.mkdir(parents=True, exist_ok=True)
    raw = path.read_bytes()
    digest = hashlib.sha1(raw).hexdigest()[:8]
    existing = {p.stem.split("_")[-1]: p for p in hist.glob("winrate_*.json")}
    if digest not in existing:
        d = json.loads(raw)
        day = (d.get("fetched_at") or date.today().isoformat())[:10]
        shutil.copy(path, hist / f"winrate_{day}_{digest}.json")
    return sorted(hist.glob("winrate_*.json"))


def expected(H, rows, share, rng=None):
    out = {}
    denom = sum(share.get(o, 0) for o in H)
    for L, r in rows.items():
        ov = r["overall"]["wr"] / 100
        e = 0.0
        for j, opp in enumerate(H):
            cell = r["vs"][j]
            if opp == L or cell is None:
                wr = 0.5
            else:
                n = cell.get("n", 0)
                w = cell["wr"] / 100
                if rng is not None and n:
                    w = sum(rng.random() < w for _ in range(n)) / n
                wr = (w * n + ov * PRIOR) / (n + PRIOR)
            e += share.get(opp, 0) * wr
        out[L] = e / denom
    return out


def matchup(rows, H, a, b):
    j = H.index(b)
    c = rows[a]["vs"][j]
    if a == b:
        return 0.5, 0
    if not c:
        return None, 0
    return c["wr"] / 100, c.get("n", 0)


def tier(x: float) -> str:
    return next(t for th, t in TIERS if x >= th)


# ---------- Bericht ----------

def build(focus: str | None, boots: int = 200):
    mpath = ROOT / "data" / "winrate_matrix.json"
    d, H, rows, share = load_matrix(mpath)
    history = archive(mpath)
    base = expected(H, rows, share)
    rng = random.Random(7)
    samples = {L: [] for L in rows}
    for _ in range(boots):
        e = expected(H, rows, share, rng)
        for L in rows:
            samples[L].append(e[L])
    main = sorted((L for L in rows if rows[L]["overall"]["n"] >= MIN_MATCHES), key=lambda L: -base[L])
    top1 = {L: 0 for L in main}
    for b in range(boots):
        top1[max(main, key=lambda L: samples[L][b])] += 1

    prev = None
    if len(history) >= 2:
        pd, pH, prow, psh = load_matrix(history[-2])
        prev = expected(pH, prow, psh)

    meta = d.get("metagame") or "aktuelles Metagame"
    res = {"meta": meta, "fetched": (d.get("fetched_at") or "")[:10], "matches": d.get("total_matches"),
           "events": d.get("events"), "ranking": [], "focus": None, "lists": []}
    for L in main:
        s = sorted(samples[L])
        res["ranking"].append({
            "legend": L, "exp": base[L], "lo": s[int(0.05 * len(s))], "hi": s[int(0.95 * len(s)) - 1],
            "overall": rows[L]["overall"]["wr"] / 100, "n": rows[L]["overall"]["n"], "share": share[L],
            "p1": top1[L] / boots, "tier": tier(base[L]),
            "trend": (base[L] - prev[L]) if prev and L in prev else None})

    # Top-Matchup-Tabelle der 12 häufigsten Legenden
    common = sorted(main, key=lambda L: -share[L])[:12]
    res["grid"] = {"legends": common,
                   "cells": [[matchup(rows, H, a, b) for b in common] for a in common]}

    # Konsens-Listen für die 3 besten Legenden (sofern Listen vorhanden)
    for r in res["ranking"][:3]:
        champ = r["legend"].split(" #")[0].title().replace("Reksai", "Rek'Sai").replace("Khazix", "Kha'Zix")
        try:
            c = consensus(champ)
            if c["lists"]:
                res["lists"].append((r["legend"], c))
        except Exception:
            pass

    if focus:
        F = next((L for L in rows if L.lower() == focus.lower() or L.lower().startswith(focus.lower())), None)
        if F:
            items = []
            for o in sorted(main, key=lambda L: -share[L]):
                w, n = matchup(rows, H, F, o)
                if w is None:
                    continue
                ov = rows[F]["overall"]["wr"] / 100
                ws = (w * n + ov * PRIOR) / (n + PRIOR) if n else ov
                items.append({"opp": o, "wr": w, "n": n, "share": share[o], "impact": share[o] * (ws - 0.5)})
            res["focus"] = {"legend": F, "exp": base[F], "items": items}
    return res


def to_markdown(res) -> str:
    L = [f"# Meta-Radar – {res['meta']}", "",
         f"Datenstand: {res['fetched']} · {res['matches'] or '?'} Partien aus {res['events'] or '?'} Turnieren "
         "(riftdecks.com)", "",
         "**Erwartete Siegquote** = Siegquote gegen das aktuelle Feld, gewichtet nach Meta-Anteil der Gegner. "
         "**Platz-1-Chance** = wie oft die Legende in 200 Bootstrap-Ziehungen vorne liegt.", "",
         "## Tierliste", "",
         "| Tier | Legende | Erwartete Siegquote | 90-%-Intervall | Trend | Platz-1-Chance | Meta-Anteil | Partien |",
         "|---|---|---|---|---|---|---|---|"]
    for r in res["ranking"]:
        tr = "–" if r["trend"] is None else f"{r['trend']:+.1%}"
        L.append(f"| {r['tier']} | {r['legend'].title()} | {r['exp']:.1%} | {r['lo']:.1%} – {r['hi']:.1%} | {tr} | "
                 f"{r['p1']:.0%} | {r['share']:.1%} | {r['n']} |")
    g = res["grid"]
    L += ["", "## Matchups der 12 häufigsten Legenden (Zeile gegen Spalte)", "",
          "| | " + " | ".join(x.title()[:8] for x in g["legends"]) + " |",
          "|---" * (len(g["legends"]) + 1) + "|"]
    for a, row in zip(g["legends"], g["cells"]):
        L.append(f"| **{a.title()}** | " + " | ".join("–" if w is None else f"{w:.0%}" for w, n in row) + " |")
    if res["focus"]:
        f = res["focus"]
        L += ["", f"## Fokus: {f['legend'].title()} (erwartete Siegquote {f['exp']:.1%})", "",
              "Wirkung = Meta-Anteil × Abstand zu 50 % – zeigt, welche Matchups deine Gesamtquote am stärksten "
              "heben oder drücken.", "",
              "| Gegner | Meta-Anteil | Siegquote | Partien | Wirkung |", "|---|---|---|---|---|"]
        for it in sorted(f["items"], key=lambda x: x["impact"])[:20]:
            L.append(f"| {it['opp'].title()} | {it['share']:.1%} | {it['wr']:.0%} | {it['n']} | {it['impact']:+.2%} |")
    for leg, c in res["lists"]:
        L += ["", f"## Konsens-Liste: {leg.title()} (aus {c['lists']} Top-Listen)", "",
              f"**Champion:** {c['champion']} · **Runen:** " + ", ".join(f"{v} {k}" for k, v in c["runes"].items()),
              f"**Schlachtfelder:** " + ", ".join(c["battlefields"]), "",
              "| Anzahl | Karte | Ø in Top-Listen |", "|---|---|---|"]
        for k, v in sorted(c["main"].items(), key=lambda kv: (-kv[1], kv[0])):
            L.append(f"| {v} | {k} | {c['support'][k]:.1f} |")
        if c["sideboard"]:
            L.append("")
            L.append("**Sideboard (häufig):** " + ", ".join(f"{v}× {k}" for k, v in c["sideboard"].items()))
    L += ["", "## Hinweise", "",
          "* Siegquoten hängen auch von den Spielern ab: Selten gespielte Legenden in den Händen starker Spieler "
          "können überschätzt sein.",
          "* Unterschiede unter ~2 Prozentpunkten liegen oft im Rauschen – auf das Intervall achten.",
          "* Die eigene Spielsimulation fließt hier bewusst nicht ein (Kreuzvalidierung: noch keine "
          "Vorhersagekraft für Matchups)."]
    return "\n".join(L) + "\n"


def trend_txt(r) -> str:
    return "–" if r["trend"] is None else f"{r['trend']:+.1%}"


def to_html(res) -> str:
    esc = html.escape

    def color(w):
        if w is None:
            return "#2a2f3a"
        x = max(-1.0, min(1.0, (w - 0.5) / 0.2))
        if x >= 0:
            return f"rgba(46, 160, 67, {0.15 + 0.7 * x:.2f})"
        return f"rgba(218, 54, 51, {0.15 + 0.7 * -x:.2f})"

    rows = "".join(
        f"<tr><td class='t t{r['tier']}'>{r['tier']}</td><td>{esc(r['legend'].title())}</td>"
        f"<td><div class='bar'><span style='width:{max(0, (r['exp'] - 0.4) / 0.2) * 100:.0f}%'></span></div>"
        f"<b>{r['exp']:.1%}</b></td><td class='m'>{r['lo']:.1%} – {r['hi']:.1%}</td>"
        f"<td class='m'>{trend_txt(r)}</td>"
        f"<td class='m'>{r['p1']:.0%}</td><td class='m'>{r['share']:.1%}</td><td class='m'>{r['n']}</td></tr>"
        for r in res["ranking"])
    g = res["grid"]
    grid = "<tr><th></th>" + "".join(f"<th>{esc(x.title()[:9])}</th>" for x in g["legends"]) + "</tr>"
    for a, row in zip(g["legends"], g["cells"]):
        grid += f"<tr><th class='rl'>{esc(a.title())}</th>" + "".join(
            f"<td style='background:{color(w)}' title='{n} Partien'>{'–' if w is None else f'{w:.0%}'}</td>"
            for w, n in row) + "</tr>"
    focus = ""
    if res["focus"]:
        f = res["focus"]
        focus = (f"<h2>Fokus: {esc(f['legend'].title())} <small>erwartet {f['exp']:.1%}</small></h2>"
                 "<table><tr><th>Gegner</th><th>Meta-Anteil</th><th>Siegquote</th><th>Partien</th><th>Wirkung</th></tr>"
                 + "".join(f"<tr><td>{esc(i['opp'].title())}</td><td class='m'>{i['share']:.1%}</td>"
                           f"<td style='background:{color(i['wr'])}'>{i['wr']:.0%}</td><td class='m'>{i['n']}</td>"
                           f"<td class='m'>{i['impact']:+.2%}</td></tr>"
                           for i in sorted(f["items"], key=lambda x: x["impact"])[:20]) + "</table>")
    lists = ""
    for leg, c in res["lists"]:
        cards = "".join(f"<tr><td class='m'>{v}</td><td>{esc(k)}</td><td class='m'>{c['support'][k]:.1f}</td></tr>"
                        for k, v in sorted(c["main"].items(), key=lambda kv: (-kv[1], kv[0])))
        lists += (f"<div class='card'><h3>{esc(leg.title())}</h3><p class='m'>aus {c['lists']} Top-Listen · "
                  f"Champion {esc(c['champion'])}<br>Runen: {esc(', '.join(f'{v} {k}' for k, v in c['runes'].items()))}"
                  f"<br>Schlachtfelder: {esc(', '.join(c['battlefields']))}</p>"
                  f"<table><tr><th>#</th><th>Karte</th><th>Ø</th></tr>{cards}</table></div>")
    return f"""<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">
<title>Meta-Radar – {esc(res['meta'])}</title><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
body{{font-family:Inter,system-ui,sans-serif;background:#0f1218;color:#e6e6e6;margin:0;padding:24px 32px;}}
h1{{color:#c8aa6e;margin:0 0 4px}} h2{{color:#c8aa6e;margin-top:36px}} small,.m{{color:#9aa3b2}}
table{{border-collapse:collapse;margin-top:8px}} td,th{{padding:6px 10px;border-bottom:1px solid #222836;text-align:left;font-size:14px}}
th{{color:#9aa3b2;font-weight:600}} .t{{font-weight:800;text-align:center;border-radius:4px}}
.tS{{color:#0f1218;background:#c8aa6e}} .tA{{color:#0f1218;background:#7fb069}} .tB{{background:#3b6e8f}} .tC{{background:#4a4f5c}} .tD{{background:#5c2b2b}}
.bar{{display:inline-block;width:120px;height:8px;background:#222836;border-radius:4px;margin-right:8px;vertical-align:middle}}
.bar span{{display:block;height:100%;background:#c8aa6e;border-radius:4px}}
.grid td{{text-align:center;min-width:52px}} .rl{{text-align:right}}
.cards{{display:flex;gap:20px;flex-wrap:wrap}} .card{{background:#161b24;border:1px solid #222836;border-radius:8px;padding:12px 16px}}
.note{{color:#9aa3b2;font-size:13px;max-width:900px}}
</style></head><body>
<h1>Meta-Radar</h1><div class="m">{esc(res['meta'])} · Datenstand {esc(res['fetched'])} · {res['matches'] or '?'} Partien aus {res['events'] or '?'} Turnieren (riftdecks.com)</div>
<h2>Tierliste</h2><p class="note">Erwartete Siegquote = Siegquote gegen das aktuelle Feld, gewichtet nach Meta-Anteil der Gegner. Platz-1-Chance = wie oft die Legende in 200 Bootstrap-Ziehungen vorne liegt.</p>
<table><tr><th>Tier</th><th>Legende</th><th>Erwartete Siegquote</th><th>90-%-Intervall</th><th>Trend</th><th>Platz 1</th><th>Meta-Anteil</th><th>Partien</th></tr>{rows}</table>
<h2>Matchups der häufigsten Legenden</h2><p class="note">Siegquote der Zeile gegen die Spalte. Maus über ein Feld zeigt die Anzahl Partien.</p>
<table class="grid">{grid}</table>
{focus}
<h2>Konsens-Listen der Top-Legenden</h2><div class="cards">{lists}</div>
<p class="note" style="margin-top:32px">Siegquoten hängen auch von den Spielern ab. Unterschiede unter ~2 Prozentpunkten liegen oft im Rauschen. Die eigene Spielsimulation fließt bewusst nicht ein.</p>
</body></html>"""


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--legend", default=None, help="Fokus auf eine Legende, z. B. Sett")
    a = ap.parse_args()
    res = build(a.legend)
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "meta_radar.md").write_text(to_markdown(res), encoding="utf-8")
    (out / "meta_radar.html").write_text(to_html(res), encoding="utf-8")
    for r in res["ranking"][:8]:
        print(f"{r['tier']}  {r['legend'].title():14s} {r['exp']:.1%}  Platz-1-Chance {r['p1']:.0%}")
    print("-> results/meta_radar.md, results/meta_radar.html")
