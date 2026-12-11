import json
import os
import time
from typing import Dict, List
import httpx
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = FastAPI(title="GambutSiaga Backend API", version="1.0.0")

MODEL_SERVICE_URL = os.getenv("MODEL_SERVICE_URL", "http://model-service:8001")
FALLBACK_JSON_PATH = os.getenv("FALLBACK_JSON_PATH", "/app/data/processed/latest_predictions.json")

# Ambang batas risiko sesuai kuantil data latih (< 2025)
Q50, Q75, Q90 = 51.0, 206.0, 1261.1

API_REQUESTS = Counter(
    "backend_api_requests_total", "Total backend API requests", ["endpoint", "status"]
)
API_LATENCY = Histogram(
    "backend_api_latency_seconds",
    "Backend API latency in seconds",
    buckets=[0.01, 0.025, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0],
)

PROVINCE_META: Dict[str, Dict] = {
    "Central Kalimantan": {
        "lat": -1.6815,
        "lon": 113.3824,
        "base_features": {"total_hotspots": 12.0, "high_conf": 4.0, "frp_sum": 85.0, "roll_mean_7": 9.1},
    },
    "South Sumatra": {
        "lat": -3.3194,
        "lon": 103.9144,
        "base_features": {"total_hotspots": 6.0, "high_conf": 2.0, "frp_sum": 42.0, "roll_mean_7": 5.3},
    },
    "West Kalimantan": {
        "lat": -0.0263,
        "lon": 109.3425,
        "base_features": {"total_hotspots": 5.0, "high_conf": 1.0, "frp_sum": 31.0, "roll_mean_7": 4.6},
    },
    "Jambi": {
        "lat": -1.6101,
        "lon": 103.6131,
        "base_features": {"total_hotspots": 4.0, "high_conf": 1.0, "frp_sum": 25.0, "roll_mean_7": 3.9},
    },
    "Riau": {
        "lat": 0.5071,
        "lon": 101.4478,
        "base_features": {"total_hotspots": 4.0, "high_conf": 1.0, "frp_sum": 22.0, "roll_mean_7": 3.8},
    },
}


class ProvinceUrgency(BaseModel):
    province: str
    lat: float
    lon: float
    predicted_hotspots_7d: float
    urgency_score: float
    risk_level: str


def get_urgency_info(pred_hotspots: float) -> tuple[str, float]:
    if pred_hotspots <= Q50:
        level = "Rendah"
        score = (pred_hotspots / Q50) * 25.0
    elif pred_hotspots <= Q75:
        level = "Sedang"
        score = 25.0 + ((pred_hotspots - Q50) / (Q75 - Q50)) * 25.0
    elif pred_hotspots <= Q90:
        level = "Tinggi"
        score = 50.0 + ((pred_hotspots - Q75) / (Q90 - Q75)) * 25.0
    else:
        level = "Kritis"
        score = min(100.0, 75.0 + ((pred_hotspots - Q90) / Q90) * 25.0)
    return level, round(float(score), 2)


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    return {"status": "ready"}


@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/v1/urgency", response_model=List[ProvinceUrgency])
async def get_urgency_ranking(month: int = 11):
    start = time.perf_counter()
    results: List[ProvinceUrgency] = []
    is_peak = 1 if month in [8, 9, 10] else 0

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            for province, meta in PROVINCE_META.items():
                features = dict(meta["base_features"])
                features["month"] = float(month)
                features["is_peak_season"] = float(is_peak)
                if is_peak:
                    features["roll_mean_7"] *= 8.0

                resp = await client.post(
                    f"{MODEL_SERVICE_URL}/predict",
                    json={"province": province, "features": features},
                )
                resp.raise_for_status()
                pred = resp.json()["predicted_7d_hotspots"]
                level, score = get_urgency_info(pred)
                results.append(
                    ProvinceUrgency(
                        province=province,
                        lat=meta["lat"],
                        lon=meta["lon"],
                        predicted_hotspots_7d=pred,
                        urgency_score=score,
                        risk_level=level,
                    )
                )

        results.sort(key=lambda x: x.urgency_score, reverse=True)
        API_LATENCY.observe(time.perf_counter() - start)
        API_REQUESTS.labels(endpoint="/api/v1/urgency", status="200").inc()
        return results
    except Exception as exc:
        API_REQUESTS.labels(endpoint="/api/v1/urgency", status="500").inc()
        raise HTTPException(status_code=502, detail=f"Upstream error: {exc}") from exc


@app.get("/api/v1/latest-snapshot")
def get_latest_snapshot():
    if os.path.exists(FALLBACK_JSON_PATH):
        with open(FALLBACK_JSON_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return []