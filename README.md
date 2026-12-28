# GeoSIG Assistant
Dify Cloud agent → FastAPI → ohsome API v2 (OSM history) and Sentinel-2 (Planetary Computer STAC). Leaflet WebGIS served by the same service. No Google Earth Engine.

## Setup
1. Create a free API key at https://account.heigit.org/signup.
2. Push this folder to a GitHub repository.
3. Render: New > Blueprint, select the repository and set the Blueprint path to `deployment/render.yaml`. Enter `OHSOME_API_KEY`. Copy the generated `BACKEND_API_KEY` from Environment.
4. Open `https://YOUR-SERVICE.onrender.com`, paste the backend key, zoom to a neighbourhood and analyse. API docs: `/docs`.
5. Dify: Studio > Import DSL > `dify/GeoSIG_Assistant.yml`, then choose a model. If import fails, create an Agent app and paste `agent_instructions.txt`.
6. Dify: Tools > Custom > Create: paste `dify/openapi.yaml` with your URL. Authentication: API key, header `X-API-Key`. Add the three tools to the agent.

## Local run
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r backend/requirements.txt
    export OHSOME_API_KEY=... BACKEND_API_KEY=...       # PowerShell: $env:NAME="..."
    cd backend && uvicorn app.main:app --reload         # http://localhost:8000

## Limits
- Not tested against the live services. Check OSM extraction first (`/api/footprints`): its snapshot time window is an assumption.
- Built-up thresholds are a simple baseline. Validate with reference points (confusion matrix) before drawing conclusions.
- OSM and satellite results measure different things.
- Small or free instances can be slow or run out of memory, and Dify tool calls may time out on a first analysis. Results are cached in memory only.
