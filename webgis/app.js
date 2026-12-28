const $ = id => document.getElementById(id);
const map = L.map("map").setView(CONFIG.CENTER, CONFIG.ZOOM);
L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "© OpenStreetMap contributors, Copernicus Sentinel data" }).addTo(map);
const layers = L.layerGroup().addTo(map), charts = {};
let endImage, query;

async function api(path) {
  const r = await fetch(CONFIG.API_URL + "/api/" + path, { headers: { "X-API-Key": $("key").value } });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || r.statusText);
  return r;
}
function chart(id, label, rows, field) {
  charts[id]?.destroy();
  charts[id] = new Chart($(id), { type: "bar", data: { labels: rows.map(r => r.year), datasets: [{ label, data: rows.map(r => r[field]), backgroundColor: "#0f766e" }] } });
}
$("run").onclick = async () => {
  const b = map.getBounds(), bbox = [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()].map(v => v.toFixed(5));
  query = `bbox=${bbox}&start=${$("start").value}&end=${$("end").value}`;
  const box = [[+bbox[1], +bbox[0]], [+bbox[3], +bbox[2]]];
  layers.clearLayers(); $("run").disabled = true; $("status").textContent = "Analysing. This can take a few minutes.";
  const jobs = [
    api("osm?" + query).then(r => r.json()).then(d => chart("count", "Mapped buildings (OSM)", d.years, "count")),
    api("satellite?images=true&" + query).then(r => r.json()).then(d => {
      L.imageOverlay(d.images.start, box).addTo(layers);
      endImage = L.imageOverlay(d.images.end, box, { opacity: +$("fade").value }).addTo(layers);
      L.imageOverlay(d.images.change, box, { zIndex: 5 }).addTo(layers);
      chart("built", "Built-up hectares (Sentinel-2)", d.years, "built_ha");
    }),
    api("footprints?summary_only=false&" + query).then(r => r.json()).then(d =>
      L.geoJSON(d.geojson, { style: { color: "#f59e0b", weight: 1 } }).addTo(layers))
  ];
  const failed = (await Promise.allSettled(jobs)).filter(x => x.status === "rejected");
  $("status").textContent = failed.length ? failed.map(x => x.reason.message).join(" | ") : "Done. Results are indicators, not validated findings.";
  $("run").disabled = false;
};
$("fade").oninput = e => endImage?.setOpacity(+e.target.value);
document.querySelectorAll("[data-report]").forEach(btn => btn.onclick = async () => {
  if (!query) return $("status").textContent = "Analyse an area first.";
  try {
    const blob = await (await api(`report/${btn.dataset.report}?${query}`)).blob();
    const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "geosig." + btn.dataset.report });
    a.click();
  } catch (e) { $("status").textContent = e.message; }
});
