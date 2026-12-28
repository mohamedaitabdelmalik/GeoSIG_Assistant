import math
from fastapi import HTTPException, Query

YEARS = (2018, 2020, 2022, 2025)

def area(bbox: str = Query("-7.66,33.51,-7.63,33.535", description="west,south,east,north")):
    try:
        w, s, e, n = (float(v) for v in bbox.split(","))
    except ValueError:
        raise HTTPException(422, "bbox must be west,south,east,north")
    if not (-7.85 <= w < e <= -7.35 and 33.40 <= s < n <= 33.70):
        raise HTTPException(422, "bbox must be inside Casablanca")
    if (e - w) * 111.32 * math.cos(math.radians(s)) * (n - s) * 111.32 > 25:
        raise HTTPException(422, "Area is limited to 25 km²")
    return (w, s, e, n)

def years(start: int = 2018, end: int = 2025):
    if start not in YEARS or end not in YEARS or start >= end:
        raise HTTPException(422, f"Choose start < end from {YEARS}")
    return start, end
