// Schritt 3: Echte Siegquoten (Winrate-Matrix) exportieren.
// Öffne https://riftdecks.com/stats/winrate , oben das aktuelle Metagame wählen,
// dann F12 -> Konsole, Code einfügen, Enter. Lädt winrate_matrix.json herunter.
// Ziel im Projekt: data/winrate_matrix.json (die alte Datei wird vom Meta-Radar
// automatisch als Verlauf in data/history/ abgelegt).
(() => {
  const t = document.body.innerText;
  const body = t.slice(t.indexOf("OVERALL"));
  const lines = body.split("\n").map((x) => x.trim()).filter((x) => x.length);
  let i = 1; const cols = [];
  while (i < lines.length && !/%/.test(lines[i])) { cols.push(lines[i]); i++; }
  const header = cols.slice(0, -1); const rows = []; let cur = null; i = i - 1;
  for (; i < lines.length; i++) {
    const l = lines[i];
    if (/^[A-Z'\. ]+$/.test(l) && l.length < 20) { cur = { name: l, cells: [] }; rows.push(cur); continue; }
    if (!cur) continue;
    if (l === "--") { cur.cells.push(null); continue; }
    const m = l.match(/^(\d+)%$/); if (m) { cur.cells.push({ wr: +m[1] }); continue; }
    const n = l.match(/^([\d,]+) matches$/);
    if (n && cur.cells.length) cur.cells[cur.cells.length - 1].n = +n[1].replace(/,/g, "");
  }
  const good = rows.filter((r) => r.cells.length === header.length + 1);
  const seen = {}; const H = header.map((h) => { seen[h] = (seen[h] || 0) + 1; return seen[h] > 1 ? `${h} #${seen[h]}` : h; });
  const seen2 = {}; for (const r of good) { seen2[r.name] = (seen2[r.name] || 0) + 1; if (seen2[r.name] > 1) r.name = `${r.name} #${seen2[r.name]}`; }
  const meta = (t.match(/Discover the best stats and the winning legends in the (.+?) with the help/) || [])[1] || "";
  const total = (t.match(/TOTAL MATCHES\s*\n\s*([\d,]+)/) || [])[1];
  const events = (t.match(/TOTAL EVENTS\s*\n\s*([\d,]+)/) || [])[1];
  const payload = { source: location.href, metagame: meta, fetched_at: new Date().toISOString(),
    total_matches: total ? +total.replace(/,/g, "") : null, events: events ? +events.replace(/,/g, "") : null,
    header: H, rows: good.map((r) => ({ name: r.name, overall: r.cells[0], vs: r.cells.slice(1) })) };
  const blob = new Blob([JSON.stringify(payload)], { type: "application/json" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "winrate_matrix.json"; a.click();
  console.log(`${good.length} Legenden exportiert (${meta})`);
})();
