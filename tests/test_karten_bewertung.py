"""Tests für scripts/karten_bewertung.py (Karten-Bewertung ohne Simulation, #51)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import karten_bewertung as kb  # noqa: E402


def card(**kw):
    base = {"name": "X", "subtitle": None, "set": "OGN", "type": ["unit"], "supertype": [], "rarity": "common",
            "domains": ["Fury"], "energy": 2, "power": None, "might": 2, "tags": [], "text": ""}
    base.update(kw)
    return base


def test_spearman_mit_gleichstand():
    assert kb.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert kb.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == pytest.approx(-1.0)
    assert kb.ranks([5, 1, 5, 2]) == [3.5, 1.0, 3.5, 2.0]
    assert kb.spearman([0, 0, 0], [1, 2, 3]) == 0.0  # konstante Vorhersage


def test_ridge_findet_steigung():
    X = [[float(i), float(i % 3)] for i in range(30)]
    y = [2.0 * a - 1.0 * b + 3.0 for a, b in X]
    r = kb.Ridge(1e-6).fit(X, y)
    assert r.raw_coef() == pytest.approx([2.0, -1.0], abs=1e-4)
    assert r.predict([[10.0, 1.0]])[0] == pytest.approx(22.0, abs=1e-3)


def test_merkmale_schluesselwoerter_und_effekte():
    c = card(text="<p>[Assault 2] (+2 :rb_might: while attacking.)<br />[Tank] When you play me, draw 1.</p>")
    f = kb.features(c)
    assert f["kw_assault"] == 2 and f["kw_tank"] == 1 and f["fx_draw"] == 1
    assert f["might"] == 2 and f["is_unit"] == 1


def test_schaden_nimmt_groessten_wert_nicht_summe():
    c = card(type=["spell"], might=None, text="[Action] Deal 2 to a unit. If it's attacking, deal 4 to it instead.")
    assert kb.features(c)["fx_damage"] == 4


def test_erinnerungstext_zaehlt_nicht():
    c = card(text="[Reaction] (Play any time, even before spells and abilities resolve. Draw 1.)")
    assert kb.features(c)["fx_draw"] == 0


def test_kartentyp_ohne_typ_im_export():
    assert kb.card_type(card(type=[], might=5)) == "unit"
    assert kb.card_type(card(type=[], might=None, text=":rb_exhaust:: Draw 1.")) == "gear"
    assert kb.card_type(card(type=[], might=None, text="Deal 3 to a unit.")) == "spell"
    assert kb.card_type(card(type=[], energy=None, might=None)) is None  # Regel-Hilfskarte
    assert kb.card_type(card(type=["legend"])) is None


def test_spielrate_nur_passende_decks():
    legends = {kb.key("Annie, Dark Child"): {"name": "Dark Child", "tags": ["Annie"], "domains": ["Fury", "Chaos"]},
               kb.key("Garen, Might"): {"name": "Might", "tags": ["Garen"], "domains": ["Body", "Order"]}}
    decks = [
        {"sections": {"legend": [[1, "Annie, Dark Child"]], "unit": [[3, "Fire Pup"]], "spell": [[2, "Burn It"]]}},
        {"sections": {"legend": [[1, "Annie, Dark Child"]], "unit": [[3, "Other"]]}},
        {"sections": {"legend": [[1, "Garen, Might"]], "unit": [[3, "Fire Pup"]]}},  # passt nicht (Domänen)
    ]
    pup = card(name="Fire Pup", domains=["Fury"])
    sig = card(name="Burn It", subtitle="Annie", type=["spell"], supertype=["signature"], tags=["Annie"],
               domains=["Fury"])
    rates = kb.play_rates([pup, sig], decks, legends)
    assert rates["Fire Pup"] == (1, 2)
    assert rates["Burn It - Annie"] == (1, 2)


def test_signature_nur_fuer_eigenen_champion():
    legends = {kb.key("Jinx, Loose Cannon"): {"name": "Loose Cannon", "tags": ["Jinx"], "domains": ["Fury", "Chaos"]}}
    decks = [{"sections": {"legend": [[1, "Jinx, Loose Cannon"]], "unit": []}}]
    sig = card(name="Burn It", subtitle="Annie", type=["spell"], supertype=["signature"], tags=["Annie"])
    assert kb.play_rates([sig], decks, legends)["Burn It - Annie"] == (0, 0)


def test_bootstrap_gleiche_vorhersage_gibt_null():
    y = [0.1, 0.5, 0.2, 0.9, 0.0, 0.3]
    a = [1, 5, 2, 9, 0, 3]
    assert kb.bootstrap_diff(y, a, a, n=200) == (0.0, 0.0)


def test_baseline_might_pro_kosten():
    assert kb.might_per_cost(card(energy=3, power=1, might=4)) == pytest.approx(1.0)
    assert kb.might_per_cost(card(type=["spell"], energy=0, might=None)) == 0.0


def test_echte_daten_laden_und_neuestes_set():
    cards, target, rates, newest = kb.prepare()
    assert newest == "RAD"
    assert len(cards) > 800
    assert all(0.0 <= target[kb.full_name(c)] <= 1.0 for c in cards)
    assert not any(kb.full_name(c) in kb.BANNED for c in cards)


def test_ausruestung_mit_might_bonus_ist_keine_einheit():
    c = card(type=[], might=1, text="[Quick-Draw] [Equip] :rb_energy_1: [Tank]")
    assert kb.card_type(c) == "gear"


def _galerie(tmp_path, cards):
    import json
    p = tmp_path / "cards.json"
    p.write_text(json.dumps({"cards": cards}), encoding="utf-8")
    return p


def test_load_cards_showcase_token_bann_domaenen(tmp_path):
    cards = [
        card(name="Pup", set="SFD", rarity="common"),
        card(name="Pup", set="OGN", rarity="showcase"),
        card(name="Pup", set="RAD", rarity="common"),           # Nachdruck: frühester Nicht-Showcase zählt
        card(name="Sprite", supertype=["token"]),
        card(name="Called Shot", type=["spell"], might=None),   # gebannt
        card(name="Farblos", domains=[]),                       # Export ohne Domänen
        card(name="Leg", type=["legend"]),
    ]
    out = kb.load_cards(_galerie(tmp_path, cards))
    assert [(c["name"], c["set"]) for c in out] == [("Pup", "SFD")]


def test_kein_datenleck_aus_dem_neuesten_set():
    # Kurve, Modell und λ-Wahl dürfen sich nicht ändern, wenn man die Spielraten des neuesten Sets verändert.
    cards, target, _, newest = kb.prepare()
    old, new = kb.split_sets(cards, newest)
    old = old[::4]  # kleiner, damit der Test schnell bleibt
    fake = dict(target)
    for c in new:
        fake[kb.full_name(c)] = 1.0 - fake[kb.full_name(c)]
    curve1, m1 = kb.fit_model(old, target, 100.0)
    curve2, m2 = kb.fit_model(old, fake, 100.0)
    assert m1.w == m2.w
    assert kb.predict(new, curve1, m1) == kb.predict(new, curve2, m2)
    assert all(c["set"] != newest for c in old)
