import os
import json
import numpy as np
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

app = FastAPI()

# ✅ CORS Middleware — allows browser dashboards from any origin to call this
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# ✅ Error handler — ensures CORS headers are added even on 400/401/413 errors
@app.exception_handler(Exception)
async def all_exception_handler(request: Request, exc: Exception):
    status_code = exc.status_code if hasattr(exc, "status_code") else 500
    detail = exc.detail if hasattr(exc, "detail") else str(exc)
    return JSONResponse(
        status_code=status_code,
        content={"detail": detail},
        headers={"Access-Control-Allow-Origin": "*"},
    )

# ✅ Load JSON data once at startup (cold start)
DATA_PATH = os.path.join(os.path.dirname(__file__), "../q-vercel-latency.json")
with open(DATA_PATH, "r") as f:
    telemetry = json.load(f)

# ✅ The main POST endpoint
@app.post("/api")
async def check_latency(request: Request):
    payload = await request.json()
    regions = payload["regions"]
    threshold_ms = payload["threshold_ms"]

    results = {}
    for region in regions:
        recs = [r for r in telemetry if r["region"] == region]
        lat = np.array([r["latency_ms"] for r in recs])
        up  = np.array([r["uptime_pct"]  for r in recs])

        results[region] = {
            "avg_latency": float(np.mean(lat))        if len(lat) else None,
            "p95_latency": float(np.percentile(lat, 95)) if len(lat) else None,
            "avg_uptime":  float(np.mean(up))         if len(up)  else None,
            "breaches":    int(np.sum(lat > threshold_ms)),
        }

    return JSONResponse({"regions": results})

