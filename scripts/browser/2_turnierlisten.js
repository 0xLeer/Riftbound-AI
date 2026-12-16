// Schritt 2: Turnierergebnisse + die 3 bestplatzierten Listen pro Legende sammeln.
// Öffne https://riftdecks.com/riftbound-tournaments , F12 -> Konsole, Code einfügen,
// oben die drei Einstellungen anpassen, Enter. Dauert ca. 10–20 Minuten
// (Fortschritt in der Konsole). Am Ende wird meta_top3.json heruntergeladen.
// Ziel im Projekt: data/meta_top3.json, danach `python scripts/import_meta.py`.
// Hinweis: Chrome fragt beim ersten Mal evtl., ob die Seite mehrere Dateien
// herunterladen darf – erlauben.

const SINCE = "2026-11-23";       // Turniere ab diesem Datum (z. B. Set-Release oder letzter Bann)
const META_TAG = "RAD POSTBAN";   // Metagame-Kürzel, wie es auf riftdecks.com in den Listen steht
const MIN_PLAYERS = 64;           // nur Turniere ab dieser Größe

(async () => {
  const frame = (u, ready, ms = 15000) => new Promise((res) => {
    const f = document.createElement("iframe");
    f.style.cssText = "position:absolute;left:-9999px;width:1200px;height:2000px"; f.src = u;
    document.body.appendChild(f); const t0 = Date.now();
    const chk = () => { let doc = null; try { doc = f.contentDocument; } catch (e) {}
      if ((doc && doc.body && ready(doc)) || Date.now() - t0 > ms) res({ doc, f }); else setTimeout(chk, 300); };
    f.onload = () => setTimeout(chk, 300);
  });
  const parseDeck = (t, url) => {
    const by = t.match(/a deck by ([^\n]+)/i);
    const i = t.indexOf("LEGEND ("), j = t.indexOf("BUY THIS DECK");
    const body = i < 0 ? "" : t.slice(i, j > i ? j : undefined);
    const out = { url, player: by ? by[1].trim() : null, sections: {} }; let cur = null;
    for (const line of body.split("\n")) { const s = line.trim(); if (!s) continue;
      const sec = s.match(/^([A-Z]+) \((\d+)\)$/); if (sec) { cur = sec[1].toLowerCase(); out.sections[cur] = []; continue; }
      const c = s.match(/^(\d+)\s+(.+?)\s+\$[\d.,]+$/) || s.match(/^(\d+)\s+(.+)$/); if (c && cur) out.sections[cur].push([+c[1], c[2].trim()]); }
    return out;
  };
  // 1) Turniere sammeln
  const events = []; let stop = false;
  for (let p = 1; p <= 80 && !stop; p++) {
    const h = await (await fetch("https://riftdecks.com/riftbound-tournaments?page=" + p)).text();
    const d = new DOMParser().parseFromString(h, "text/html");
    for (const tr of d.querySelectorAll("tr")) {
      const a = tr.querySelector('a[href*="tournament-decks-"]'); if (!a) continue;
      const tx = tr.textContent.replace(/\s+/g, " ").trim(); const m = tx.match(/^(\d{4}-\d{2}-\d{2}) (.+?) Constructed/); if (!m) continue;
      const pl = tx.match(/(\d[\d,]*) [A-Z]{2}\s*$/) || tx.match(/ (\d[\d,]*) ?[A-Z]*$/);
      if (m[1] < SINCE) { stop = true; break; }
      if (m[2].includes(META_TAG)) events.push({ date: m[1], name: a.textContent.trim(), url: a.href, players: pl ? +pl[1].replace(/,/g, "") : 0 });
    }
  }
  const big = events.filter((e) => e.players >= MIN_PLAYERS);
  console.log(`${events.length} Turniere seit ${SINCE}, davon ${big.length} mit ${MIN_PLAYERS}+ Spielern`);
  // 2) Platzierungen
  const rows = [];
  for (const ev of big) { const seen = new Set();
    for (let p = 1; p <= 15; p++) {
      const r = await frame(ev.url + "?page=" + p, (d) => d.body.innerText.includes("Other Tournaments"));
      const txt = r.doc ? r.doc.body.innerText : ""; const pm = txt.match(/PLAYERS\s*\n\s*([\d,]+) Players/);
      const players = pm ? +pm[1].replace(/,/g, "") : ev.players; let added = 0;
      for (const tr of r.doc ? [...r.doc.querySelectorAll("tbody tr")] : []) {
        const tx = tr.innerText.replace(/\s+/g, " ").trim();
        const m = tx.match(/^(?:(\d+)(?:st|nd|rd|th)|Top\s?(\d+))\s+(?:\d+-\d+-\d+\s+)?(.+?)\s+(?:Unavailable\s+)?by\s+(.+?)\s+(?:RAD|Submit|\$|[A-Z]{3})/i);
        if (!m) continue; const a = tr.querySelector('a[href*="/riftbound-metagame/deck-"]');
        const key = m[1] + "|" + m[4]; if (seen.has(key)) continue; seen.add(key);
        rows.push({ rank: +(m[1] || m[2]), legend: m[3].trim(), player: m[4].trim(), link: a ? a.href : null, event: ev.name, players, date: ev.date }); added++;
      }
      r.f.remove(); const pg = txt.match(/Page (\d+) of (\d+)/); if (!added || !pg || +pg[1] >= +pg[2]) break;
    }
    console.log(`Platzierungen: ${ev.name} (${rows.length} gesamt)`);
  }
  // 3) Pro Legende die 3 besten Listen (Platz/Teilnehmer)
  const by = {}; for (const r of rows) { if (!r.link || !/, /.test(r.legend)) continue; (by[r.legend] = by[r.legend] || []).push({ ...r, score: r.rank / r.players }); }
  const decks = [];
  for (const [leg, arr] of Object.entries(by)) {
    arr.sort((a, b) => a.score - b.score || b.players - a.players); const used = new Set(); let k = 0;
    for (const s of arr) { if (k >= 3) break; if (used.has(s.player)) continue; used.add(s.player);
      const r = await frame(s.link, (d) => { const t = d.body.innerText; return t.includes("RUNES (") && t.includes("BUY THIS DECK"); });
      const t = r.doc ? r.doc.body.innerText : ""; r.f.remove(); const dk = parseDeck(t, s.link);
      if (!dk.sections.legend) continue;
      decks.push({ ...dk, event: s.event, event_short: s.event.slice(0, 40), date: s.date, players: s.players, place: s.rank, legend_rank: k + 1 }); k++; }
    console.log(`Listen: ${leg} (${k})`);
  }
  const evs = [...new Map(rows.map((r) => [r.event, { name: r.event, date: r.date, players: r.players }])).values()];
  const payload = { source: "https://riftdecks.com", since: SINCE, meta: META_TAG, fetched_at: new Date().toISOString(), decks, events: evs,
    rows: rows.map((r) => ({ rank: r.rank, legend: r.legend, players: r.players, event: r.event, date: r.date, linked: !!r.link })) };
  const blob = new Blob([JSON.stringify(payload)], { type: "application/json" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "meta_top3.json"; a.click();
  console.log(`Fertig: ${decks.length} Listen, ${rows.length} Platzierungen`);
})();
