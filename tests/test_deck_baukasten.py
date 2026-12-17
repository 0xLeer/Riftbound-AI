"""Tests für scripts/deck_baukasten.py (Deckbau ohne Simulation, Rückwärtstest)."""
import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import deck_baukasten as db  # noqa: E402
import karten_bewertung as kb  # noqa: E402

LEG = {"name": "Test", "tags": ["Annie"], "domains": ["Fury", "Chaos"]}


def card(name, energy=2, might=2, typ="unit", doms=("Fury",), sup=(), tags=()):
    return {"name": name, "subtitle": None, "set": "OGN", "type": [typ], "supertype": list(sup), "rarity": "common",
            "domains": list(doms), "energy": energy, "power": None, "might": might if typ == "unit" else None,
            "tags": list(tags), "text": ""}


def pool():
    cs = [card(f"U{i}", energy=1 + i % 7) for i in range(30)]
    cs += [card(f"S{i}", energy=1 + i % 5, typ="spell") for i in range(10)]
    cs += [card("Annie - Fiery", energy=5, sup=["champion"], tags=["Annie"])]
    cs += [card("Sig A", typ="spell", sup=["signature"], tags=["Annie"]),
           card("Sig B", typ="spell", sup=["signature"], tags=["Annie"]),
           card("Fremd", typ="spell", sup=["signature"], tags=["Jinx"]),
           card("Blau", doms=("Mind",))]
    return cs


def test_pool_nur_eigene_domaenen_und_signature():
    names = {c["name"] for c in db.legal_pool(pool(), LEG)}
    assert "Blau" not in names and "Fremd" not in names and "Sig A" in names


def test_deckregeln_eingehalten():
    p = db.legal_pool(pool(), LEG)
    by = {kb.full_name(c): c for c in p}
    ch, deck = db.build(p, LEG, lambda c: -kb.cost(c) + (5 if "signature" in c["supertype"] else 0))
    assert ch is not None and ch["name"] == "Annie - Fiery"
    assert sum(deck.values()) == db.MAIN
    assert max(deck.values()) <= db.MAX_COPIES
    assert deck.get("Annie - Fiery", 0) + 1 <= db.MAX_COPIES          # Champion zählt mit
    assert sum(v for k, v in deck.items() if "signature" in by[k]["supertype"]) <= db.MAX_SIGNATURE
    assert sum(v for k, v in deck.items() if kb.card_type(by[k]) == "unit") >= db.MIN_UNITS


def test_kostenkurve_bucket():
    assert db.bucket(card("a", energy=0)) == 0
    assert db.bucket(card("a", energy=3)) == 1
    assert db.bucket(card("a", energy=9)) == 4


def test_ueberlappung_und_radiance_quote():
    ch = card("Annie - Fiery")
    deck = Counter({"A": 3, "B": 3})
    copies = Counter({"Annie - Fiery": 1, "A": 1.5, "C": 3})
    assert db.overlap(ch, deck, copies) == pytest.approx((1 + 1.5) / 40)
    share = Counter({"A": 0.5, "C": 0.9, "B": 0.1})
    set_of = {"A": "RAD", "B": "RAD", "C": "RAD", "Annie - Fiery": "OGN"}
    prec, rec, ns, nr = db.rad_scores(ch, deck, share, set_of, "RAD")
    assert (prec, rec, ns, nr) == (0.5, 0.5, 2, 2)


def test_echtes_profil_mittelt_kopien_und_findet_signature():
    decks = [{"sections": {"unit": [[3, "Pup"]], "spell": [[1, "Showstopper"]]}},
             {"sections": {"unit": [[1, "Pup"]]}}]
    names = {kb.key("Pup"): "Pup", kb.key("Showstopper"): "Showstopper - Annie"}
    copies, share = db.real_profile(decks, names)
    assert copies["Pup"] == pytest.approx(2.0) and share["Pup"] == pytest.approx(1.0)
    assert copies["Showstopper - Annie"] == pytest.approx(0.5) and share["Showstopper - Annie"] == pytest.approx(0.5)


def test_zufallsbau_reproduzierbar():
    import random
    p = db.legal_pool(pool(), LEG)

    def bau():
        rng = random.Random(1)
        vals = {kb.full_name(c): rng.random() for c in p}
        return db.build(p, LEG, lambda c: vals[kb.full_name(c)])[1]
    assert bau() == bau()
