import os
import base64
import requests
import pandas as pd
import streamlit as st
import folium
from streamlit_folium import st_folium
import plotly.express as px

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="GambutSiaga — Pemantauan Karhutla 34 Provinsi Indonesia",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed",
)

def load_svg_base64(path: str) -> str:
    if os.path.exists(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    return ""

hero_svg_b64 = load_svg_base64(os.path.join(os.path.dirname(__file__), "assets", "hero_peatland.svg"))

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    .stApp {
        background-color: #f7f9f2;
        color: #1f2e24;
    }
    .brand-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        background: #ffffff;
        padding: 12px 24px;
        border-radius: 16px;
        box-shadow: 0 2px 12px rgba(31, 46, 36, 0.06);
        margin-bottom: 10px;
    }
    .brand-logo {
        font-size: 1.35rem;
        font-weight: 800;
        color: #265c3b;
    }
    .nav-badge {
        background: #e9f3ea;
        color: #265c3b;
        padding: 6px 14px;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
    }
    div[data-testid="stHorizontalBlock"] button[kind="secondary"] {
        background-color: #ffffff;
        color: #354f3d;
        border: 1px solid #d5e6dc;
        border-radius: 999px;
        font-weight: 700;
    }
    div[data-testid="stHorizontalBlock"] button[kind="primary"] {
        background-color: #265c3b;
        color: #ffffff;
        border: 1px solid #265c3b;
        border-radius: 999px;
        font-weight: 700;
    }
    .ticker-bar {
        background: #ffffff;
        border: 1px solid #e2eadc;
        border-radius: 12px;
        padding: 10px 20px;
        font-size: 0.88rem;
        color: #354f3d;
        margin-bottom: 20px;
        display: flex;
        flex-wrap: wrap;
        gap: 16px;
        align-items: center;
    }
    .sec-title {
        text-align: center;
        font-size: 1.65rem;
        font-weight: 800;
        color: #1b3625;
        margin-top: 8px;
        margin-bottom: 4px;
    }
    .sec-sub {
        text-align: center;
        font-size: 0.95rem;
        color: #5b7363;
        margin-bottom: 20px;
    }
    .prov-card {
        background: #ffffff;
        border: 1px solid #e2eadc;
        border-radius: 16px;
        padding: 14px;
        text-align: center;
        box-shadow: 0 4px 14px rgba(31, 46, 36, 0.05);
    }
    .prov-thumb {
        height: 74px;
        border-radius: 10px;
        margin-bottom: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.9rem;
    }
    .prov-name {
        font-weight: 700;
        font-size: 0.95rem;
        color: #1b3625;
        margin-bottom: 4px;
    }
    .risk-pill {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 700;
    }
    .map-section {
        background: linear-gradient(180deg, #dff0f7 0%, #eef6eb 100%);
        border: 1px solid #d5e6dc;
        border-radius: 22px;
        padding: 24px;
        margin-top: 22px;
        margin-bottom: 20px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "active_page" not in st.session_state:
    st.session_state.active_page = "Beranda"

st.markdown(
    """
    <div class="brand-header">
        <div class="brand-logo">🔥 GambutSiaga Nusantara</div>
        <div class="nav-badge">34 Provinsi • NASA FIRMS • LightGBM v2</div>
    </div>
    """,
    unsafe_allow_html=True,
)

nav_cols = st.columns(4)
pages = ["Beranda", "Peta Urgensi", "Prediksi 7 Hari", "Mitigasi Gambut"]
for i, page_name in enumerate(pages):
    btn_type = "primary" if st.session_state.active_page == page_name else "secondary"
    if nav_cols[i].button(page_name, key=f"nav_{page_name}", use_container_width=True, type=btn_type):
        st.session_state.active_page = page_name
        st.rerun()

if st.session_state.active_page == "Beranda" and hero_svg_b64:
    st.markdown(
        f"""
        <div style="border-radius: 20px; overflow: hidden; box-shadow: 0 6px 20px rgba(31,46,36,0.08); margin: 10px 0 12px 0;">
            <img src="data:image/svg+xml;base64,{hero_svg_b64}" style="width: 100%; display: block;"/>
        </div>
        """,
        unsafe_allow_html=True,
    )

month_names = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember"
]

col_search, col_region, col_month, col_view = st.columns([2.0, 1.3, 1.2, 1.3])
with col_search:
    search_query = st.text_input(
        "Cari Provinsi",
        placeholder="🔍 Cari provinsi (Papua, Aceh, Riau, East Java...)",
        label_visibility="collapsed",
    )
with col_region:
    region_filter = st.selectbox(
        "Cakupan Wilayah",
        ["Semua 34 Provinsi", "Khusus Provinsi Gambut (12)", "Sumatera", "Kalimantan", "Jawa & Bali-Nusra", "Sulawesi, Maluku & Papua"],
        label_visibility="collapsed",
    )
with col_month:
    month = st.selectbox(
        "Bulan Analisis",
        options=list(range(1, 13)),
        index=8,
        format_func=lambda m: f"📅 {month_names[m]}",
        label_visibility="collapsed",
    )
with col_view:
    map_style = st.selectbox(
        "Tampilan Peta",
        ["Peta Geografis Alam", "Citra Satelit Realistis", "Peta Jalan (OSM)"],
        label_visibility="collapsed",
    )

is_peak = month in [8, 9, 10]
season_note = (
    "🚨 Puncak musim kemarau aktif (Agustus–Oktober)"
    if is_peak
    else "🌿 Periode non-puncak kemarau (pemantauan rutin)"
)
st.markdown(
    f"""
    <div class="ticker-bar">
        <b>🔥 Kabar Siaga Nasional:</b>
        <span>• {season_note}</span>
        <span>• Cakupan: <b>{region_filter}</b></span>
    </div>
    """,
    unsafe_allow_html=True,
)

RISK_STYLE = {
    "Kritis": {"bg": "#fee2e2", "fg": "#b91c1c", "hex": "#dc2626", "thumb": "linear-gradient(135deg,#fca5a5,#ef4444)", "icon": "🚨"},
    "Tinggi": {"bg": "#ffedd5", "fg": "#c2410c", "hex": "#ea580c", "thumb": "linear-gradient(135deg,#fdba74,#f97316)", "icon": "🔥"},
    "Sedang": {"bg": "#fef9c3", "fg": "#a16207", "hex": "#eab308", "thumb": "linear-gradient(135deg,#fde047,#eab308)", "icon": "⚠️"},
    "Rendah": {"bg": "#dcfce7", "fg": "#15803d", "hex": "#16a34a", "thumb": "linear-gradient(135deg,#86efac,#22c55e)", "icon": "🌿"},
}

REGION_GROUPS = {
    "Sumatera": {"Aceh", "North Sumatra", "West Sumatra", "Riau", "Jambi", "South Sumatra", "Bengkulu", "Lampung", "Bangka Belitung Islands", "Riau Islands"},
    "Kalimantan": {"West Kalimantan", "Central Kalimantan", "South Kalimantan", "East Kalimantan", "North Kalimantan"},
    "Jawa & Bali-Nusra": {"Jakarta", "West Java", "Central Java", "Yogyakarta", "East Java", "Banten", "Bali", "West Nusa Tenggara", "East Nusa Tenggara"},
    "Sulawesi, Maluku & Papua": {"North Sulawesi", "Central Sulawesi", "South Sulawesi", "Southeast Sulawesi", "Gorontalo", "West Sulawesi", "Maluku", "North Maluku", "West Papua", "Papua"},
}

try:
    response = requests.get(f"{BACKEND_URL}/api/v1/urgency", params={"month": month}, timeout=15)
    response.raise_for_status()
    data = response.json()
    df = pd.DataFrame(data).sort_values("urgency_score", ascending=False).reset_index(drop=True)

    filtered_df = df.copy()
    if region_filter == "Khusus Provinsi Gambut (12)":
        filtered_df = filtered_df[filtered_df["is_peat"] == True]
    elif region_filter in REGION_GROUPS:
        filtered_df = filtered_df[filtered_df["province"].isin(REGION_GROUPS[region_filter])]

    if search_query.strip():
        filtered_df = filtered_df[
            filtered_df["province"].str.contains(search_query.strip(), case=False, na=False)
        ]
    if filtered_df.empty:
        filtered_df = df

    page = st.session_state.active_page

    # 1. TOP 5 KARTU PRIORITAS TERTINGGI
    if page in ["Beranda", "Prediksi 7 Hari"]:
        st.markdown('<div class="sec-title">Top 5 Provinsi Prioritas Siaga Tertinggi</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="sec-sub">Peringkat teratas berdasarkan prediksi titik panas (hotspot) 7 hari ke depan</div>',
            unsafe_allow_html=True,
        )
        top5_df = filtered_df.head(5).reset_index(drop=True)
        card_cols = st.columns(len(top5_df))
        for idx, row in top5_df.iterrows():
            style = RISK_STYLE.get(row["risk_level"], RISK_STYLE["Rendah"])
            peat_tag = "🌱 Gambut" if row.get("is_peat") else "🌲 Non-Gambut"
            with card_cols[idx]:
                st.markdown(
                    f"""
                    <div class="prov-card">
                        <div class="prov-thumb" style="background:{style['thumb']};">{style['icon']}</div>
                        <div class="prov-name">#{idx+1} {row['province']}</div>
                        <div class="risk-pill" style="background:{style['bg']}; color:{style['fg']};">
                            {row['risk_level']} • {row['predicted_hotspots_7d']} 🔥
                        </div>
                        <div style="font-size:0.76rem; color:#64748b; margin-top:6px;">
                            Skor: <b>{row['urgency_score']}</b> • {peat_tag}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # 2. PETA NUSANTARA & TABEL LENGKAP 34 PROVINSI
    if page in ["Beranda", "Peta Urgensi", "Prediksi 7 Hari"]:
        st.markdown('<div class="map-section">', unsafe_allow_html=True)
        st.markdown('<div class="sec-title">Peta Pemantauan Urgensi Karhutla Se-Indonesia</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="sec-sub">Menampilkan {len(filtered_df)} Provinsi dari Sabang sampai Merauke</div>',
            unsafe_allow_html=True,
        )

        col_map, col_detail = st.columns([1.45, 1], gap="large") if page == "Beranda" else (
            (st.container(), st.container())
        )

        if page in ["Beranda", "Peta Urgensi"]:
            with col_map:
                # Zoom out Nusantara agar Sumatera, Kalimantan, Jawa, Sulawesi, dan Papua terlihat sekaligus
                m = folium.Map(location=[-2.2, 117.5], zoom_start=4, tiles=None)
                if map_style == "Peta Geografis Alam":
                    folium.TileLayer(
                        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}",
                        attr="Esri World Topo",
                    ).add_to(m)
                elif map_style == "Citra Satelit Realistis":
                    folium.TileLayer(
                        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                        attr="Esri World Imagery",
                    ).add_to(m)
                    folium.TileLayer(
                        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
                        attr="Esri Labels",
                        overlay=True,
                    ).add_to(m)
                else:
                    folium.TileLayer("OpenStreetMap").add_to(m)

                for _, row in filtered_df.iterrows():
                    style = RISK_STYLE.get(row["risk_level"], RISK_STYLE["Rendah"])
                    color = style["hex"]
                    radius = min(28, max(8, 7 + (row["urgency_score"] / 45)))

                    folium.CircleMarker(
                        location=[row["lat"], row["lon"]],
                        radius=radius * 1.45,
                        color=color,
                        weight=1,
                        fill=True,
                        fill_color=color,
                        fill_opacity=0.2,
                    ).add_to(m)

                    folium.CircleMarker(
                        location=[row["lat"], row["lon"]],
                        radius=radius * 0.65,
                        color="#ffffff",
                        weight=2,
                        fill=True,
                        fill_color=color,
                        fill_opacity=0.95,
                        tooltip=f"{row['province']} • {row['risk_level']} ({row['predicted_hotspots_7d']} hotspot | Skor: {row['urgency_score']})",
                    ).add_to(m)

                st_folium(m, use_container_width=True, height=460)

        if page in ["Beranda", "Prediksi 7 Hari"]:
            with col_detail:
                st.markdown("#### 📊 Top 10 Proyeksi Hotspot 7 Hari")
                top_chart = filtered_df.head(10)
                fig = px.bar(
                    top_chart,
                    x="predicted_hotspots_7d",
                    y="province",
                    orientation="h",
                    color="risk_level",
                    color_discrete_map={k: v["hex"] for k, v in RISK_STYLE.items()},
                    text="predicted_hotspots_7d",
                    labels={"predicted_hotspots_7d": "Prediksi Hotspot (7 Hari)", "province": "", "risk_level": "Status"},
                )
                fig.update_layout(
                    plot_bgcolor="rgba(255,255,255,0.65)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#1f2e24"),
                    yaxis=dict(autorange="reversed"),
                    margin=dict(l=10, r=25, t=10, b=10),
                    height=260,
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                )
                fig.update_traces(texttemplate="%{text:.1f}", textposition="outside")
                st.plotly_chart(fig, use_container_width=True)

                st.dataframe(
                    filtered_df[["province", "risk_level", "urgency_score", "predicted_hotspots_7d"]].rename(
                        columns={
                            "province": "Provinsi",
                            "risk_level": "Status",
                            "urgency_score": "Skor",
                            "predicted_hotspots_7d": "Hotspot 7H",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                    height=220,
                )

        st.markdown("</div>", unsafe_allow_html=True)

    # 3. HALAMAN MITIGASI
    if page == "Mitigasi Gambut":
        st.markdown('<div class="sec-title">Rekomendasi Aksi Mitigasi Karhutla Nasional</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="sec-sub">Protokol operasional untuk {len(filtered_df)} provinsi terpilih</div>',
            unsafe_allow_html=True,
        )
        for _, row in filtered_df.iterrows():
            lvl = row["risk_level"]
            if lvl == "Kritis":
                aksi = "Mobilisasi pemadaman udara (water bombing), aktivasi posko darurat 24 jam, dan pembasahan sekat kanal prioritas."
            elif lvl == "Tinggi":
                aksi = "Patroli darat & drone termal harian, pengecekan tinggi muka air tanah (TMAT), dan siaga regu Manggala Agni."
            elif lvl == "Sedang":
                aksi = "Pemeliharaan sekat kanal / embung air, sosialisasi larangan membakar lahan, dan pemantauan satelit berkala."
            else:
                aksi = "Pemantauan rutin dashboard satelit NASA FIRMS dan kesiapsiagaan posko wilayah."

            st.info(f"**{row['province']}** — Status: **{lvl}** (Skor: {row['urgency_score']} | Prediksi: {row['predicted_hotspots_7d']} hotspot)\n\n👉 **Tindakan:** {aksi}")

except Exception as err:
    st.error(
        f"Gagal terhubung ke backend-api ({BACKEND_URL}): {err}\n\n"
        "💡 **Solusi:** Pastikan terminal model-service (port 8001) dan ackend-api (port 8000) menyala!"
    )
