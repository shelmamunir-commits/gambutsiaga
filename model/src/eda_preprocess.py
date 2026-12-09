import pandas as pd
import numpy as np

RAW_PATH = "data/raw/daily_province.csv"
OUT_PATH = "data/processed/hotspots_prepared.parquet"

# 5 provinsi gambut prioritas sesuai proposal (dalam format nama dataset)
TARGET_PROVINCES = [
    "Riau",
    "Jambi",
    "South Sumatra",
    "West Kalimantan",
    "Central Kalimantan",
]

def main():
    df = pd.read_csv(RAW_PATH)
    df["date"] = pd.to_datetime(df["date"])

    print("=== 1. RINGKASAN DATASET MENTAH ===")
    print(f"Rentang tanggal : {df['date'].min().date()} s.d. {df['date'].max().date()}")
    print(f"Total baris     : {len(df):,}")
    print(f"Jumlah provinsi : {df['province'].nunique()}")
    print("\nDaftar provinsi yang tersedia:")
    print(sorted(df["province"].unique()))

    # Filter ke 5 provinsi gambut fokus
    df_sub = df[df["province"].isin(TARGET_PROVINCES)].copy()

    # Hitung total hotspot harian (gabungan SNPP & NOAA-20)
    df_sub["total_hotspots"] = df_sub["hotspots_snpp"].fillna(0) + df_sub["hotspots_noaa20"].fillna(0)
    df_sub["high_conf"] = df_sub["high_confidence_snpp"].fillna(0)
    df_sub["frp_sum"] = df_sub["frp_sum_snpp"].fillna(0.0)

    # Lengkapi kalender harian penuh per provinsi (isi 0 jika hari itu tidak ada hotspot)
    full_dates = pd.date_range(df_sub["date"].min(), df_sub["date"].max(), freq="D")
    grid = pd.MultiIndex.from_product(
        [TARGET_PROVINCES, full_dates], names=["province", "date"]
    ).to_frame(index=False)

    df_full = grid.merge(
        df_sub[["province", "date", "total_hotspots", "high_conf", "frp_sum"]],
        on=["province", "date"],
        how="left",
    ).fillna({"total_hotspots": 0, "high_conf": 0, "frp_sum": 0.0})

    df_full = df_full.sort_values(["province", "date"]).reset_index(drop=True)

    # Target: Akumulasi hotspot 7 hari ke depan (t+1 s.d. t+7)
    df_full["target_7d"] = (
        df_full.groupby("province")["total_hotspots"]
        .transform(lambda s: s.shift(-1).rolling(7, min_periods=7).sum().shift(-6))
    )

    # Buang 7 hari terakhir per provinsi yang belum punya target lengkap
    df_full = df_full.dropna(subset=["target_7d"]).reset_index(drop=True)

    # Definisikan 4 level risiko/urgensi (Rendah, Sedang, Tinggi, Kritis) berdasarkan kuantil data latih (< 2025)
    train_mask = df_full["date"] < "2025-01-01"
    q50, q75, q90 = df_full.loc[train_mask, "target_7d"].quantile([0.50, 0.75, 0.90])

    def assign_risk(val):
        if val <= q50:
            return 0  # Rendah
        elif val <= q75:
            return 1  # Sedang
        elif val <= q90:
            return 2  # Tinggi
        else:
            return 3  # Kritis

    df_full["risk_level"] = df_full["target_7d"].apply(assign_risk)

    print("\n=== 2. AMBANG BATAS LEVEL URGENSI (DARI DATA TRAIN < 2025) ===")
    print(f"Rendah (0) : <= {q50:.1f} hotspot/7 hari")
    print(f"Sedang (1) : {q50:.1f} - {q75:.1f}")
    print(f"Tinggi (2) : {q75:.1f} - {q90:.1f}")
    print(f"Kritis (3) : > {q90:.1f}")

    print("\n=== 3. DISTRIBUSI DATA TEMPORAL ===")
    print(f"Data Train (< 2025)  : {train_mask.sum():,} baris")
    print(f"Data Test (>= 2025)  : {(~train_mask).sum():,} baris")
    print("\nTotal hotspot historis per provinsi fokus:")
    print(df_full.groupby("province")["total_hotspots"].sum().sort_values(ascending=False))

    df_full.to_parquet(OUT_PATH, index=False)
    print(f"\n[OK] Data siap latih tersimpan di: {OUT_PATH}")

if __name__ == "__main__":
    main()
