import os, secrets
import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Response
from ..schemas.models import area, years
from ..services import osm_analysis, sentinel_analysis, building_change, report_generator

def auth(x_api_key: str = Header("")):
    key = os.getenv("BACKEND_API_KEY", "")
    if not key or not secrets.compare_digest(x_api_key.encode(), key.encode()):
        raise HTTPException(401, "Missing or wrong X-API-Key")

router = APIRouter(prefix="/api", dependencies=[Depends(auth)])

def run(fn, *args):
    try:
        return fn(*args)
    except httpx.HTTPStatusError as e:
        raise HTTPException(502, f"Data source returned {e.response.status_code}: {e.response.text[:300]}")
    except (RuntimeError, httpx.HTTPError) as e:
        raise HTTPException(502, str(e))

@router.get("/osm", operation_id="getOsmStatistics")
def osm(bbox=Depends(area)):
    return run(osm_analysis.statistics, bbox)

@router.get("/satellite", operation_id="compareSatellite")
def satellite(images: bool = False, bbox=Depends(area), period=Depends(years)):
    result = run(sentinel_analysis.compare, bbox, *period)
    return result if images else {k: v for k, v in result.items() if k != "images"}

@router.get("/footprints", operation_id="compareFootprints")
def footprints(summary_only: bool = True, bbox=Depends(area), period=Depends(years)):
    result = run(building_change.compare, bbox, *period)
    return result["summary"] if summary_only else result

@router.get("/report/{kind}", operation_id="getReport")
def report(kind: str, bbox=Depends(area), period=Depends(years)):
    if kind not in ("csv", "geojson", "pdf"):
        raise HTTPException(404, "Use csv, geojson or pdf")
    data, mime = run(report_generator.build, kind, bbox, *period)
    return Response(data, media_type=mime, headers={"Content-Disposition": f"attachment; filename=geosig.{kind}"})
