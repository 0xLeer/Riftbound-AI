"""Kartendaten laden und in ein einheitliches Modell übersetzen.

Quelle: data/cards/*.json (Community-Datensatz apitcg/riftbound-tcg-data).
Alternative Artworks (Showcase, Alternate Art, Overnumbered) werden über den
Namen zusammengefasst, damit jede Karte genau einmal existiert.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "cards"

UNIT_TYPES = {"Unit", "Champion Unit", "Signature Unit"}

# Keywords, die die Engine aktuell wirklich versteht.
SUPPORTED_KEYWORDS = {"ACCELERATE", "ASSAULT", "SHIELD", "TANK", "GANKING", "DEFLECT"}

_TAG_RE = re.compile(r"<[^>]+>")
_REMINDER_RE = re.compile(r"\([^)]*\)")


def _int(value) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return 0


def clean_text(text: str | None) -> str:
    import html
    return html.unescape(_TAG_RE.sub("", text or "")).strip()


@dataclass(frozen=True)
class Card:
    id: str
    name: str
    set_id: str
    card_type: str
    domains: tuple[str, ...]
    energy: int
    power: int
    might: int
    text: str
    rarity: str | None
    keywords: dict = field(default_factory=dict, hash=False, compare=False)
    tags: tuple = field(default=(), hash=False, compare=False)   # Typen wie "Mech", "Dragon" (Stammes-Effekte)

    @property
    def champion(self) -> str:
        """'Draven - Showboat' -> 'Draven'."""
        return re.split(r" - |, ", self.name)[0].strip()

    @property
    def is_unit(self) -> bool:
        return self.card_type in UNIT_TYPES

    @property
    def rules_text_without_keywords(self) -> str:
        """Kartentext ohne Erinnerungstext und ohne unterstützte Keywords.

        Bleibt etwas übrig, hat die Karte Effekte, die die Engine noch ignoriert.
        """
        t = _REMINDER_RE.sub("", self.text)
        for kw in SUPPORTED_KEYWORDS:
            t = re.sub(rf"\b{kw}\b(\s*\d+)?", "", t)
        return re.sub(r"[\s.,]+", " ", t).strip()

    @property
    def fully_supported(self) -> bool:
        return self.is_unit and not self.rules_text_without_keywords


def parse_keywords(text: str) -> dict:
    """Liest einfache Keywords aus dem Kartentext.

    ASSAULT/SHIELD ohne Zahl bedeuten +1 (laut Erinnerungstext der Karten).
    Bedingte Keywords ("If you've discarded ... I have ASSAULT") werden nur
    erkannt, wenn das Keyword am Anfang einer Zeile steht.
    """
    kws: dict[str, int] = {}
    # Stärke steht oft nur im Erinnerungstext: "ASSAULT (+2 Might while I'm an attacker.)"
    for kw in ("ASSAULT", "SHIELD"):
        m = re.search(rf"^{kw}\s*(\d+)?\s*\(\+(\d+) Might", text, re.M)
        if m:
            kws[kw] = int(m.group(1) or m.group(2))
    for line in text.splitlines():
        line = _REMINDER_RE.sub("", line).strip()
        # Nur Keywords am Zeilenanfang zählen ("TANK", "ASSAULT 2", "DEFLECT, GANKING"),
        # der Rest der Zeile ist Effekttext.
        head = re.match(r"^((?:[A-Z]{4,}(?:\s+\d+)?\s*,?\s*)+)", line)
        if not head:
            continue
        for kw, num in re.findall(r"\b([A-Z]{4,})\b(?:\s+(\d+))?", head.group(1)):
            if kw in SUPPORTED_KEYWORDS:
                kws.setdefault(kw, int(num) if num else 1)
    return kws


def _from_raw(raw: dict) -> Card:
    text = clean_text(raw.get("description"))
    name = re.sub(r"\s*\((Alternate Art|Overnumbered|Showcase|Signature|Starter|Promo)[^)]*\)\s*$", "", raw["name"].strip())
    domains = tuple(d for d in (raw.get("domain") or "").split(";") if d)
    return Card(
        id=raw["id"],
        name=name,
        set_id=raw["set"]["id"],
        card_type=(raw.get("cardType") or "").split(";")[0],
        domains=domains,
        energy=_int(raw.get("energyCost")),
        power=_int(raw.get("powerCost")),
        might=_int(raw.get("might")),
        text=text,
        rarity=raw.get("rarity"),
        keywords=parse_keywords(text),
    )


RIFTCODEX_FILE = DATA_DIR.parent / "riftcodex-cards.json"
_VARIANT_RE = re.compile(r"\s*\((Alternate Art|Overnumbered|Showcase|Signature|Starter|Promo)[^)]*\)\s*$")


def _normalize_keywords(text: str) -> str:
    """Riftcodex-Text ins interne Format bringen.

    "[Assault 2] (+2 :rb_might: while ...)When you play me, discard 1."
    -> "ASSAULT 2 (+2 Might while ...)\\nWhen you play me, discard 1."
    Nur Keywords ganz am Anfang sind Keyword-Zeilen; [Buff] mitten im Satz ist ein Verb.
    """
    text = text.replace(":rb_might:", "Might").replace(":rb_exhaust:", "exhaust")
    text = re.sub(r":rb_energy_(\d+):", r"\1", text)     # Energiekosten als Zahl behalten
    text = re.sub(r":rb_rune_[a-z]+:", "R", text)          # Power-Symbol -> R
    text = re.sub(r":rb_[a-z0-9_]+:", "", text)
    lines = []
    while True:
        m = re.match(r"\s*\[([A-Za-z\-]+)(\s+\d+)?\]\s*(\([^)]*\))?", text)
        if not m:
            break
        lines.append(m.group(1).upper() + (m.group(2) or "") + (" " + m.group(3) if m.group(3) else ""))
        text = text[m.end():]
    text = re.sub(r"\[([A-Za-z\-]+)(\s+\d+)?\]", lambda m: m.group(1).upper() + (m.group(2) or ""), text)
    return "\n".join(lines + [text.strip()]).strip()


def _from_riftcodex(raw: dict) -> Card | None:
    cls = raw.get("classification") or {}
    ctype = cls.get("type")
    if not ctype:
        return None
    sup = (cls.get("supertype") or "").strip()
    if sup.lower() == "token":
        ctype = f"Token {ctype}"
    elif ctype == "Unit" and sup.lower() == "champion":
        ctype = "Champion Unit"
    elif sup.lower() == "signature" and ctype in ("Unit", "Spell", "Gear"):
        ctype = f"Signature {ctype}"
    attrs = raw.get("attributes") or {}
    text = _normalize_keywords(clean_text((raw.get("text") or {}).get("plain")))
    return Card(
        id=raw.get("riftbound_id") or raw["id"],
        name=_VARIANT_RE.sub("", raw["name"].strip()),
        set_id=(raw.get("set") or {}).get("set_id", "").lower(),
        card_type=ctype,
        domains=tuple(cls.get("domain") or ()),
        energy=_int(attrs.get("energy")),
        power=_int(attrs.get("power")),
        might=_int(attrs.get("might")),
        text=text,
        rarity=cls.get("rarity"),
        keywords=parse_keywords(text),
        tags=tuple(raw.get("tags") or ()),
    )


def load_riftcodex(path: Path = RIFTCODEX_FILE) -> dict[str, Card]:
    data = json.loads(path.read_text(encoding="utf-8"))
    cards: dict[str, Card] = {}
    # Normale Drucke vor Varianten, damit die Grundversion gewinnt
    raws = sorted(data["cards"], key=lambda r: any((r.get("metadata") or {}).get(k)
                                                    for k in ("alternate_art", "overnumbered", "signature")))
    for raw in raws:
        card = _from_riftcodex(raw)
        if card:
            cards.setdefault(card.name, card)
    return cards


OFFICIAL_FILE = DATA_DIR.parent / "playriftbound-cards.json"
_TYPE_MAP = {"unit": "Unit", "spell": "Spell", "gear": "Gear", "legend": "Legend",
             "battlefield": "Battlefield", "rune": "Rune"}


def _official_text(html: str) -> str:
    html = re.sub(r"<br\s*/?>|</p>\s*<p>", "\n", html or "")
    lines = [_normalize_keywords(clean_text(line)) for line in html.split("\n")]
    return "\n".join(line for line in lines if line)


def _from_official(raw: dict) -> Card | None:
    if not raw.get("type"):
        return None
    base = _TYPE_MAP.get(raw["type"][0], raw["type"][0].title())
    sup = raw.get("supertype") or []
    if "token" in sup:
        ctype = f"Token {base}"
    elif "champion" in sup and base == "Unit":
        ctype = "Champion Unit"
    elif "signature" in sup:
        ctype = f"Signature {base}"
    else:
        ctype = base
    name = raw["name"].strip() + (f" - {raw['subtitle'].strip()}" if raw.get("subtitle") else "")
    if base == "Legend" and raw.get("tags"):
        # Legenden heißen in der Galerie nur "Bashful Bloom", der Champion steht in den Tags
        name = f"{raw['tags'][0]} - {raw['name'].strip()}"
    text = "\n".join(t for t in (_official_text(raw.get("text")), _official_text(raw.get("effect"))) if t)
    return Card(
        id=raw["id"], name=name, set_id=raw["set"].lower(), card_type=ctype,
        domains=tuple(raw.get("domains") or ()), energy=_int(raw.get("energy")),
        power=_int(raw.get("power")), might=_int(raw.get("might")), text=text,
        rarity=raw.get("rarity"), keywords=parse_keywords(text), tags=tuple(raw.get("tags") or ()),
    )


def load_official(path: Path = OFFICIAL_FILE) -> dict[str, Card]:
    """Offizielle Kartengalerie (playriftbound.com), alle Sets inkl. Radiance."""
    raws = json.loads(path.read_text(encoding="utf-8"))["cards"]
    # Grunddrucke ("ven-135-166") vor Varianten ("ven-135a-166", Showcase)
    raws.sort(key=lambda r: (bool(re.search(r"-\d+[a-z*]", r["id"])), r.get("rarity") == "showcase"))
    cards: dict[str, Card] = {}
    for raw in raws:
        card = _from_official(raw)
        if card:
            cards.setdefault(card.name, card)
    return cards


EXTRA_FILE = DATA_DIR.parent / "extra-cards.json"


def load_extra(path: Path = EXTRA_FILE) -> dict[str, Card]:
    """Karten, die in keiner Datenbank stehen, von riftdecks.com nachgetragen."""
    cards = {}
    for r in json.loads(path.read_text(encoding="utf-8"))["cards"]:
        text = _normalize_keywords(r.get("text", ""))
        c = Card(id=r["id"], name=r["name"], set_id=r.get("set", ""), card_type=r["type"],
                 domains=tuple(r.get("domains") or ()), energy=_int(r.get("energy")),
                 power=_int(r.get("power")), might=_int(r.get("might")), text=text,
                 rarity=r.get("rarity"), keywords=parse_keywords(text))
        cards[c.name] = c
    return cards


def card_key(name: str) -> str:
    """Namen aus Decklisten abgleichen: 'Sett, The Boss' == 'Sett - The Boss'."""
    n = name.lower().replace("’", "'").replace(",", " -")
    return re.sub(r"[^a-z0-9]+", "", n)


def mit_effektdaten(card: Card) -> Card:
    """Kartentyp und Keywords aus data/effekte/<set>.json (#86), wenn die Karte dort übersetzt ist.

    "typ" korrigiert Galerie-Einträge, deren Typ dem Kartentext widerspricht (z. B. eine Karte mit
    DEPLOY als "Unit"); "keywords" ersetzt die Regex-Erkennung aus parse_keywords."""
    from .effektdaten import eintrag
    e = eintrag(card.name, card.text)
    if e is None or "behandelt_in" in e:
        return card
    neu = {}
    if e.get("typ") and e["typ"] != card.card_type:
        neu["card_type"] = e["typ"]
    if "keywords" in e and e["keywords"] != card.keywords:
        neu["keywords"] = dict(e["keywords"])
    return replace(card, **neu) if neu else card


def load_cards(data_dir: Path = DATA_DIR) -> dict[str, Card]:
    """Alle Karten, nach Name eindeutig.

    Reihenfolge der Quellen: offizielle Kartengalerie (alle Sets inkl. Radiance),
    dann Riftcodex, dann der ältere GitHub-Datensatz in data/cards/.
    """
    if data_dir == DATA_DIR and (OFFICIAL_FILE.exists() or RIFTCODEX_FILE.exists()):
        # Quellen zusammenführen: offizielle Galerie gewinnt, die anderen füllen Lücken
        merged: dict[str, Card] = {}
        sources = []
        if OFFICIAL_FILE.exists():
            sources.append(load_official())
        if EXTRA_FILE.exists():
            sources.append(load_extra())
        if RIFTCODEX_FILE.exists():
            sources.append(load_riftcodex())
        sources.append(load_github(data_dir))
        seen: set[str] = set()
        for src in sources:
            for name, card in src.items():
                k = card_key(name)  # "Sett, Kingpin" und "Sett - Kingpin" sind dieselbe Karte
                if k not in seen:
                    seen.add(k)
                    merged[name] = mit_effektdaten(card)
        return merged
    return load_github(data_dir)


def load_github(data_dir: Path = DATA_DIR) -> dict[str, Card]:
    """Älterer GitHub-Datensatz (apitcg/riftbound-tcg-data), nur bis Spiritforged."""
    cards: dict[str, Card] = {}
    for path in sorted(data_dir.glob("*.json")):
        for raw in json.loads(path.read_text(encoding="utf-8")):
            if not raw.get("cardType"):
                continue  # Booster, Displays usw.
            card = _from_raw(raw)
            cards.setdefault(card.name, card)
    return cards


def coverage_report(cards: dict[str, Card]) -> str:
    units = [c for c in cards.values() if c.is_unit]
    full = [c for c in units if c.fully_supported]
    spells = [c for c in cards.values() if "Spell" in c.card_type]
    gear = [c for c in cards.values() if "Gear" in c.card_type]
    return (
        f"Karten gesamt (eindeutig): {len(cards)}\n"
        f"Einheiten: {len(units)}, davon vollständig von der Engine abgedeckt: {len(full)}\n"
        f"Zauber (noch nicht spielbar): {len(spells)}\n"
        f"Ausrüstung (noch nicht spielbar): {len(gear)}"
    )
