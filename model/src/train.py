import json
import numpy as np
import pandas as pd
import lightgbm as lgb
import mlflow
import mlflow.lightgbm
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    precision_recall_fscore_support,
)

DATA_PATH = "data/processed/hotspots_prepared.parquet"
DVC_MD5_HASH = "940fd58a4098f128ab3ff8015dfbe05d"

# Ambang batas dari hasil eda_preprocess.py (data train < 2025)
Q50, Q75, Q90 = 51.0, 206.0, 1261.1

def assign_risk(val):
    if val <= Q50:
        return 0  # Rendah
    elif val <= Q75:
        return 1  # Sedang
    elif val <= Q90:
        return 2  # Tinggi
    else:
        return 3  # Kritis

def smape(y_true, y_pred):
    denom = (np.abs(y_true) + np.abs(y_pred)) / 2.0
    mask = denom != 0
    return float(np.mean(np.abs(y_true[mask] - y_pred[mask]) / denom[mask]) * 100)

def build_features(df):
    df = df.sort_values(["province", "date"]).copy()
    g = df.groupby("province")

    # Fitur lag historis (1, 3, 7, 14 hari)
    for lag in [1, 3, 7, 14]:
        df[f"lag_{lag}"] = g["total_hotspots"].shift(lag)
        df[f"frp_lag_{lag}"] = g["frp_sum"].shift(lag)

    # Rata-rata bergerak (rolling mean) & standar deviasi
    for win in [7, 14, 30]:
        df[f"roll_mean_{win}"] = g["total_hotspots"].transform(
            lambda s: s.rolling(win, min_periods=1).mean()
        )
        df[f"roll_std_{win}"] = g["total_hotspots"].transform(
            lambda s: s.rolling(win, min_periods=1).std().fillna(0)
        )

    # Baseline seasonal naive: total hotspot 7 hari terakhir (t-6 s.d. t)
    df["naive_7d"] = g["total_hotspots"].transform(
        lambda s: s.rolling(7, min_periods=7).sum()
    )

    # Fitur kalender & musiman (puncak kemarau Agustus-Oktober)
    df["month"] = df["date"].dt.month
    df["dayofyear"] = df["date"].dt.dayofyear
    df["is_peak_season"] = df["month"].isin([8, 9, 10]).astype(int)

    # Encoding provinsi
    df["province_code"] = df["province"].astype("category").cat.codes

    df = df.dropna().reset_index(drop=True)
    return df

def evaluate_predictions(y_true, y_pred, risk_true):
    y_pred = np.clip(y_pred, 0, None)
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    smape_val = smape(y_true.values, y_pred)

    risk_pred = np.array([assign_risk(v) for v in y_pred])
    prec, rec, f1, _ = precision_recall_fscore_support(
        risk_true, risk_pred, labels=[0, 1, 2, 3], zero_division=0
    )
    return {
        "mae": mae,
        "rmse": rmse,
        "smape": smape_val,
        "recall_tinggi": float(rec[2]),
        "recall_kritis": float(rec[3]),
        "f1_macro": float(np.mean(f1)),
    }

def main():
    mlflow.set_tracking_uri("sqlite:///mlops/mlflow.db")
    mlflow.set_experiment("gambutsiaga-hotspot-forecast")

    raw_df = pd.read_parquet(DATA_PATH)
    df = build_features(raw_df)

    feature_cols = [
        c for c in df.columns
        if c not in ["province", "date", "target_7d", "risk_level", "naive_7d"]
    ]

    train_df = df[df["date"] < "2025-01-01"]
    test_df = df[df["date"] >= "2025-01-01"]

    X_train, y_train = train_df[feature_cols], train_df["target_7d"]
    X_test, y_test = test_df[feature_cols], test_df["target_7d"]
    risk_test = test_df["risk_level"].values

    # 1. Evaluasi Baseline: Seasonal Naive
    naive_metrics = evaluate_predictions(y_test, test_df["naive_7d"].values, risk_test)
    with mlflow.start_run(run_name="baseline_seasonal_naive"):
        mlflow.set_tag("dvc_md5", DVC_MD5_HASH)
        mlflow.set_tag("model_type", "baseline_naive")
        mlflow.log_metrics(naive_metrics)

    # 2. Evaluasi Pembanding: Random Forest
    rf = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
    rf.fit(X_train, y_train)
    rf_metrics = evaluate_predictions(y_test, rf.predict(X_test), risk_test)
    with mlflow.start_run(run_name="baseline_random_forest"):
        mlflow.set_tag("dvc_md5", DVC_MD5_HASH)
        mlflow.set_tag("model_type", "random_forest")
        mlflow.log_params({"n_estimators": 100, "max_depth": 10})
        mlflow.log_metrics(rf_metrics)

    # 3. Model Utama: LightGBM
    params = {
        "objective": "regression",
        "metric": "mae",
        "n_estimators": 300,
        "learning_rate": 0.05,
        "num_leaves": 31,
        "random_state": 42,
        "verbose": -1,
    }
    model = lgb.LGBMRegressor(**params)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    lgb_metrics = evaluate_predictions(y_test, preds, risk_test)

    # Evaluasi terpisah per musim (sesuai proposal)
    peak_mask = test_df["is_peak_season"] == 1
    peak_metrics = evaluate_predictions(
        y_test[peak_mask], preds[peak_mask], risk_test[peak_mask]
    )
    offpeak_metrics = evaluate_predictions(
        y_test[~peak_mask], preds[~peak_mask], risk_test[~peak_mask]
    )

    with mlflow.start_run(run_name="lightgbm_production") as run:
        mlflow.set_tag("dvc_md5", DVC_MD5_HASH)
        mlflow.set_tag("model_type", "lightgbm")
        mlflow.log_params(params)
        mlflow.log_metrics(lgb_metrics)
        mlflow.log_metrics({f"peak_{k}": v for k, v in peak_metrics.items()})
        mlflow.log_metrics({f"offpeak_{k}": v for k, v in offpeak_metrics.items()})

        # Simpan daftar fitur & model ke MLflow Registry
        with open("model/feature_cols.json", "w") as f:
            json.dump(feature_cols, f)
        mlflow.log_artifact("model/feature_cols.json")
        mlflow.lightgbm.log_model(
            model,
            artifact_path="model",
            registered_model_name="GambutSiagaLightGBM",
        )

        print("\n=== PERBANDINGAN HASIL EVALUASI DATA UJI (>= 2025) ===")
        summary = pd.DataFrame(
            [naive_metrics, rf_metrics, lgb_metrics],
            index=["Seasonal Naive", "Random Forest", "LightGBM (Utama)"],
        )
        print(summary.round(4))
        print(f"\n[OK] Model terdaftar di MLflow Run ID: {run.info.run_id}")

if __name__ == "__main__":
    main()
