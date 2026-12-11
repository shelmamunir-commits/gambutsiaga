@"
# 🔥 GambutSiaga Nusantara — Sistem Peringatan Dini & Prioritas Karhutla Lahan Gambut

**GambutSiaga** adalah platform pemantauan dan prediksi titik panas (*hotspot*) kebakaran hutan dan lahan (karhutla) 7 hari ke depan untuk **34 provinsi di Indonesia** dengan fokus prioritas pada ekosistem lahan gambut.

Sistem ini menggabungkan data historis satelit **NASA FIRMS**, pemodelan machine learning **LightGBM**, serta visualisasi **Peta Koroplet (*Choropleth*)** interaktif berbasis arsitektur *microservices*.

---

## 🏗️ Arsitektur Layanan (*Microservices*)

Proyek ini terdiri dari 3 layanan terpisah yang saling terhubung melalui REST API:

| Layanan | Direktori | Port | Peran Utama |
| :--- | :--- | :---: | :--- |
| **Model Service** | `app/model-service` | `8001` | Menjalankan inferensi model **LightGBM** (`lgbm_hotspot_7d.joblib`) dan proyeksi musiman 7 hari untuk 34 provinsi. |
| **Backend API** | `app/backend-api` | `8000` | Mengagregasi prediksi titik panas, menghitung **Skor Urgensi** berbobot gambut, mengklasifikasikan level risiko, dan menghasilkan diagnosis parameter (*explainability*). |
| **Frontend Portal** | `app/frontend` | `8501` | Antarmuka *Eco-Portal* berbasis **Streamlit**, **Folium** (Peta Koroplet & Radar), dan **Plotly** untuk analisis spasial dan rekomendasi mitigasi. |

---

## 🧮 Metodologi & Formula Skor Urgensi

Setiap provinsi dievaluasi menggunakan tiga parameter utama yang ditampilkan secara transparan kepada pengguna:

1. **Tren Historis Satelit (`daily_baseline`):** Rata-rata kemunculan titik panas harian 7 hari terakhir (`roll_mean_7`).
2. **Faktor Musim Kemarau (`season_multiplier`):** Pengali **1.65x** pada puncak musim kemarau gambut (Agustus–Oktober) dan **0.72x** di luar puncak kemarau.
3. **Bobot Ekosistem Gambut (`peat_multiplier`):** Pengali **1.45x** untuk 12 provinsi bergambut karena karakteristik api gambut bawah permukaan yang sulit dipadamkan, dan **1.0x** untuk wilayah mineral/non-gambut.

$$\text{Skor Urgensi} = \text{Prediksi Hotspot 7 Hari} \times \text{Bobot Gambut} \times 4.2$$

**Klasifikasi Tingkat Risiko:**
* 🔴 **Kritis:** Skor $> 1261$
* 🟠 **Tinggi:** Skor $206 - 1261$
* 🟡 **Sedang:** Skor $51 - 206$
* 🟢 **Rendah:** Skor $\le 51$

---

## ✨ Fitur Utama

* **Peta Koroplet (*Choropleth*) 34 Provinsi:** Visualisasi batas poligon seluruh provinsi di Indonesia dari Sabang sampai Merauke dengan *hover tooltip* berisi parameter dan penyebab risiko.
* **Multi-Mode Peta:** Mendukung perpindahan langsung antara **Peta Koroplet (Poligon)**, **Peta Titik Radar**, dan **Koroplet + Citra Satelit (Esri)**.
* **Panel Diagnosis Parameter (*Explainability*):** Menjelaskan alasan di balik skor tiap provinsi beserta rincian perhitungannya.
* **Rekomendasi Mitigasi Otomatis:** Panduan tindakan lapangan (sekat kanal, patroli drone termal, hingga *water bombing*) berdasarkan level risiko tiap provinsi.

---

## 🚀 Cara Menjalankan Secara Lokal

### 1. Clone Repositori & Siapkan Virtual Environment
```powershell
git clone <URL_REPO_GITHUB_ANDA>
cd gambutsiaga
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r app/model-service/requirements.txt -r app/backend-api/requirements.txt -r app/frontend/requirements.txt