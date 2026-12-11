# GambutSiaga — Sistem Prediksi dan Prioritas Urgensi Karhutla Lahan Gambut

**Proyek Ujian Akhir Semester (UAS) — Sistem Operasi**  
Program Studi S1 Kecerdasan Artifisial, Fakultas Matematika dan Ilmu Pengetahuan Alam  
Universitas Negeri Surabaya (UNESA) — 2026

## Deskripsi Singkat
**GambutSiaga** adalah sistem web berbasis *microservices* yang memprediksi jumlah titik panas (*hotspot*) kebakaran hutan dan lahan 7 hari ke depan per provinsi menggunakan data historis NASA FIRMS (dengan fokus pada provinsi rawan gambut: Riau, Jambi, Sumatra Selatan, Kalimantan Barat, dan Kalimantan Tengah), lalu menghitung skor urgensi serta level risiko (*Rendah, Sedang, Tinggi, Kritis*).

## Anggota Kelompok & Pembagian Peran
| Nama Anggota | NIM | Peran & Konsep yang Ditangani | Analisis Sistem Operasi |
| :--- | :--- | :--- | :--- |
| **Khaira Humaira** | 25032014047 | AI & MLOps (EDA, *feature engineering*, training LightGBM, MLflow tracking, DVC) | Manajemen memori & *OOM killer* (`memory.max`, exit code 137) |
| **Shelma Nasywa Ramadhani Munir** | 25032014056 | Docker & MLOps (*frontend/backend API*, *multi-stage non-root Dockerfile*, `docker-compose`, GHCR, Makefile, Prometheus & Grafana) | *cgroups* & *namespaces* (PID, network, mount, `cpu.weight`) |
| **Khashia Arifa Zahra** | 25032014019 | Kubernetes & Resource Management (*manifest*, *probes*, HPA, *self-healing*, *profiling*, *load test*) | Penjadwalan CPU (CFS) & *CPU throttling* (`cpu.max`) |

## Arsitektur Sistem (6 Microservices)
1. **`frontend`**: Dashboard interaktif peta koroplet urgensi, tabel peringkat, dan grafik tren (Streamlit + Folium).
2. **`backend-api`**: Gerbang API utama untuk membaca data, memanggil `model-service`, menghitung skor urgensi, dan mengekspos metrik (FastAPI + `prometheus-client`).
3. **`model-service`**: Layanan inferensi *self-hosted* menggunakan model LightGBM terdaftar dari MLflow (FastAPI + LightGBM).
4. **`postgres`**: Penyimpanan data harian *hotspot* per provinsi dan backend penyimpanan MLflow (PostgreSQL).
5. **`mlflow`**: *Experiment tracking* dan *Model Registry* (MLflow Tracking Server).
6. **`monitoring`**: Pengumpulan dan visualisasi metrik latensi, *request*, *error*, serta utilisasi CPU/memori (Prometheus + Grafana).

## Struktur Repositori
```text
gambutsiaga/
├── app/            # Kode aplikasi (frontend, backend-api, model-service)
├── model/          # Kode feature engineering, training, dan evaluasi LightGBM
├── docker/         # Dockerfile multi-stage non-root & docker-compose.yml
├── k8s/            # Manifest Kubernetes (Deployment, Service, ConfigMap, Secret, HPA)
├── mlops/          # Konfigurasi MLflow & monitoring (Prometheus, Grafana)
├── experiments/    # Skrip load test & pencatatan metrik cgroup/CPU/OOM
├── docs/           # Diagram arsitektur, dokumentasi deployment, dan laporan akhir
├── LICENSE         # Lisensi MIT
└── Makefile        # Otomasi build, push ke GHCR, deploy ke Kubernetes, dan testing