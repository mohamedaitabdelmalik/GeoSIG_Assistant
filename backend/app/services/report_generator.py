import csv, io, json
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
from . import osm_analysis, sentinel_analysis, building_change

def build(kind, bbox, start, end):
    if kind == "geojson":
        return json.dumps(building_change.compare(bbox, start, end)["geojson"]), "application/geo+json"
    osm, sat = osm_analysis.statistics(bbox), sentinel_analysis.compare(bbox, start, end)
    rows = [["source", "year", "indicator", "value"]]
    for source, data in (("OSM", osm), ("Sentinel-2", sat)):
        for item in data["years"]:
            rows += [[source, item["year"], k, v] for k, v in item.items() if k != "year"]
    rows += [["Sentinel-2", f"{start}-{end}", k, sat[k]] for k in ("gain_ha", "loss_ha", "valid_percent")]
    if kind == "csv":
        out = io.StringIO()
        csv.writer(out).writerows(rows)
        return out.getvalue(), "text/csv"
    out, style = io.BytesIO(), getSampleStyleSheet()
    table = Table(rows, repeatRows=1, style=TableStyle([("GRID", (0, 0), (-1, -1), .4, "grey")]))
    SimpleDocTemplate(out).build([Paragraph("GeoSIG Assistant: Casablanca building development", style["Title"]),
        Paragraph(f"Area (W,S,E,N): {bbox}", style["Normal"]), table,
        *[Paragraph(t, style["Normal"]) for t in (sat["method"], sat["caveat"], osm["caveat"], "© OpenStreetMap contributors. Contains modified Copernicus Sentinel data.")]])
    return out.getvalue(), "application/pdf"
