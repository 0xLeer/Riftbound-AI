// Schritt 1: Alle Karten aus der offiziellen Kartengalerie exportieren.
// Öffne https://playriftbound.com/en-us/card-gallery/ , dann F12 -> Konsole,
// diesen Code einfügen, Enter. Es wird playriftbound-cards.json heruntergeladen.
// Ziel im Projekt: data/playriftbound-cards.json
(() => {
  const d = JSON.parse(document.getElementById("__NEXT_DATA__").textContent);
  let items = null;
  (function walk(o) {
    if (items || !o || typeof o !== "object") return;
    if (Array.isArray(o)) {
      if (o.length > 500 && o[0] && o[0].cardType && o[0].set) { items = o; return; }
      o.forEach(walk); return;
    }
    Object.values(o).forEach(walk);
  })(d);
  if (!items) { alert("Kartenliste nicht gefunden – Seitenaufbau geändert?"); return; }
  const v = (x) => (x && x.value ? x.value.id : null);
  const slim = items.map((c) => ({
    id: c.id, name: c.name, subtitle: c.subtitle || null, set: c.set.value.id,
    type: (c.cardType.type || []).map((t) => t.id), supertype: (c.cardType.superType || []).map((t) => t.id),
    rarity: v(c.rarity), domains: ((c.domain && c.domain.values) || []).map((x) => x.label),
    energy: v(c.energy), power: v(c.power), might: v(c.might), might_bonus: v(c.mightBonus),
    tags: c.tags ? c.tags.tags : [], text: c.text && c.text.richText ? c.text.richText.body : "",
    effect: c.effect && c.effect.richText ? c.effect.richText.body : "",
  }));
  const blob = new Blob([JSON.stringify({ source: location.href, fetched_at: new Date().toISOString(), cards: slim })],
    { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "playriftbound-cards.json"; a.click();
  console.log(`${slim.length} Karten exportiert`);
})();
