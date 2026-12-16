"""Viele Partien simulieren und auswerten."""
from __future__ import annotations

from dataclasses import dataclass, field

from .decks import Deck
from .engine import Game


@dataclass
class MatchResult:
    deck_a: str
    deck_b: str
    wins_a: int = 0
    wins_b: int = 0
    draws: int = 0
    first_player_wins: int = 0
    turns: list[int] = field(default_factory=list)

    @property
    def games(self) -> int:
        return self.wins_a + self.wins_b + self.draws

    @property
    def winrate_a(self) -> float:
        decided = self.wins_a + self.wins_b
        return self.wins_a / decided if decided else 0.5


def play_match(deck_a: Deck, deck_b: Deck, bot_a_factory, bot_b_factory, games: int = 100,
               seed: int = 0) -> MatchResult:
    res = MatchResult(deck_a.name, deck_b.name)
    for g in range(games):
        game = Game(deck_a, deck_b, seed=seed * 100_003 + g)
        winner = game.play([bot_a_factory(), bot_b_factory()])
        if winner == 0:
            res.wins_a += 1
        elif winner == 1:
            res.wins_b += 1
        else:
            res.draws += 1
        if winner == game.first:
            res.first_player_wins += 1
        res.turns.append(game.turn)
    return res


def round_robin(decks: list[Deck], bot_factory, games: int = 50, seed: int = 0):
    """Jedes Deck gegen jedes. Rückgabe: Matrix winrate[i][j] und Gesamtliste."""
    n = len(decks)
    matrix = [[0.5] * n for _ in range(n)]
    results = []
    for i in range(n):
        for j in range(i + 1, n):
            r = play_match(decks[i], decks[j], bot_factory, bot_factory, games, seed=seed + i * n + j)
            matrix[i][j] = r.winrate_a
            matrix[j][i] = 1 - r.winrate_a
            results.append(r)
    return matrix, results
