"""Kartendaten-Update ohne Handarbeit (scripts/fetch_data.py, Issue #12). Ohne Netz."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import fetch_data  # noqa: E402
from riftbound.cards import _from_official  # noqa: E402
from riftbound.effects import script_for  # noqa: E402


def gallery_raw(i, set_id="LGC", text="<p>When I enter, you may → Kill a gear.</p>"):
    return {"id": f"{set_id.lower()}-{i:03d}-239", "name": f"Testkarte {i}", "subtitle": None,
            "set": {"value": {"id": set_id, "label": "Legacy"}},
            "cardType": {"type": [{"id": "unit"}], "superType": []},
            "rarity": {"value": {"id": "common"}}, "domain": {"values": [{"label": "Calm"}]},
            "energy": {"value": {"id": "5"}}, "power": {"value": {"id": "0"}}, "might": {"value": {"id": "4"}},
            "tags": {"tags": []}, "text": {"richText": {"body": text}}}


def page_with(cards):
    data = {"props": {"pageProps": {"page": {"blades": [{"cards": {"items": cards}}]}}}}
    return f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script></html>'


def test_galerie_seite_wird_gelesen():
    g = fetch_data.gallery_from_html(page_with([gallery_raw(i) for i in range(600)]))
    assert len(g["cards"]) == 600
    c = g["cards"][0]
    assert c["set"] == "LGC" and c["type"] == ["unit"] and c["energy"] == "5" and c["might"] == "4"


def test_neue_legacy_karte_ist_spielbar():
    slim = fetch_data.slim_gallery_card(gallery_raw(41))
    card = _from_official(slim)
    assert card.set_id == "lgc" and card.might == 4
    sc = script_for(card)
    assert sc.on("play") == [("kill_gear", {"max_energy": 99})] and sc.coverage == 1.0


def test_sets_json_nimmt_neue_sets_auf():
    gallery = {"cards": [fetch_data.slim_gallery_card(gallery_raw(i)) for i in range(3)]
               + [fetch_data.slim_gallery_card(gallery_raw(1, set_id="XYZ"))]}
    sets = {s["id"]: s for s in fetch_data.build_sets(gallery, None, [])}
    assert sets["LGC"]["gallery_cards"] == 3 and sets["LGC"]["releaseDate"] == "2027-01-29"
    assert sets["XYZ"]["gallery_cards"] == 1          # unbekanntes neues Set kommt trotzdem dazu
    assert "RAD" in sets and sets["RAD"]["name"] == "Radiance"


def test_galerie_datei_json_export(tmp_path):
    f = tmp_path / "export.json"
    f.write_text(json.dumps({"source": "x", "cards": [fetch_data.slim_gallery_card(gallery_raw(1))]}))
    assert len(fetch_data.load_gallery_file(f)["cards"]) == 1
