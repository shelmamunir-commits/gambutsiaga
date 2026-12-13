# Kubernetes dan Resource Management

## Setup cluster
    make cluster     # nyalakan minikube dan metrics-server
    make images      # build image, lalu load ke minikube
    make deploy
    kubectl -n gambutsiaga get pods,hpa

Kalau tidak ada `make`, jalankan saja isi Makefile satu per satu.

## Buka dashboard
    kubectl -n gambutsiaga port-forward svc/frontend 8501:8501

## Coba self-healing
    kubectl -n gambutsiaga get pods -w                     # terminal 1
    kubectl -n gambutsiaga delete pod -l app=model-service # terminal 2

Di terminal 1 akan terlihat pod lama dihapus dan Kubernetes membuat pod baru.

## Menjalankan eksperimen
    python experiments/run.py 1    # under-provisioned
    python experiments/run.py 2    # berbasis profiling, pakai HPA
    python experiments/run.py 3 --rate 50 --runs 1

Hasilnya tersimpan di `experiments/results/`. Nilai `--rate` harus sama di kedua skenario
supaya adil untuk dibandingkan. Coba dulu dengan `--runs 1`, lalu naikkan `--rate` sampai
skenario 1 mulai kena throttling. Kalau kolom `dropped` lebih dari 0, artinya target RPS
tidak tercapai, jadi jangan lupa dicatat.

## Analisis CFS
Data yang dipakai dari file hasil: `cpu.max` (kuota dan periode), `cpu.weight`,
`nr_periods`, `nr_throttled`, dan `throttled_usec`.

Rasio throttling = nr_throttled / nr_periods

Angka ini kemudian dibandingkan dengan latensi p95 dan p99 di `summary.csv`.

## Keterbatasan
- Data cgroup dari pod yang sudah terhapus tidak ikut dihitung.
- k6 jalan di node yang sama, jadi ikut memakan CPU.
- `/health` belum mengecek apakah model sudah ter-load.
- Waktu dokumen ini ditulis, `model-service` belum memakai model LightGBM karena file
  `models/lgbm_hotspot_7d.joblib` belum ada di repo. Jadi yang diuji masih rumus cadangan.
