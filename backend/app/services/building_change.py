"""Footprints mapped at the end date that touch no footprint mapped at the start date."""
import io, json
from functools import lru_cache
import geopandas as gpd
from .osm_analysis import post

def snapshot(bbox, year):
    r = post("/extraction/features", {"aoi": list(bbox), "time": {"start": f"{year}-01-01", "end": f"{year}-01-02"}})
    gdf = gpd.read_parquet(io.BytesIO(r.content))
    if gdf.empty:
        return gpd.GeoDataFrame(geometry=[], crs=4326)
    gdf = gdf.set_crs(4326, allow_override=True)[[gdf.geometry.name]]
    return gdf[~gdf.geometry.to_wkb().duplicated()]

@lru_cache(maxsize=8)
def compare(bbox, start, end):
    old, new = snapshot(bbox, start), snapshot(bbox, end)
    added = new
    if len(old) and len(new):
        points = gpd.GeoDataFrame(geometry=new.representative_point(), crs=new.crs)
        hit = gpd.sjoin(points, old, predicate="intersects").index.unique()
        added = new[~new.index.isin(hit)]
    summary = {"start": start, "end": end, "mapped_start": len(old), "mapped_end": len(new),
               "newly_mapped": len(added), "caveat": "Newly mapped in OSM is not proof of new construction."}
    return {"summary": summary, "geojson": json.loads(added.to_json())}
