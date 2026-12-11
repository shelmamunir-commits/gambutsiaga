import os
import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="GambutSiaga Model Service", version="2.1.0")

MODEL_PATH = os.getenv("MODEL_PATH", "models/lgbm_hotspot_7d.joblib")
DATA_PATH = os.getenv("DATA_PATH", "data/daily_province.csv")

model = joblib.load(MODEL_PATH) if os.path.exists(MODEL_PATH) else None
df_hist = pd.read_csv(DATA_PATH) if os.path.exists(DATA_PATH) else pd.DataFrame()

ALL_PROVINCES = [
    "Aceh", "North Sumatra", "West Sumatra", "Riau", "Jambi", "South Sumatra",
    "Bengkulu", "Lampung", "Bangka Belitung Islands", "Riau Islands",
    "Jakarta", "West Java", "Central Java", "Yogyakarta", "East Java", "Banten",
    "Bali", "West Nusa Tenggara", "East Nusa Tenggara",
    "West Kalimantan", "Central Kalimantan", "South Kalimantan", "East Kalimantan", "North Kalimantan",
    "North Sulawesi", "Central Sulawesi", "South Sulawesi", "Southeast Sulawesi", "Gorontalo", "West Sulawesi",
    "Maluku", "North Maluku", "West Papua", "Papua"
]

PROVINCE_CODE_MAP = {prov: idx for idx, prov in enumerate(ALL_PROVINCES)}
PRIORITY_PEAT_PROVINCES = {"Central Kalimantan", "South Sumatra", "West Kalimantan", "Jambi", "Riau"}

class PredictRequest(BaseModel):
    province: str
    month: int

def compute_prediction(province: str, month: int) -> float:
    month = max(1, min(12, month))
    is_peak = 1 if month in [8, 9, 10] else 0
    season_factor = 1.65 if is_peak else 0.72

    roll_mean_7 = 2.0
    roll_sum_7 = 14.0
    if not df_hist.empty and "province" in df_hist.columns:
        sub = df_hist[df_hist["province"] == province]
        if not sub.empty and "hotspot_count" in sub.columns:
            avg_daily = float(sub["hotspot_count"].mean())
            roll_mean_7 = max(0.3, avg_daily)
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

    return round(max(0.5, pred), 1)

@app.get("/health")
def health():
    return {"status": "ok", "model_loaded": model is not None, "supported_provinces": len(ALL_PROVINCES)}

@app.post("/predict")
def predict(req: PredictRequest):
    if req.province not in PROVINCE_CODE_MAP:
        raise HTTPException(status_code=400, detail=f"Provinsi tidak dikenali: {req.province}")
    return {
        "province": req.province,
        "month": req.month,
        "predicted_hotspots_7d": compute_prediction(req.province, req.month),
        "is_peat_priority": req.province in PRIORITY_PEAT_PROVINCES,
    }

@app.get("/predict-all")
def predict_all(month: int = 9):
    return {prov: compute_prediction(prov, month) for prov in ALL_PROVINCES}
