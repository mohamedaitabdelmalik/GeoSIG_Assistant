"""OSM history through the ohsome API v2."""
import os
from functools import lru_cache
import httpx
from ..schemas.models import YEARS

BASE = "https://api.heigit.org/ohsome-api/v2"
FILTER = "building=* and building!=no and geometry:polygon"

def post(path, body):
    key = os.getenv("OHSOME_API_KEY")
    if not key:
        raise RuntimeError("OHSOME_API_KEY is not set")
    r = httpx.post(BASE + path, json={"filter": FILTER, **body}, headers={"Authorization": key}, timeout=120)
    r.raise_for_status()
    return r

@lru_cache(maxsize=32)
def statistics(bbox):
    body = {"aoi": list(bbox), "time": {"start": "2018-01-01", "end": "2025-01-01", "interval": "P1Y"}}
    out = {y: {"year": y} for y in YEARS}
    for metric, extra in (("count", {}), ("area", {"clip": True})):
        res = post(f"/stats/features/{metric}.json", {**body, **extra}).json()["result"]
        for stamp, value in zip(res["timestamp"], res["value"]):
            if int(stamp[:4]) in out:
                out[int(stamp[:4])][metric] = value
    return {"snapshot_date": "1 January", "area_unit": "m²", "years": list(out.values()),
            "caveat": "Mapped OSM buildings. An increase may reflect new mapping, not new construction."}
