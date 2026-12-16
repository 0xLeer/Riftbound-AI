"""Kartendaten aktualisieren, ohne Handarbeit (Stufe 2, Issue #12).

Quellen (in dieser Reihenfolge, jede ist optional):
  1. Offizielle Kartengalerie playriftbound.com: die Seite enthält alle Karten als JSON
     (__NEXT_DATA__). -> data/playriftbound-cards.json (gleiches Format wie der
     Browser-Export scripts/browser/1_karten.js)
  2. Riftcodex-API (api.riftcodex.com) -> data/riftcodex-cards.json
  3. GitHub-Datensatz apitcg/riftbound-tcg-data (nur bis Spiritforged) -> data/cards/

Danach wird data/sets.json aus allen Quellen neu aufgebaut (neue Sets kommen automatisch
hinzu) und ein Bericht ausgegeben: Karten je Set, neue Karten, Parser-Abdeckung je Set.

Aufruf:
  python scripts/fetch_data.py                       # Galerie + Riftcodex aus dem Netz
  python scripts/fetch_data.py --gallery-file X      # Galerie aus Browser-Export (.json) oder gespeicherter Seite (.html)
  python scripts/fetch_data.py --only-sets           # nur data/sets.json und Bericht aus vorhandenen Dateien
  python scripts/fetch_data.py --github              # zusätzlich GitHub-Datensatz

Netzwerk: playriftbound.com und api.riftcodex.com müssen erreichbar sein. In der
Claude-Cloud sind sie nur nach Freigabe in den Netzwerk-Einstellungen erreichbar; sonst
lokal ausführen oder den Browser-Export mit --gallery-file einspielen.
"""
from __future__ import annotations

import argparse
import html as htmlmod
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data"
GALLERY_URL = "https://playriftbound.com/en-us/card-gallery/"
GITHUB = "https://raw.githubusercontent.com/apitcg/riftbound-tcg-data/main"
RIFTCODEX = "https://api.riftcodex.com"
UA = {"User-Agent": "riftbound-ai-fetch/1.0"}

# Bekannte Sets: Name und Erscheinungstermin (frisch nachgeschlagen, 16.12.2026).
# Neue Set-Kürzel aus den Quellen werden trotzdem aufgenommen, nur ohne Datum.
KNOWN_SETS = {
    "OGN": ("Origins", "2025-10-31"),
    "OGS": ("Origins: Proving Grounds", "2025-10-31"),
    "SFD": ("Spiritforged", "2026-02-13"),
    "UNL": ("Unleashed", "2026-05-08"),
    "VEN": ("Vendetta", "2026-07-31"),
    "RAD": ("Radiance", "2026-10-23"),
    "LGC": ("Legacy", "2027-01-29"),
}
PROMO_SETS = {"OPP", "PR", "JDG"}


def get(url: str, raw: bool = False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read().decode("utf-8")
    return body if raw else json.loads(body)


# ---------- Offizielle Galerie ----------

def _find_card_list(obj):
    """Wie 1_karten.js: die erste Liste mit > 500 Einträgen, die cardType und set haben."""
    stack = [obj]
    while stack:
        o = stack.pop()
        if isinstance(o, list):
            if len(o) > 500 and isinstance(o[0], dict) and o[0].get("cardType") and o[0].get("set"):
                return o
            stack.extend(reversed(o))
        elif isinstance(o, dict):
            stack.extend(reversed(list(o.values())))
    return None


def _val(x):
    return x["value"]["id"] if isinstance(x, dict) and isinstance(x.get("value"), dict) else None


def slim_gallery_card(c: dict) -> dict:
    """Galerie-Rohdaten -> Format von data/playriftbound-cards.json (wie 1_karten.js)."""
    ct = c.get("cardType") or {}
    rich = lambda k: ((c.get(k) or {}).get("richText") or {}).get("body") or ""
    return {
        "id": c["id"], "name": c["name"], "subtitle": c.get("subtitle") or None,
        "set": c["set"]["value"]["id"],
        "set_label": c["set"]["value"].get("label"),
        "type": [t["id"] for t in ct.get("type") or []],
        "supertype": [t["id"] for t in ct.get("superType") or []],
        "rarity": _val(c.get("rarity")),
        "domains": [d["label"] for d in ((c.get("domain") or {}).get("values") or [])],
        "energy": _val(c.get("energy")), "power": _val(c.get("power")), "might": _val(c.get("might")),
        "might_bonus": _val(c.get("mightBonus")),
        "tags": (c.get("tags") or {}).get("tags") or [],
        "text": rich("text"), "effect": rich("effect"),
    }


def gallery_from_html(page: str, source: str = GALLERY_URL) -> dict:
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        raise ValueError("__NEXT_DATA__ nicht gefunden: Seitenaufbau der Galerie geändert?")
    items = _find_card_list(json.loads(htmlmod.unescape(m[1]) if m[1].lstrip().startswith("&") else m[1]))
    if not items:
        raise ValueError("Kartenliste in __NEXT_DATA__ nicht gefunden: Seitenaufbau geändert?")
    return {"source": source, "fetched_at": datetime.now(timezone.utc).isoformat(),
            "cards": [slim_gallery_card(c) for c in items]}


def load_gallery_file(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if text.lstrip().startswith("{"):
        data = json.loads(text)
        if "cards" not in data:
            raise ValueError(f"{path}: kein Galerie-Export (Schlüssel 'cards' fehlt)")
        return data
    return gallery_from_html(text, source=str(path))


def fetch_gallery() -> dict:
    return gallery_from_html(get(GALLERY_URL, raw=True))


# ---------- Riftcodex ----------

def fetch_riftcodex() -> dict:
    page, items = 1, []
    while True:
        data = get(f"{RIFTCODEX}/cards?size=100&page={page}")
        items += data["items"]
        if page >= data.get("pages", 1):
            break
        page += 1
    try:
        sets = get(f"{RIFTCODEX}/sets")
        sets = sets.get("items", sets) if isinstance(sets, dict) else sets
    except Exception:  # noqa: BLE001 - Sets sind nur Zusatzinfo
        sets = []
    return {"fetched_at": datetime.now(timezone.utc).isoformat(), "sets": sets, "cards": items}


def from_github() -> None:
    sets = get(f"{GITHUB}/sets/en.json")
    for s in sets:
        cards = get(f"{GITHUB}/cards/en/{s['id']}.json")
        (OUT / "cards" / f"{s['id']}.json").write_text(json.dumps(cards, indent=1), encoding="utf-8")
        print(f"GitHub {s['id']}: {len(cards)} Karten")


# ---------- Sets und Bericht ----------

def build_sets(gallery: dict | None, riftcodex: dict | None, old: list | None = None) -> list[dict]:
    """Alle Sets aus den Quellen: Kürzel, Name, Termin, Kartenzahl je Quelle."""
    sets: dict[str, dict] = {}
    for s in old or []:
        sid = str(s.get("id", "")).upper()
        if sid and sid.isalpha() and len(sid) <= 4:
            sets[sid] = dict(s)

    def entry(sid: str) -> dict:
        sid = sid.upper()
        name, date = KNOWN_SETS.get(sid, (None, None))
        e = sets.setdefault(sid, {"id": sid})
        e.setdefault("name", name or sid)
        if date and not e.get("releaseDate"):
            e["releaseDate"] = date
        e["promo"] = sid in PROMO_SETS
        return e

    for sid in KNOWN_SETS:          # bekannte, auch noch nicht erschienene Sets (z. B. Legacy)
        entry(sid)
    for s in (riftcodex or {}).get("sets") or []:
        e = entry(s["set_id"])
        e["name"] = KNOWN_SETS.get(e["id"], (s.get("name"),))[0] or s.get("name")
        if s.get("published_on") and not e.get("releaseDate"):
            e["releaseDate"] = s["published_on"][:10]
    for src, key in ((gallery, "gallery_cards"), (riftcodex, "riftcodex_cards")):
        counts: dict[str, int] = {}
        labels: dict[str, str] = {}
        for c in (src or {}).get("cards") or []:
            sid = c["set"] if isinstance(c.get("set"), str) else (c.get("set") or {}).get("set_id", "")
            if not sid:
                continue
            counts[sid.upper()] = counts.get(sid.upper(), 0) + 1
            if c.get("set_label"):
                labels[sid.upper()] = c["set_label"]
        for sid, n in counts.items():
            e = entry(sid)
            e[key] = n
            if sid in labels and sid not in KNOWN_SETS:
                e["name"] = labels[sid]
    return sorted(sets.values(), key=lambda e: (e.get("promo", False), e.get("releaseDate") or "9999", e["id"]))


def report(old_names: set[str]) -> list[str]:
    """Karten je Set, neue Karten und Parser-Abdeckung je Set (nach dem Update)."""
    sys.path.insert(0, str(ROOT))
    from riftbound.cards import load_cards
    from riftbound.effects import script_for

    cards = load_cards()
    new = sorted(set(cards) - old_names)
    by_set: dict[str, list] = {}
    for c in cards.values():
        if not any(t in c.card_type for t in ("Rune", "Battlefield", "Legend")):
            by_set.setdefault(c.set_id, []).append(c)
    L = [f"{len(cards)} Karten geladen, {len(new)} neu", "", "Set  Karten  Parser-Abdeckung"]
    for sid, cs in sorted(by_set.items(), key=lambda x: -len(x[1])):
        tot = sum(script_for(c).sentences for c in cs)
        und = sum(script_for(c).understood for c in cs)
        L.append(f"{sid:<5}{len(cs):>6}  {und / tot if tot else 1:.1%}")
    if new:
        L += ["", "Neue Karten: " + ", ".join(new[:60]) + (" ..." if len(new) > 60 else "")]
    return L


def current_names() -> set[str]:
    sys.path.insert(0, str(ROOT))
    from riftbound.cards import load_cards
    try:
        return set(load_cards())
    except Exception:  # noqa: BLE001 - erster Lauf ohne Daten
        return set()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gallery-file", type=Path, help="Browser-Export (.json) oder gespeicherte Galerie-Seite (.html)")
    ap.add_argument("--no-gallery", action="store_true")
    ap.add_argument("--no-riftcodex", action="store_true")
    ap.add_argument("--github", action="store_true")
    ap.add_argument("--only-sets", action="store_true", help="nichts laden, nur sets.json und Bericht")
    args = ap.parse_args(argv)

    before = current_names()
    gfile, rfile = OUT / "playriftbound-cards.json", OUT / "riftcodex-cards.json"
    gallery = riftcodex = None
    failed = []
    if not args.only_sets:
        if args.gallery_file:
            gallery = load_gallery_file(args.gallery_file)
        elif not args.no_gallery:
            try:
                gallery = fetch_gallery()
            except Exception as e:  # noqa: BLE001
                failed.append(f"Galerie ({GALLERY_URL}): {e}")
        if gallery:
            gfile.write_text(json.dumps(gallery, ensure_ascii=False), encoding="utf-8")
            print(f"Galerie: {len(gallery['cards'])} Karten -> {gfile.relative_to(ROOT)}")
        if not args.no_riftcodex:
            try:
                riftcodex = fetch_riftcodex()
                rfile.write_text(json.dumps(riftcodex, ensure_ascii=False), encoding="utf-8")
                print(f"Riftcodex: {len(riftcodex['cards'])} Karten -> {rfile.relative_to(ROOT)}")
            except Exception as e:  # noqa: BLE001
                failed.append(f"Riftcodex ({RIFTCODEX}): {e}")
        if args.github:
            try:
                from_github()
            except Exception as e:  # noqa: BLE001
                failed.append(f"GitHub: {e}")
    gallery = gallery or (json.loads(gfile.read_text(encoding="utf-8")) if gfile.exists() else None)
    riftcodex = riftcodex or (json.loads(rfile.read_text(encoding="utf-8")) if rfile.exists() else None)
    sets_file = OUT / "sets.json"
    old = json.loads(sets_file.read_text(encoding="utf-8")) if sets_file.exists() else []
    sets = build_sets(gallery, riftcodex, old)
    sets_file.write_text(json.dumps(sets, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(sets)} Sets -> data/sets.json: " + ", ".join(s["id"] for s in sets if not s.get("promo")))
    print("\n".join(report(before)))
    for f in failed:
        print("NICHT GELADEN:", f)
    return 1 if failed and not (gallery or riftcodex) else 0


if __name__ == "__main__":
    sys.exit(main())
