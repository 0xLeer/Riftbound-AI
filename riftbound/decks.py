"""Decks: Legende, gewählter Champion, 40er-Hauptdeck, 12 Runen, Schlachtfeld.

Es gibt zwei Wege zu einem Deck:
  * `Deck.from_list(...)`: echte Deckliste (z. B. ein Metadeck), Karten per Name.
  * `auto_deck(...)`: baut automatisch ein Deck für eine Legende, nur aus
    Einheiten (Effekttexte werden noch ignoriert, nur Werte und Keywords
    zählen). Das ist ein Platzhalter, bis Zauber und Effekte umgesetzt sind.
"""
from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass, field

from .cards import Card

MAIN_DECK_SIZE = 40
RUNE_DECK_SIZE = 12
MAX_COPIES = 3


@dataclass
class Deck:
    name: str
    legend: Card
    champion: Card               # gewählter Champion (startet in der Champion-Zone)
    main: list[Card]             # 39 Karten (+ gewählter Champion = 40)
    runes: list[str]             # 12 Domänen, z. B. ["Fury"] * 6 + ["Mind"] * 6
    battlefield: Card | None = None
    battlefields: list[Card] = field(default_factory=list)   # alle (meist 3) Schlachtfelder der Liste (487.5)
    sideboard: list[Card] = field(default_factory=list)
    info: dict = field(default_factory=dict)   # Turnier, Platz, Spieler, Quelle

    @property
    def coverage(self) -> float:
        """Anteil der Karten, deren Text die Engine vollständig umsetzt."""
        cards = self.main + [self.champion]
        return sum(c.fully_supported for c in cards) / len(cards)

    @property
    def domains(self) -> tuple[str, ...]:
        return self.legend.domains

    def validate(self, strict_domains: bool = True) -> list[str]:
        problems = []
        if len(self.main) + 1 != MAIN_DECK_SIZE:
            problems.append(f"Hauptdeck hat {len(self.main) + 1} statt {MAIN_DECK_SIZE} Karten (inkl. Champion)")
        if len(self.runes) != RUNE_DECK_SIZE:
            problems.append(f"Runendeck hat {len(self.runes)} statt {RUNE_DECK_SIZE} Runen")
        for name, n in Counter(c.name for c in self.main + [self.champion]).items():
            if n > MAX_COPIES:
                problems.append(f"{name}: {n} Kopien (max. {MAX_COPIES})")
        for c in self.main + [self.champion]:
            if strict_domains and not set(c.domains) <= set(self.domains):
                problems.append(f"{c.name} passt nicht zu den Domänen {self.domains}")
        if self.champion.champion.lower() != self.legend.champion.lower():
            problems.append("Gewählter Champion passt nicht zur Legende")
        return problems

    @classmethod
    def from_list(cls, cards: dict[str, Card], name: str, legend: str, champion: str,
                  main: dict[str, int], runes: dict[str, int], battlefield: str | None = None) -> "Deck":
        def get(n: str) -> Card:
            if n not in cards:
                raise KeyError(f"Karte nicht gefunden: {n}")
            return cards[n]
        main_cards = [get(n) for n, k in main.items() for _ in range(k)]
        rune_list = [d for d, k in runes.items() for _ in range(k)]
        return cls(name, get(legend), get(champion), main_cards, rune_list,
                   get(battlefield) if battlefield else None)


def _unit_score(c: Card) -> float:
    """Grobe Effizienz: Might pro Kostenpunkt plus kleine Keyword-Boni."""
    cost = max(1, c.energy + c.power)
    bonus = 0.5 * c.keywords.get("ASSAULT", 0) + 0.5 * c.keywords.get("SHIELD", 0)
    bonus += 0.5 * ("TANK" in c.keywords) + 0.4 * ("GANKING" in c.keywords)
    bonus += 0.3 * ("ACCELERATE" in c.keywords) + 0.2 * ("DEFLECT" in c.keywords)
    return (c.might + bonus) / cost


def legends(cards: dict[str, Card]) -> list[Card]:
    return sorted((c for c in cards.values() if c.card_type == "Legend"), key=lambda c: c.name)


def auto_deck(cards: dict[str, Card], legend: Card, rng: random.Random | None = None) -> Deck | None:
    rng = rng or random.Random(0)
    doms = set(legend.domains)
    champs = sorted(
        (c for c in cards.values() if c.card_type == "Champion Unit" and c.champion.lower() == legend.champion.lower()
         and set(c.domains) <= doms),
        key=lambda c: (not c.fully_supported, c.energy + c.power),
    )
    if not champs:
        return None
    chosen = champs[0]

    pool = [c for c in cards.values()
            if c.is_unit and c.domains and set(c.domains) <= doms
            and c.might > 0 and c is not chosen]
    # Karten mit voll umgesetztem Text leicht bevorzugen
    pool.sort(key=lambda c: _unit_score(c) + (0.15 if c.fully_supported else 0), reverse=True)

    # Kurve: möglichst viele günstige Einheiten, ein paar große.
    buckets = {"low": (0, 3, 21), "mid": (4, 5, 12), "high": (6, 99, 7)}
    main: list[Card] = []
    for lo, hi, quota in buckets.values():
        for c in pool:
            if len(main) >= MAIN_DECK_SIZE:
                break
            if lo <= c.energy <= hi and quota > 0:
                k = min(MAX_COPIES, quota)
                main += [c] * k
                quota -= k
    for c in pool:  # auffüllen, falls Buckets zu klein waren
        while len(main) < MAIN_DECK_SIZE - 1 and main.count(c) < MAX_COPIES:
            main.append(c)
    if len(main) < MAIN_DECK_SIZE - 1:
        return None
    main = main[:MAIN_DECK_SIZE - 1]

    d1, d2 = (legend.domains + legend.domains)[:2]
    runes = [d1] * 6 + [d2] * 6
    bfs = [c for c in cards.values() if c.card_type == "Battlefield"]
    return Deck(f"{legend.champion} (Auto)", legend, chosen, main, runes, rng.choice(bfs) if bfs else None)
