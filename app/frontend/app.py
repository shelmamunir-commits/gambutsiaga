import os
import requests
import pandas as pd
import streamlit as st
import folium
from streamlit_folium import st_folium

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend-api:8000")

st.set_page_config(page_title="GambutSiaga — Prioritas Karhutla", layout="wide")
st.title("GambutSiaga: Prediksi & Prioritas Urgensi Karhutla Lahan Gambut")
st.caption(
    "Prediksi titik panas (hotspot) 7 hari ke depan pada 5 provinsi prioritas gambut (NASA FIRMS & LightGBM)."
)

month = st.sidebar.slider("Simulasi Bulan Analisis", min_value=1, max_value=12, value=11)
st.sidebar.info("Puncak musim kemarau gambut: Agustus (8) – Oktober (10).")

RISK_COLORS = {
    "Kritis": "darkred",
    "Tinggi": "red",
    "Sedang": "orange",
    "Rendah": "green",
}

try:
    response = requests.get(f"{BACKEND_URL}/api/v1/urgency", params={"month": month}, timeout=5)
    response.raise_for_status()
    data = response.json()
    df = pd.DataFrame(data)

    col_map, col_table = st.columns([1.3, 1])

    with col_map:
        st.subheader("Peta Koroplet / Titik Urgensi Provinsi")
        m = folium.Map(location=[-1.5, 108.0], zoom_start=5, tiles="CartoDB positron")
        for row in data:
            folium.CircleMarker(
                location=[row["lat"], row["lon"]],
                radius=10 + (row["urgency_score"] / 4),
                color=RISK_COLORS.get(row["risk_level"], "blue"),
                fill=True,
                fill_opacity=0.75,
                popup=(
                    f"<b>{row['province']}</b><br>"
                    f"Level Risiko: {row['risk_level']}<br>"
                    f"Skor Urgensi: {row['urgency_score']}<br>"
                    f"Prediksi 7 Hari: {row['predicted_hotspots_7d']} hotspot"
                ),
            ).add_to(m)
        st_folium(m, width=650, height=430)

    with col_table:
        st.subheader("Peringkat Prioritas Penanganan")
        st.dataframe(
            df[["province", "risk_level", "urgency_score", "predicted_hotspots_7d"]].rename(
                columns={
                    "province": "Provinsi",
                    "risk_level": "Level Risiko",
                    "urgency_score": "Skor Urgensi",
                    "predicted_hotspots_7d": "Prediksi 7 Hari",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )
        st.bar_chart(df.set_index("province")["predicted_hotspots_7d"])

except Exception as err:
    st.error(f"Gagal terhubung ke backend-api ({BACKEND_URL}): {err}")
