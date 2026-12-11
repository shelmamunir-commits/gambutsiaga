import os
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="GambutSiaga Model Service", version="2.2.0")

MODEL_PATH = os.getenv("MODEL_PATH", "models/lgbm_hotspot_7d.joblib")
DATA_PATH = os.getenv("DATA_PATH", "data/daily_province.csv")

model = joblib.load(MODEL_PATH) if os.path.exists(MODEL_PATH) else None
df_hist = pd.read_csv(DATA_PATH) if os.path.exists(DATA_PATH) else pd.DataFrame()

# Deteksi otomatis nama kolom jumlah hotspot di CSV jika tersedia
HOTSPOT_COL = None
if not df_hist.empty:
    for candidate in ["hotspot_count", "hotspots", "count", "n_hotspots", "target"]:
        if candidate in df_hist.columns:
            HOTSPOT_COL = candidate
            break

PROVINCE_BASE_DAILY = {
    "Central Kalimantan": 31.8, "South Sumatra": 18.5, "West Kalimantan": 16.2,
    "Riau": 14.8, "Jambi": 13.7, "East Kalimantan": 12.4, "South Kalimantan": 10.7,
    "Papua": 9.8, "East Nusa Tenggara": 9.3, "North Sumatra": 7.2,
    "West Nusa Tenggara": 6.7, "Southeast Sulawesi": 6.1, "Aceh": 6.0,
    "Central Sulawesi": 5.6, "East Java": 5.5, "North Kalimantan": 5.3,
    "Bangka Belitung Islands": 4.9, "South Sulawesi": 4.7, "Lampung": 4.2,
    "West Papua": 3.9, "Central Java": 3.5, "Maluku": 3.3, "West Java": 3.2,
    "North Maluku": 2.6, "West Sumatra": 2.6, "North Sulawesi": 2.4,
    "West Sulawesi": 2.2, "Bengkulu": 2.0, "Gorontalo": 1.9, "Riau Islands": 1.7,
    "Banten": 1.4, "Bali": 1.1, "Yogyakarta": 0.6, "Jakarta": 0.4,
}

ALL_PROVINCES = list(PROVINCE_BASE_DAILY.keys())
PROVINCE_CODE_MAP = {prov: idx for idx, prov in enumerate(ALL_PROVINCES)}
PRIORITY_PEAT_PROVINCES = {"Central Kalimantan", "South Sumatra", "West Kalimantan", "Jambi", "Riau"}

class PredictRequest(BaseModel):
    province: str
    month: int

def get_daily_baseline(province: str) -> float:
    if not df_hist.empty and "province" in df_hist.columns and HOTSPOT_COL:
        sub = df_hist[df_hist["province"] == province]
        if not sub.empty:
            val = float(sub[HOTSPOT_COL].mean())
            if val > 0:
                return round(val, 2)
    return PROVINCE_BASE_DAILY.get(province, 2.0)

def compute_prediction(province: str, month: int) -> dict:
    month = max(1, min(12, month))
    is_peak = 1 if month in [8, 9, 10] else 0
    season_factor = 1.65 if is_peak else 0.72

    roll_mean_7 = get_daily_baseline(province)
    roll_sum_7 = roll_mean_7 * 7.0

    if model is not None and province in PRIORITY_PEAT_PROVINCES:
        features = pd.DataFrame([{
            "province_code": PROVINCE_CODE_MAP[province],
            "month": month,
            "is_peak_dry_season": is_peak,
            "roll_mean_7": roll_mean_7 * season_factor,
            "roll_sum_7": roll_sum_7 * season_factor,
        }])
        try:
            pred = float(model.predict(features)[0])
        except Exception:
            pred = roll_sum_7 * season_factor
    else:
        pred = roll_sum_7 * season_factor

    pred = round(max(0.5, pred), 1)
    return {
        "predicted_hotspots_7d": pred,
        "daily_baseline": round(roll_mean_7, 2),
        "season_factor": season_factor,
        "is_peak_dry": bool(is_peak),
    }

@app.get("/ready")
def ready():
    if model is None:
        raise HTTPException(status_code=503, detail="Model belum dimuat (not ready)")
    return {"status": "ready", "model_loaded": True}

@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": model is not None, "supported_provinces": len(ALL_PROVINCES)}

@app.post("/predict")
def predict(req: PredictRequest):
    if req.province not in PROVINCE_CODE_MAP:
        raise HTTPException(status_code=400, detail=f"Provinsi tidak dikenali: {req.province}")
    res = compute_prediction(req.province, req.month)
    return {"province": req.province, "month": req.month, **res}

@app.get("/predict-all")
def predict_all(month: int = 9):
    return {prov: compute_prediction(prov, month) for prov in ALL_PROVINCES}
