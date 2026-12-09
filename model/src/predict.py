import json
import numpy as np
import pandas as pd
import mlflow
import mlflow.lightgbm

DATA_PATH = "data/processed/hotspots_prepared.parquet"
FEATURE_PATH = "model/feature_cols.json"
MODEL_URI = "models:/GambutSiagaLightGBM/1"

# Ambang batas risiko (dari eda_preprocess.py)
Q50, Q75, Q90 = 51.0, 206.0, 1261.1

def get_urgency_info(pred_hotspots):
    if pred_hotspots <= Q50:
        level = "Rendah"
        # Skala proporsional 0 - 25
        score = (pred_hotspots / Q50) * 25.0
    elif pred_hotspots <= Q75:
        level = "Sedang"
        # Skala proporsional 25 - 50
        score = 25.0 + ((pred_hotspots - Q50) / (Q75 - Q50)) * 25.0
    elif pred_hotspots <= Q90:
        level = "Tinggi"
        # Skala proporsional 50 - 75
        score = 50.0 + ((pred_hotspots - Q75) / (Q90 - Q75)) * 25.0
    else:
        level = "Kritis"
        # Skala proporsional 75 - 100 (maksimal 100 pada 2x ambang kritis)
        score = min(100.0, 75.0 + ((pred_hotspots - Q90) / Q90) * 25.0)
    return level, round(float(score), 2)

def build_latest_features(df):
    df = df.sort_values(["province", "date"]).copy()
    g = df.groupby("province")

    for lag in [1, 3, 7, 14]:
        df[f"lag_{lag}"] = g["total_hotspots"].shift(lag)
        df[f"frp_lag_{lag}"] = g["frp_sum"].shift(lag)

    for win in [7, 14, 30]:
        df[f"roll_mean_{win}"] = g["total_hotspots"].transform(
            lambda s: s.rolling(win, min_periods=1).mean()
        )
        df[f"roll_std_{win}"] = g["total_hotspots"].transform(
            lambda s: s.rolling(win, min_periods=1).std().fillna(0)
        )

    df["month"] = df["date"].dt.month
    df["dayofyear"] = df["date"].dt.day_of_year
    df["is_peak_season"] = df["month"].isin([8, 9, 10]).astype(int)
    df["province_code"] = df["province"].astype("category").cat.codes

    # Ambil 1 baris tanggal paling akhir untuk masing-masing dari 5 provinsi
    latest = df.dropna().groupby("province").tail(1).copy()
    return latest

def main():
    mlflow.set_tracking_uri("sqlite:///mlops/mlflow.db")

    with open(FEATURE_PATH, "r") as f:
        feature_cols = json.load(f)

    df = pd.read_parquet(DATA_PATH)
    latest_df = build_latest_features(df)

    model = mlflow.lightgbm.load_model(MODEL_URI)
    preds = np.clip(model.predict(latest_df[feature_cols]), 0, None)

    results = []
    for (_, row), pred in zip(latest_df.iterrows(), preds):
        level, urgency_score = get_urgency_info(pred)
        results.append({
            "province": row["province"],
            "reference_date": str(row["date"].date()),
            "predicted_hotspots_7d": round(float(pred), 1),
            "risk_level": level,
            "urgency_score": urgency_score,
        })

    res_df = pd.DataFrame(results).sort_values("urgency_score", ascending=False)
    print("\n=== HASIL PREDIKSI & SKOR URGENSI 7 HARI KE DEPAN ===")
    print(res_df.to_string(index=False))

    # Simpan output JSON sebagai bahan uji API / container
    res_df.to_json("data/processed/latest_predictions.json", orient="records", indent=2)
    print("\n[OK] Output inferensi tersimpan di: data/processed/latest_predictions.json")

if __name__ == "__main__":
    main()
