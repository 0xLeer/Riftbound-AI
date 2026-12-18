"""Echte Turnier-Decklisten laden (data/meta_decks.json).

Format pro Deck (so wie es scripts/scrape_riftdecks.js erzeugt):
  {"event": ..., "date": ..., "place": 1, "player": ..., "url": ...,
   "sections": {"legend": [[1, "Kennen, Heart of the Tempest"]],
                "champion": [[1, "Kennen, Keeper of Balance"]],
                "unit": [[3, "Tideturner"], ...], "gear": [...], "spell": [...],
                "battlefields": [[1, "Minefield"], ...], "runes": [[12, "Chaos Rune"]],
                "sideboard": [...]}}
"""
from __future__ import annotations

import json
from pathlib import Path

from .cards import Card, card_key
from .decks import Deck

META_FILE = Path(__file__).resolve().parent.parent / "data" / "meta_decks.json"
MAIN_SECTIONS = ("unit", "gear", "spell")


class CardIndex:
    def __init__(self, cards: dict[str, Card]):
        self.by_key = {card_key(n): c for n, c in cards.items()}
        self.missing: set[str] = set()

    def get(self, name: str) -> Card | None:
        c = self.by_key.get(card_key(name))
        if c is None:
            self.missing.add(name)
        return c


def _expand(idx: CardIndex, rows) -> list[Card]:
    out = []
    for n, name in rows or []:
        c = idx.get(name)
        if c:
            out += [c] * n
    return out


def deck_from_record(rec: dict, idx: CardIndex) -> Deck | None:
    s = rec.get("sections") or {}
    if not s.get("legend") or not s.get("champion"):
        return None
    legend = idx.get(s["legend"][0][1])
    champion = idx.get(s["champion"][0][1])
    if not legend or not champion:
        return None
    main = []
    for sec in MAIN_SECTIONS:
        main += _expand(idx, s.get(sec))
    runes = []
    for n, name in s.get("runes") or []:
        runes += [name.replace(" Rune", "").strip()] * n
    bfs = _expand(idx, s.get("battlefields"))
    place = rec.get("place")
    label = f"{legend.champion} ({rec.get('event_short', '')} #{place})" if place else legend.champion
    return Deck(
        name=label, legend=legend, champion=champion, main=main, runes=runes,
        battlefield=bfs[0] if bfs else None, battlefields=bfs, sideboard=_expand(idx, s.get("sideboard")),
        info={k: rec.get(k) for k in ("event", "event_short", "date", "place", "player", "url", "players")},
    )


def load_meta_decks(cards: dict[str, Card], path: Path = META_FILE) -> tuple[list[Deck], set[str]]:
    idx = CardIndex(cards)
    decks = []
    for rec in json.loads(path.read_text(encoding="utf-8"))["decks"]:
        d = deck_from_record(rec, idx)
        if d:
            decks.append(d)
    return decks, idx.missing
