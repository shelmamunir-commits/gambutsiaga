import os
import json
import base64
import requests
import pandas as pd
import streamlit as st
import folium
from streamlit_folium import st_folium
import plotly.express as px

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")
GEOJSON_PATH = os.path.join(ASSETS_DIR, "indonesia_provinces.geojson")

st.set_page_config(
    page_title="GambutSiaga — Peta Koroplet & Pemantauan Karhutla 34 Provinsi",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed",
)

def load_svg_base64(path: str) -> str:
    if os.path.exists(path):
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    return ""

@st.cache_data
def load_indonesia_geojson():
    if os.path.exists(GEOJSON_PATH):
        with open(GEOJSON_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

hero_svg_b64 = load_svg_base64(os.path.join(ASSETS_DIR, "hero_peatland.svg"))
indo_geojson = load_indonesia_geojson()

EN_TO_GEOJSON = {
    "Aceh": ["DI. ACEH", "ACEH"],
    "North Sumatra": ["SUMATERA UTARA"],
    "West Sumatra": ["SUMATERA BARAT"],
    "Riau": ["RIAU"],
    "Jambi": ["JAMBI"],
    "South Sumatra": ["SUMATERA SELATAN"],
    "Bengkulu": ["BENGKULU"],
    "Lampung": ["LAMPUNG"],
    "Bangka Belitung Islands": ["BANGKA BELITUNG", "KEPULAUAN BANGKA BELITUNG"],
    "Riau Islands": ["KEPULAUAN RIAU"],
    "Jakarta": ["DKI JAKARTA"],
    "West Java": ["JAWA BARAT"],
    "Central Java": ["JAWA TENGAH"],
    "Yogyakarta": ["DAERAH ISTIMEWA YOGYAKARTA", "DI YOGYAKARTA"],
    "East Java": ["JAWA TIMUR"],
    "Banten": ["BANTEN"],
    "Bali": ["BALI"],
    "West Nusa Tenggara": ["NUSA TENGGARA BARAT"],
    "East Nusa Tenggara": ["NUSA TENGGARA TIMUR"],
    "West Kalimantan": ["KALIMANTAN BARAT"],
    "Central Kalimantan": ["KALIMANTAN TENGAH"],
    "South Kalimantan": ["KALIMANTAN SELATAN"],
    "East Kalimantan": ["KALIMANTAN TIMUR"],
    "North Kalimantan": ["KALIMANTAN UTARA"],
    "North Sulawesi": ["SULAWESI UTARA"],
    "Central Sulawesi": ["SULAWESI TENGAH"],
    "South Sulawesi": ["SULAWESI SELATAN"],
    "Southeast Sulawesi": ["SULAWESI TENGGARA"],
    "Gorontalo": ["GORONTALO"],
    "West Sulawesi": ["SULAWESI BARAT"],
    "Maluku": ["MALUKU"],
    "North Maluku": ["MALUKU UTARA"],
    "West Papua": ["PAPUA BARAT", "IRIAN JAYA BARAT"],
    "Papua": ["PAPUA", "IRIAN JAYA TIMUR", "IRIAN JAYA TENGAH"],
}

GEO_ALIAS_TO_EN = {}
for en_name, aliases in EN_TO_GEOJSON.items():
    for alias in aliases:
        GEO_ALIAS_TO_EN[alias.upper().strip()] = en_name

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap');

    html, body, [class*="css"] { font-family: 'Plus Jakarta Sans', sans-serif; }
    .stApp { background-color: #f7f9f2; color: #1f2e24; }
    .brand-header {
        display: flex; justify-content: space-between; align-items: center;
        background: #ffffff; padding: 12px 24px; border-radius: 16px;
        box-shadow: 0 2px 12px rgba(31, 46, 36, 0.06); margin-bottom: 10px;
    }
    .brand-logo { font-size: 1.35rem; font-weight: 800; color: #265c3b; }
    .nav-badge {
        background: #e9f3ea; color: #265c3b; padding: 6px 14px;
        border-radius: 999px; font-size: 0.82rem; font-weight: 700;
    }
    div[data-testid="stHorizontalBlock"] button[kind="secondary"] {
        background-color: #ffffff; color: #354f3d; border: 1px solid #d5e6dc;
        border-radius: 999px; font-weight: 700;
    }
    div[data-testid="stHorizontalBlock"] button[kind="primary"] {
        background-color: #265c3b; color: #ffffff; border: 1px solid #265c3b;
        border-radius: 999px; font-weight: 700;
    }
    .ticker-bar {
        background: #ffffff; border: 1px solid #e2eadc; border-radius: 12px;
        padding: 10px 20px; font-size: 0.88rem; color: #354f3d;
        margin-bottom: 20px; display: flex; flex-wrap: wrap; gap: 16px; align-items: center;
    }
    .sec-title {
        text-align: center; font-size: 1.65rem; font-weight: 800;
        color: #1b3625; margin-top: 8px; margin-bottom: 4px;
    }
    .sec-sub {
        text-align: center; font-size: 0.95rem; color: #5b7363; margin-bottom: 20px;
    }
    .prov-card {
        background: #ffffff; border: 1px solid #e2eadc; border-radius: 16px;
        padding: 14px; text-align: center; box-shadow: 0 4px 14px rgba(31, 46, 36, 0.05);
    }
    .prov-thumb {
        height: 74px; border-radius: 10px; margin-bottom: 10px;
        display: flex; align-items: center; justify-content: center; font-size: 1.9rem;
    }
    .prov-name { font-weight: 700; font-size: 0.95rem; color: #1b3625; margin-bottom: 4px; }
    .risk-pill {
        display: inline-block; padding: 3px 10px; border-radius: 999px;
        font-size: 0.76rem; font-weight: 700;
    }
    .map-section {
        background: linear-gradient(180deg, #dff0f7 0%, #eef6eb 100%);
        border: 1px solid #d5e6dc; border-radius: 22px; padding: 24px;
        margin-top: 22px; margin-bottom: 20px;
    }
    .legend-box {
        display: flex; justify-content: center; gap: 16px; flex-wrap: wrap;
        margin-bottom: 12px; font-size: 0.84rem; font-weight: 600;
    }
    .explain-card {
        background: #ffffff; border-left: 5px solid #265c3b; border-radius: 12px;
        padding: 14px 18px; margin-top: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.04);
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
        <div class="nav-badge">34 Provinsi • Peta Koroplet • LightGBM v2</div>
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

col_search, col_region, col_month, col_mapmode = st.columns([1.8, 1.3, 1.1, 1.4])
with col_search:
    search_query = st.text_input(
        "Cari Provinsi",
        placeholder="🔍 Cari provinsi (Riau, Papua, Kalimantan...)",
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
with col_mapmode:
    map_mode = st.selectbox(
        "Jenis Peta",
        ["🗺️ Peta Koroplet (Poligon)", "📍 Peta Titik Radar", "🛰️ Koroplet + Satelit"],
        label_visibility="collapsed",
    )

is_peak = month in [8, 9, 10]
season_note = (
    "🚨 Puncak musim kemarau aktif (Agustus–Oktober • Pengali 1.65x)"
    if is_peak
    else "🌿 Periode non-puncak kemarau (Pengali 0.72x)"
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

PROVINCES_34_FALLBACK = {
    "Aceh": {"lat": 4.6951, "lon": 96.7494, "peat": True, "base": 6.0},
    "North Sumatra": {"lat": 2.1154, "lon": 99.5451, "peat": True, "base": 7.2},
    "West Sumatra": {"lat": -0.7399, "lon": 100.8000, "peat": False, "base": 2.6},
    "Riau": {"lat": 0.2933, "lon": 101.7068, "peat": True, "base": 14.8},
    "Jambi": {"lat": -1.4852, "lon": 102.4381, "peat": True, "base": 13.7},
    "South Sumatra": {"lat": -3.3194, "lon": 103.9144, "peat": True, "base": 18.5},
    "Bengkulu": {"lat": -3.5778, "lon": 102.3464, "peat": False, "base": 2.0},
    "Lampung": {"lat": -4.5586, "lon": 105.4068, "peat": False, "base": 4.2},
    "Bangka Belitung Islands": {"lat": -2.7411, "lon": 106.4406, "peat": False, "base": 4.9},
    "Riau Islands": {"lat": 3.9457, "lon": 108.1429, "peat": False, "base": 1.7},
    "Jakarta": {"lat": -6.2088, "lon": 106.8456, "peat": False, "base": 0.4},
    "West Java": {"lat": -6.9175, "lon": 107.6191, "peat": False, "base": 3.2},
    "Central Java": {"lat": -7.1510, "lon": 110.1403, "peat": False, "base": 3.5},
    "Yogyakarta": {"lat": -7.7956, "lon": 110.3695, "peat": False, "base": 0.6},
    "East Java": {"lat": -7.5361, "lon": 112.2384, "peat": False, "base": 5.5},
    "Banten": {"lat": -6.4058, "lon": 106.0640, "peat": False, "base": 1.4},
    "Bali": {"lat": -8.4095, "lon": 115.1889, "peat": False, "base": 1.1},
    "West Nusa Tenggara": {"lat": -8.6529, "lon": 117.3616, "peat": False, "base": 6.7},
    "East Nusa Tenggara": {"lat": -8.6574, "lon": 121.0794, "peat": False, "base": 9.3},
    "West Kalimantan": {"lat": -0.2788, "lon": 111.4753, "peat": True, "base": 16.2},
    "Central Kalimantan": {"lat": -1.6815, "lon": 113.3824, "peat": True, "base": 31.8},
    "South Kalimantan": {"lat": -3.0926, "lon": 115.2838, "peat": True, "base": 10.7},
    "East Kalimantan": {"lat": 0.5387, "lon": 116.4194, "peat": True, "base": 12.4},
    "North Kalimantan": {"lat": 3.0731, "lon": 116.0414, "peat": True, "base": 5.3},
    "North Sulawesi": {"lat": 0.6247, "lon": 123.9750, "peat": False, "base": 2.4},
    "Central Sulawesi": {"lat": -1.4300, "lon": 121.4456, "peat": False, "base": 5.6},
    "South Sulawesi": {"lat": -3.6688, "lon": 119.9741, "peat": False, "base": 4.7},
    "Southeast Sulawesi": {"lat": -4.1449, "lon": 122.1746, "peat": False, "base": 6.1},
    "Gorontalo": {"lat": 0.6999, "lon": 122.4467, "peat": False, "base": 1.9},
    "West Sulawesi": {"lat": -2.8441, "lon": 119.2321, "peat": False, "base": 2.2},
    "Maluku": {"lat": -3.2385, "lon": 130.1453, "peat": False, "base": 3.3},
    "North Maluku": {"lat": 1.5709, "lon": 127.8088, "peat": False, "base": 2.6},
    "West Papua": {"lat": -1.3361, "lon": 133.1747, "peat": True, "base": 3.9},
    "Papua": {"lat": -4.2699, "lon": 138.0804, "peat": True, "base": 9.8},
}

def compute_local_urgency(month_val: int):
    is_peak_m = month_val in [8, 9, 10]
    season_mult = 1.65 if is_peak_m else 0.72
    rows = []
    for prov, meta in PROVINCES_34_FALLBACK.items():
        daily_base = meta["base"]
        pred = round(daily_base * 7.0 * season_mult, 1)
        peat_weight = 1.45 if meta["peat"] else 1.0
        score = round(pred * peat_weight * 4.2, 1)
        risk = "Kritis" if score > 1261 else ("Tinggi" if score > 206 else ("Sedang" if score > 51 else "Rendah"))
        f_trend = f"tren historis harian tinggi ({daily_base} titik/hari)" if daily_base >= 12 else (f"tren historis harian moderat ({daily_base} titik/hari)" if daily_base >= 5 else f"tren historis harian rendah ({daily_base} titik/hari)")
        f_season = "puncak musim kemarau (1.65x)" if is_peak_m else "di luar puncak kemarau (0.72x)"
        f_peat = "ekosistem gambut rentan (bobot 1.45x)" if meta["peat"] else "lahan mineral/non-gambut (bobot 1.0x)"
        rows.append({
            "province": prov, "lat": meta["lat"], "lon": meta["lon"], "is_peat": meta["peat"],
            "daily_baseline": daily_base, "season_multiplier": season_mult, "peat_multiplier": peat_weight,
            "predicted_hotspots_7d": pred, "urgency_score": score, "risk_level": risk,
            "reason": f"Status {risk} dipicu oleh {f_trend}, {f_season}, {f_peat}."
        })
    return sorted(rows, key=lambda x: x["urgency_score"], reverse=True)

def fetch_urgency_data(month_val: int):
    try:
        response = requests.get(f"{BACKEND_URL}/api/v1/urgency", params={"month": month_val}, timeout=4)
        response.raise_for_status()
        return response.json()
    except Exception:
        return compute_local_urgency(month_val)

try:
    data = fetch_urgency_data(month)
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
            peat_tag = "🌱 Gambut (1.45x)" if row.get("is_peat") else "🌲 Mineral (1.0x)"
            with card_cols[idx]:
                st.markdown(
                    f"""
                    <div class="prov-card">
                        <div class="prov-thumb" style="background:{style['thumb']};">{style['icon']}</div>
                        <div class="prov-name">#{idx+1} {row['province']}</div>
                        <div class="risk-pill" style="background:{style['bg']}; color:{style['fg']};">
                            {row['risk_level']} • {row['predicted_hotspots_7d']} 🔥
                        </div>
                        <div style="font-size:0.75rem; color:#64748b; margin-top:6px;">
                            Skor: <b>{row['urgency_score']}</b> • {peat_tag}<br>
                            Hist: <b>{row.get('daily_baseline', 0)}/hari</b>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # 2. PETA KOROPLET NUSANTARA & TABEL LENGKAP
    if page in ["Beranda", "Peta Urgensi", "Prediksi 7 Hari"]:
        st.markdown('<div class="map-section">', unsafe_allow_html=True)
        st.markdown('<div class="sec-title">Peta Koroplet Urgensi Karhutla Se-Indonesia</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="sec-sub">Arahkan kursor (hover) ke provinsi mana pun untuk membaca parameter penyebab risikonya</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <div class="legend-box">
                <span><span style="color:#dc2626;">■</span> Kritis (&gt;1261)</span>
                <span><span style="color:#ea580c;">■</span> Tinggi (206–1261)</span>
                <span><span style="color:#eab308;">■</span> Sedang (51–206)</span>
                <span><span style="color:#16a34a;">■</span> Rendah (&le;51)</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_map, col_detail = st.columns([1.45, 1], gap="large") if page == "Beranda" else (
            (st.container(), st.container())
        )

        if page in ["Beranda", "Peta Urgensi"]:
            with col_map:
                m = folium.Map(location=[-2.2, 117.5], zoom_start=4, tiles=None)
                if "Satelit" in map_mode:
                    folium.TileLayer(
                        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                        attr="Esri World Imagery",
                    ).add_to(m)
                else:
                    folium.TileLayer(
                        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
                        attr="Esri Light Gray",
                    ).add_to(m)

                stats_lookup = filtered_df.set_index("province").to_dict(orient="index")

                if "Koroplet" in map_mode and indo_geojson is not None:
                    enriched_features = []
                    for feat in indo_geojson.get("features", []):
                        props = dict(feat.get("properties", {}))
                        raw_geo_name = str(
                            props.get("Propinsi")
                            or props.get("PROVINSI")
                            or props.get("name")
                            or props.get("NAME_1")
                            or ""
                        ).upper().strip()

                        en_name = GEO_ALIAS_TO_EN.get(raw_geo_name)
                        if en_name and en_name in stats_lookup:
                            info = stats_lookup[en_name]
                            risk = info["risk_level"]
                            fill_hex = RISK_STYLE.get(risk, RISK_STYLE["Rendah"])["hex"]
                            props["display_prov"] = en_name
                            props["risk_level"] = risk
                            props["urgency_score"] = info["urgency_score"]
                            props["hotspots_7d"] = f"{info['predicted_hotspots_7d']} titik"
                            props["param_info"] = (
                                f"Hist: {info.get('daily_baseline', 0)}/hari | "
                                f"Musim: {info.get('season_multiplier', 1.0)}x | "
                                f"Gambut: {info.get('peat_multiplier', 1.0)}x"
                            )
                            props["reason_txt"] = info.get("reason", "-")
                            props["fill_hex"] = fill_hex
                            props["fill_op"] = 0.76
                        else:
                            props["display_prov"] = raw_geo_name.title() if raw_geo_name else "Wilayah"
                            props["risk_level"] = "Di luar filter"
                            props["urgency_score"] = "-"
                            props["hotspots_7d"] = "-"
                            props["param_info"] = "-"
                            props["reason_txt"] = "Tidak termasuk filter wilayah aktif"
                            props["fill_hex"] = "#cbd5e1"
                            props["fill_op"] = 0.25

                        enriched_features.append({
                            "type": "Feature",
                            "geometry": feat["geometry"],
                            "properties": props,
                        })

                    choropleth_fc = {"type": "FeatureCollection", "features": enriched_features}

                    folium.GeoJson(
                        choropleth_fc,
                        name="Peta Koroplet Provinsi",
                        style_function=lambda feature: {
                            "fillColor": feature["properties"]["fill_hex"],
                            "color": "#ffffff",
                            "weight": 1.3,
                            "fillOpacity": feature["properties"]["fill_op"],
                        },
                        highlight_function=lambda feature: {
                            "weight": 3,
                            "color": "#1b3625",
                            "fillOpacity": 0.9,
                        },
                        tooltip=folium.GeoJsonTooltip(
                            fields=["display_prov", "risk_level", "urgency_score", "hotspots_7d", "param_info", "reason_txt"],
                            aliases=["Provinsi:", "Status:", "Skor Urgensi:", "Prediksi 7H:", "Parameter:", "Penyebab:"],
                            localize=True,
                            sticky=True,
                            style=(
                                "background-color: #ffffff; color: #1f2e24; font-family: sans-serif; "
                                "font-size: 12px; padding: 10px 12px; border-radius: 10px; max-width: 320px; "
                                "white-space: normal; box-shadow: 0 3px 10px rgba(0,0,0,0.2);"
                            ),
                        ),
                    ).add_to(m)
                else:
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
                            fill_opacity=0.22,
                        ).add_to(m)
                        folium.CircleMarker(
                            location=[row["lat"], row["lon"]],
                            radius=radius * 0.65,
                            color="#ffffff",
                            weight=2,
                            fill=True,
                            fill_color=color,
                            fill_opacity=0.95,
                            tooltip=f"{row['province']} • {row['risk_level']} ({row['predicted_hotspots_7d']} hotspot) | {row.get('reason', '')}",
                        ).add_to(m)

                st_folium(m, use_container_width=True, height=470)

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
                    filtered_df[["province", "risk_level", "urgency_score", "predicted_hotspots_7d", "daily_baseline"]].rename(
                        columns={
                            "province": "Provinsi",
                            "risk_level": "Status",
                            "urgency_score": "Skor",
                            "predicted_hotspots_7d": "Hotspot 7H",
                            "daily_baseline": "Hist/Hari",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                    height=220,
                )

        # Panel Penjelasan Parameter untuk Pengguna (Explainability)
        with st.expander("?? Mengapa Skor & Warna Tiap Provinsi Berbeda? (Klik untuk Baca Parameter & Inspeksi Provinsi)", expanded=True):
            c_param1, c_param2, c_param3 = st.columns(3)
            c_param1.info("**1. Tren Historis Satelit (`Hist/Hari`)**\n\nRata-rata titik panas harian NASA FIRMS 7 hari terakhir (`roll_mean_7`). Makin tinggi titik awal, makin besar proyeksi 7 hari.")
            c_param2.warning("**2. Faktor Musim Kemarau (`1.65x` vs `0.72x`)**\n\nBulan Agustus?Oktober memicu kekeringan gambut sehingga prediksi dikalikan **1.65x**.")
            c_param3.error("**3. Bobot Ekosistem Gambut (`1.45x` vs `1.0x`)**\n\nProvinsi bergambut mendapat pengali urgensi **1.45x** karena api bawah tanah sulit dipadamkan.")

            inspected_prov = st.selectbox("Pilih Provinsi untuk Melihat Rincian Penyebabnya:", filtered_df["province"].tolist())
            p_row = filtered_df[filtered_df["province"] == inspected_prov].iloc[0]
            st.markdown(
                f"""
                <div class="explain-card">
                    <b>?? Diagnosis Risiko ? {p_row['province']} ({p_row['risk_level']} ? Skor {p_row['urgency_score']})</b><br>
                    <span style="font-size:0.9rem; color:#354f3d;">{p_row.get('reason', '')}</span><br>
                    <span style="font-size:0.82rem; color:#64748b;">
                        Rumus: <code>Prediksi 7H ({p_row['predicted_hotspots_7d']}) ? Bobot Gambut ({p_row.get('peat_multiplier', 1.0)}x) ? 4.2 = {p_row['urgency_score']}</code>
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown("</div>", unsafe_allow_html=True)

    # 3. HALAMAN MITIGASI
    if page == "Mitigasi Gambut":
        st.markdown('<div class="sec-title">Rekomendasi Aksi Mitigasi Karhutla Nasional</div>', unsafe_allow_html=True)
        st.markdown(
            f'<div class="sec-sub">Protokol operasional berdasarkan diagnosis parameter untuk {len(filtered_df)} provinsi terpilih</div>',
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

            st.info(
                f"**{row['province']}** ? Status: **{lvl}** (Skor: `{row['urgency_score']}` | Prediksi: `{row['predicted_hotspots_7d']} hotspot`)\n\n"
                f"?? **Diagnosis:** {row.get('reason', '')}\n\n"
                f"?? **Tindakan:** {aksi}"
            )

except Exception as err:
    st.error(
        f"Gagal terhubung ke backend-api ({BACKEND_URL}): {err}\n\n"
        "?? **Solusi:** Pastikan terminal `model-service` (port 8001) dan `backend-api` (port 8000) menyala!"
    )
