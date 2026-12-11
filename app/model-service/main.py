import json
import os
import time
from typing import Dict, List
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = FastAPI(title="GambutSiaga Model Service", version="1.0.0")

REQUEST_COUNT = Counter(
    "model_service_requests_total", "Total inference requests", ["endpoint", "status"]
)
INFERENCE_LATENCY = Histogram(
    "model_service_inference_latency_seconds",
    "Model inference latency in seconds",
    buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.2, 0.5, 1.0],
)

PROVINCE_CODE_MAP = {
    "Central Kalimantan": 0,
    "Jambi": 1,
    "Riau": 2,
    "South Sumatra": 3,
    "West Kalimantan": 4,
}

MODEL = None
FEATURE_COLS: List[str] = []
MODEL_VERSION = os.getenv("MODEL_VERSION", "lightgbm-v2")


def try_load_mlflow_model():
    global MODEL, FEATURE_COLS, MODEL_VERSION
    tracking_uri = os.getenv("MLFLOW_TRACKING_URI", "")
    model_uri = os.getenv("MODEL_URI", "models:/GambutSiagaLightGBM/2")
    feature_path = os.getenv("FEATURE_COLS_PATH", "/app/model/feature_cols.json")

    if os.path.exists(feature_path):
        with open(feature_path, "r", encoding="utf-8") as f:
            FEATURE_COLS = json.load(f)

    if tracking_uri:
        try:
            import mlflow
            import mlflow.lightgbm

            mlflow.set_tracking_uri(tracking_uri)
            MODEL = mlflow.lightgbm.load_model(model_uri)
            MODEL_VERSION = model_uri
        except Exception:
            MODEL = None


@app.on_event("startup")
def startup_event():
    try_load_mlflow_model()


class PredictRequest(BaseModel):
    province: str
    features: Dict[str, float]


class PredictResponse(BaseModel):
    province: str
    predicted_7d_hotspots: float
    model_version: str


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    return {"status": "ready", "model_loaded": MODEL is not None}


@app.get("/metrics")
def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/predict", response_model=PredictResponse)
def predict(payload: PredictRequest):
    start = time.perf_counter()
    try:
        if MODEL is not None and FEATURE_COLS:
            row = {col: payload.features.get(col, 0.0) for col in FEATURE_COLS}
            row["province_code"] = PROVINCE_CODE_MAP.get(payload.province, 0)
            df_in = pd.DataFrame([row])[FEATURE_COLS]
            pred_val = float(np.clip(MODEL.predict(df_in)[0], 0.0, None))
        else:
            # Fallback deterministik memakai fitur rolling mean jika MLflow belum terhubung
            roll_7 = payload.features.get("roll_mean_7", 0.0)
            is_peak = payload.features.get("is_peak_season", 0)
            factor = 1.25 if is_peak == 1 else 1.0
            pred_val = float(max(0.0, roll_7 * 7.0 * factor))

        elapsed = time.perf_counter() - start
        INFERENCE_LATENCY.observe(elapsed)
        REQUEST_COUNT.labels(endpoint="/predict", status="200").inc()

        return PredictResponse(
            province=payload.province,
            predicted_7d_hotspots=round(pred_val, 1),
            model_version=MODEL_VERSION,
        )
    except Exception as exc:
        REQUEST_COUNT.labels(endpoint="/predict", status="500").inc()
        raise HTTPException(status_code=500, detail=str(exc)) from exc