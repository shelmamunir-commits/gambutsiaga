"""Jalankan satu skenario: python experiments/run.py 1|2 [--rate 50] [--runs 3]"""
import argparse
import csv
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NS = "gambutsiaga"


def k(*args, check=True, stdin=None):
    p = subprocess.run(["kubectl", "-n", NS, *args], capture_output=True, text=True, input=stdin)
    if check and p.returncode != 0:
        raise SystemExit(f"kubectl {' '.join(args)} gagal:\n{p.stderr}")
    return p.stdout


def pods():
    items = json.loads(k("get", "pods", "-l", "app=model-service", "-o", "json"))["items"]
    return [p for p in items if not p["metadata"].get("deletionTimestamp")]


def cgroup():
    """Baca cpu.max, cpu.weight, memory.max, cpu.stat langsung dari tiap pod (cgroup v2)."""
    result = {}
    for p in pods():
        name = p["metadata"]["name"]
        raw = k("exec", name, "--", "sh", "-c",
                "cd /sys/fs/cgroup; for f in cpu.max cpu.weight memory.max memory.peak; do "
                "echo $f $(cat $f 2>/dev/null); done; cat cpu.stat", check=False)
        result[name] = dict(line.split(" ", 1) for line in raw.splitlines() if " " in line)
    return result


def prepare(scenario):
    k("delete", "hpa", "model-service-hpa", "backend-api-hpa", "--ignore-not-found")
    k("patch", "deployment", "model-service", "--patch-file",
      str(ROOT / f"k8s/scenarios/skenario{scenario}.yaml"))


def reset(scenario):
    """Setiap ulangan mulai dari 1 pod baru, penghitung cgroup nol."""
    k("delete", "hpa", "model-service-hpa", "backend-api-hpa", "--ignore-not-found")
    k("scale", "deployment/model-service", "deployment/backend-api", "--replicas=1")
    k("rollout", "restart", "deployment/model-service")
    k("rollout", "status", "deployment/model-service", "--timeout=300s")
    if scenario == "2":
        k("apply", "-f", str(ROOT / "k8s/hpa.yaml"))
    time.sleep(60)  # beri waktu metrics-server dan terminasi pod lama


def load(rate):
    script = k("create", "configmap", "k6-script",
               f"--from-file={ROOT / 'experiments/loadtest.js'}", "--dry-run=client", "-o", "yaml")
    k("apply", "-f", "-", stdin=script)
    k("delete", "job", "k6", "--ignore-not-found", "--wait=true")
    job = {
        "apiVersion": "batch/v1", "kind": "Job", "metadata": {"name": "k6"},
        "spec": {"backoffLimit": 0, "template": {"spec": {
            "restartPolicy": "Never",
            "containers": [{
                "name": "k6", "image": "grafana/k6:0.55.0",
                "args": ["run", "--quiet", "/scripts/loadtest.js"],
                "env": [{"name": "RATE", "value": str(rate)}],
                "volumeMounts": [{"name": "s", "mountPath": "/scripts"}],
            }],
            "volumes": [{"name": "s", "configMap": {"name": "k6-script"}}],
        }}},
    }
    k("apply", "-f", "-", stdin=json.dumps(job))
    max_replicas, tops, start, scale_s = 1, [], time.time(), None
    while True:
        status = json.loads(k("get", "job", "k6", "-o", "json")).get("status", {})
        ready = sum(any(c["type"] == "Ready" and c["status"] == "True"
                        for c in p["status"].get("conditions", [])) for p in pods())
        if ready > 1 and scale_s is None:
            scale_s = round(time.time() - start)
        max_replicas = max(max_replicas, ready)
        tops.append(k("top", "pods", "-l", "app=model-service", "--no-headers", check=False))
        if status.get("succeeded") or status.get("failed"):
            break
        time.sleep(10)
    logs = k("logs", "job/k6")
    lines = [x for x in logs.splitlines() if x.startswith("RESULT ")]
    if not lines:
        raise SystemExit("k6 tidak menghasilkan ringkasan:\n" + logs)
    return json.loads(lines[-1][7:]), max_replicas, scale_s, "".join(tops)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scenario", choices=["1", "2", "3"])
    ap.add_argument("--rate", type=int, default=50, help="request per detik pada puncak")
    ap.add_argument("--runs", type=int, default=3)
    a = ap.parse_args()
    out = ROOT / "experiments/results"
    out.mkdir(exist_ok=True)
    prepare(a.scenario)
    for run in range(1, a.runs + 1):
        reset(a.scenario)
        before = cgroup()
        res, replicas, scale_s, tops = load(a.rate)
        after = cgroup()
        periods = throttled = usec = 0
        for name, stat in after.items():
            old = before.get(name, {})  # pod baru dari HPA mulai dari nol
            periods += int(stat.get("nr_periods", 0)) - int(old.get("nr_periods", 0))
            throttled += int(stat.get("nr_throttled", 0)) - int(old.get("nr_throttled", 0))
            usec += int(stat.get("throttled_usec", 0)) - int(old.get("throttled_usec", 0))
        statuses = [c for p in pods() for c in p["status"].get("containerStatuses", [])]
        row = {
            "skenario": a.scenario, "ulangan": run, "rate": a.rate, **res,
            "throttled_ratio": round(throttled / periods, 4) if periods else "",
            "throttled_seconds": round(usec / 1e6, 2),
            "max_replicas": replicas, "detik_sampai_replika_ke2": scale_s or "",
            "restarts": sum(c["restartCount"] for c in statuses),
            "oom_killed": sum(c.get("lastState", {}).get("terminated", {}).get("reason") == "OOMKilled"
                              for c in statuses),
        }
        stamp = time.strftime("%Y%m%d-%H%M%S")
        (out / f"s{a.scenario}-{stamp}.txt").write_text(
            json.dumps({"cgroup_before": before, "cgroup_after": after}, indent=2)
            + "\n\n# kubectl top (tiap 10 detik)\n" + tops, encoding="utf-8")
        summary = out / "summary.csv"
        new = not summary.exists()
        with summary.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(row))
            if new:
                w.writeheader()
            w.writerow(row)
        print(row)
    if a.scenario == "2":
        k("apply", "-f", str(ROOT / "k8s/hpa.yaml"))


if __name__ == "__main__":
    main()
