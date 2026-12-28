import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from .api.routes import router

app = FastAPI(title="GeoSIG Assistant", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
                   allow_methods=["GET"], allow_headers=["X-API-Key"])
app.include_router(router)

@app.get("/health")
def health():
    return {"status": "ok"}

here = Path(__file__).resolve()
for web in (here.parents[1] / "webgis", here.parents[2] / "webgis"):
    if web.exists():
        app.mount("/", StaticFiles(directory=web, html=True), name="webgis")
        break
