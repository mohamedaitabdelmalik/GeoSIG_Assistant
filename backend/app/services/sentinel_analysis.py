"""Sentinel-2 L2A summer composites from a STAC catalogue (Microsoft Planetary Computer)."""
import base64, io, math
from functools import lru_cache
import numpy as np
import planetary_computer
from PIL import Image
from pystac_client import Client
from rasterio import open as ropen
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_bounds

BANDS = ("B02", "B03", "B04", "B08", "B11", "SCL")

def composite(bbox, year):
    catalog = Client.open("https://planetarycomputer.microsoft.com/api/stac/v1", modifier=planetary_computer.sign_inplace)
    items = list(catalog.search(collections=["sentinel-2-l2a"], bbox=bbox, datetime=f"{year}-06-01/{year}-09-30",
                                query={"eo:cloud_cover": {"lt": 20}}, max_items=100).items())
    if not items:
        raise RuntimeError(f"No clear Sentinel-2 scene for summer {year}")
    items.sort(key=lambda i: i.properties["eo:cloud_cover"])
    # Web Mercator grid so overlays line up in Leaflet; 20 m on the ground
    x0, y0, x1, y1 = transform_bounds("EPSG:4326", "EPSG:3857", *bbox)
    res = 20 / math.cos(math.radians((bbox[1] + bbox[3]) / 2))
    grid = dict(crs="EPSG:3857", transform=from_origin(x0, y1, res, res),
                width=math.ceil((x1 - x0) / res), height=math.ceil((y1 - y0) / res))
    stacks = []
    for item in items[:5]:
        offset = 1000 if float(item.properties.get("s2:processing_baseline", 0)) >= 4 else 0
        data = {}
        for band in BANDS:
            method = Resampling.nearest if band == "SCL" else Resampling.bilinear
            with ropen(item.assets[band].href) as src, WarpedVRT(src, resampling=method, src_nodata=0, nodata=0, **grid) as vrt:
                data[band] = vrt.read(1).astype("float32")
        bad = np.isin(data["SCL"], [0, 1, 3, 8, 9, 10, 11])
        stack = np.stack([np.clip(data[b] - offset, 0, None) / 10000 for b in BANDS[:-1]])
        stack[:, bad] = np.nan
        stacks.append(stack)
    return np.nanmedian(np.stack(stacks), axis=0), len(stacks)

def png(rgba):
    buf = io.BytesIO()
    Image.fromarray(rgba.astype("uint8"), "RGBA").save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

def rgb(stack, valid):
    img = np.clip(np.nan_to_num(stack[[2, 1, 0]]) / 0.3, 0, 1) * 255
    return png(np.dstack([*img, valid * 255]))

def indices(stack):
    _, _, red, nir, swir = stack
    ndvi = (nir - red) / (nir + red + 1e-6)
    ndbi = (swir - nir) / (swir + nir + 1e-6)
    return ndvi, ndbi, (ndbi > 0) & (ndvi < 0.2)

@lru_cache(maxsize=8)
def compare(bbox, start, end):
    (a, na), (b, nb) = composite(bbox, start), composite(bbox, end)
    valid = np.isfinite(a).all(0) & np.isfinite(b).all(0)
    if not valid.any():
        raise RuntimeError("No pixel is clear in both periods")
    ia, ib = indices(a), indices(b)
    stats = []
    for year, (ndvi, ndbi, built), n in ((start, ia, na), (end, ib, nb)):
        stats.append({"year": year, "scenes": n, "mean_ndvi": round(float(ndvi[valid].mean()), 3),
                      "mean_ndbi": round(float(ndbi[valid].mean()), 3), "built_ha": round(int((built & valid).sum()) * 0.04, 2)})
    gain, loss = ~ia[2] & ib[2] & valid, ia[2] & ~ib[2] & valid
    change = np.zeros((*valid.shape, 4))
    change[gain], change[loss] = (214, 40, 40, 210), (0, 119, 182, 210)
    return {"years": stats, "gain_ha": round(int(gain.sum()) * 0.04, 2), "loss_ha": round(int(loss.sum()) * 0.04, 2),
            "valid_percent": round(float(valid.mean()) * 100, 1),
            "method": "Built-up = NDBI > 0 and NDVI < 0.2, June-September median, 20 m",
            "caveat": "Unvalidated. Bare soil is easily mistaken for built-up land.",
            "images": {"start": rgb(a, valid), "end": rgb(b, valid), "change": png(change)}}
