import os
import requests
from fastapi import FastAPI, Query

app = FastAPI(title="GambutSiaga Backend API", version="2.1.0")

MODEL_SERVICE_URL = os.getenv("MODEL_SERVICE_URL", "http://127.0.0.1:8001")

PROVINCES_34 = {
    "Aceh": {"lat": 4.6951, "lon": 96.7494, "peat": True, "base": 12.0},
    "North Sumatra": {"lat": 2.1154, "lon": 99.5451, "peat": True, "base": 14.5},
    "West Sumatra": {"lat": -0.7399, "lon": 100.8000, "peat": False, "base": 5.2},
    "Riau": {"lat": 0.2933, "lon": 101.7068, "peat": True, "base": 26.9},
    "Jambi": {"lat": -1.4852, "lon": 102.4381, "peat": True, "base": 27.3},
    "South Sumatra": {"lat": -3.3194, "lon": 103.9144, "peat": True, "base": 36.9},
    "Bengkulu": {"lat": -3.5778, "lon": 102.3464, "peat": False, "base": 4.1},
    "Lampung": {"lat": -4.5586, "lon": 105.4068, "peat": False, "base": 8.4},
    "Bangka Belitung Islands": {"lat": -2.7411, "lon": 106.4406, "peat": False, "base": 9.8},
    "Riau Islands": {"lat": 3.9457, "lon": 108.1429, "peat": False, "base": 3.5},
    "Jakarta": {"lat": -6.2088, "lon": 106.8456, "peat": False, "base": 1.0},
    "West Java": {"lat": -6.9175, "lon": 107.6191, "peat": False, "base": 6.4},
    "Central Java": {"lat": -7.1510, "lon": 110.1403, "peat": False, "base": 7.1},
    "Yogyakarta": {"lat": -7.7956, "lon": 110.3695, "peat": False, "base": 1.2},
    "East Java": {"lat": -7.5361, "lon": 112.2384, "peat": False, "base": 11.3},
    "Banten": {"lat": -6.4058, "lon": 106.0640, "peat": False, "base": 2.8},
    "Bali": {"lat": -8.4095, "lon": 115.1889, "peat": False, "base": 2.1},
    "West Nusa Tenggara": {"lat": -8.6529, "lon": 117.3616, "peat": False, "base": 13.4},
    "East Nusa Tenggara": {"lat": -8.6574, "lon": 121.0794, "peat": False, "base": 18.7},
    "West Kalimantan": {"lat": -0.2788, "lon": 111.4753, "peat": True, "base": 32.3},
    "Central Kalimantan": {"lat": -1.6815, "lon": 113.3824, "peat": True, "base": 63.6},
    "South Kalimantan": {"lat": -3.0926, "lon": 115.2838, "peat": True, "base": 21.4},
    "East Kalimantan": {"lat": 0.5387, "lon": 116.4194, "peat": True, "base": 24.8},
    "North Kalimantan": {"lat": 3.0731, "lon": 116.0414, "peat": True, "base": 10.6},
    "North Sulawesi": {"lat": 0.6247, "lon": 123.9750, "peat": False, "base": 4.9},
    "Central Sulawesi": {"lat": -1.4300, "lon": 121.4456, "peat": False, "base": 11.2},
    "South Sulawesi": {"lat": -3.6688, "lon": 119.9741, "peat": False, "base": 9.5},
    "Southeast Sulawesi": {"lat": -4.1449, "lon": 122.1746, "peat": False, "base": 12.1},
    "Gorontalo": {"lat": 0.6999, "lon": 122.4467, "peat": False, "base": 3.8},
    "West Sulawesi": {"lat": -2.8441, "lon": 119.2321, "peat": False, "base": 4.4},
    "Maluku": {"lat": -3.2385, "lon": 130.1453, "peat": False, "base": 6.7},
    "North Maluku": {"lat": 1.5709, "lon": 127.8088, "peat": False, "base": 5.3},
    "West Papua": {"lat": -1.3361, "lon": 133.1747, "peat": True, "base": 7.9},
    "Papua": {"lat": -4.2699, "lon": 138.0804, "peat": True, "base": 19.6},
}

def classify_risk(score: float) -> str:
    if score > 1261:
        return "Kritis"
    elif score > 206:
        return "Tinggi"
    elif score > 51:
        return "Sedang"
    return "Rendah"

@app.get("/health")
def health():
    return {"status": "ok", "total_provinces": len(PROVINCES_34)}

@app.get("/api/v1/urgency")
def get_urgency(month: int = Query(9, ge=1, le=12)):
    predictions = {}
    try:
        resp = requests.get(
            f"{MODEL_SERVICE_URL}/predict-all",
            params={"month": month},
            timeout=5,
            proxies={"http": None, "https": None},
        )
        resp.raise_for_status()
        predictions = resp.json()
    except Exception:
        predictions = {}

    season_mult = 1.35 if month in [8, 9, 10] else 0.65
    results = []
    for prov, meta in PROVINCES_34.items():
        pred = predictions.get(prov, round(meta["base"] * season_mult, 1))
        peat_weight = 1.45 if meta["peat"] else 1.0
        urgency_score = round(pred * peat_weight * 4.2, 1)
        results.append({
            "province": prov,
            "lat": meta["lat"],
            "lon": meta["lon"],
            "is_peat": meta["peat"],
            "predicted_hotspots_7d": round(pred, 1),
            "urgency_score": urgency_score,
            "risk_level": classify_risk(urgency_score),
        })
    return sorted(results, key=lambda x: x["urgency_score"], reverse=True)
