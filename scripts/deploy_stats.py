#!/usr/bin/env python3
"""Resume las métricas reales de los últimos N despliegues.

Lee los artefactos `deploy-metrics-*` que sube deploy.yml y calcula
mediana, p90, máximo y % de despliegues dentro de la meta (< 10 min).

Uso:  python scripts/deploy_stats.py --repo TU_USUARIO/deploy-pipeline --last 20
Requiere: gh CLI autenticado.
"""

import argparse
import json
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

GOAL_SECONDS = 600


def gh(*args: str) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def fmt(seconds: float) -> str:
    seconds = round(seconds)
    return f"{seconds // 60}m {seconds % 60:02d}s"


def percentile(values: list[float], p: float) -> float:
    values = sorted(values)
    k = (len(values) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (k - lo)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--last", type=int, default=20)
    args = ap.parse_args()

    runs = json.loads(
        gh(
            "run",
            "list",
            "-R",
            args.repo,
            "--workflow",
            "deploy.yml",
            "--limit",
            str(args.last),
            "--json",
            "databaseId,conclusion,headSha",
        )
    )
    if not runs:
        print("No hay ejecuciones de deploy.yml todavía.")
        return 1

    metrics = []
    with tempfile.TemporaryDirectory() as tmp:
        for run in runs:
            dest = Path(tmp) / str(run["databaseId"])
            try:
                gh(
                    "run",
                    "download",
                    str(run["databaseId"]),
                    "-R",
                    args.repo,
                    "-D",
                    str(dest),
                    "-p",
                    "deploy-metrics-*",
                )
            except subprocess.CalledProcessError:
                continue  # run sin artefacto (p. ej. falló antes de medir)
            for f in dest.rglob("deploy-metrics.json"):
                metrics.append(json.loads(f.read_text()))

    ok = [m for m in metrics if m["status"] == "success"]
    total = len(runs)
    print(f"Ejecuciones analizadas: {total}  |  exitosas con métrica: {len(ok)}")
    if not ok:
        return 1

    c2p = [m["commit_to_prod_seconds"] for m in ok]
    pipe = [m["pipeline_seconds"] for m in ok]
    within = sum(1 for s in c2p if s <= GOAL_SECONDS)

    print(
        f"Commit → producción   mediana {fmt(statistics.median(c2p))}  "
        f"p90 {fmt(percentile(c2p, 0.9))}  máx {fmt(max(c2p))}"
    )
    print(
        f"Pipeline → producción mediana {fmt(statistics.median(pipe))}  "
        f"p90 {fmt(percentile(pipe, 0.9))}  máx {fmt(max(pipe))}"
    )
    print(f"Dentro de la meta (< 10 min): {within}/{len(ok)} ({100 * within / len(ok):.0f}%)")
    print(f"Tasa de éxito del pipeline: {len(ok)}/{total} ({100 * len(ok) / total:.0f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
