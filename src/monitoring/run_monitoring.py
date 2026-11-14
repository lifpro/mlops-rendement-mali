"""Étape 7 – Surveillance : la nouvelle campagne ressemble-t-elle aux données d'entraînement ?

    python -m src.monitoring.run_monitoring --nouvelles data/nouvelles/campagne_secheresse.csv

Sorties dans reports/monitoring/ : derive.json, graphiques, fichier REENTRAINER si nécessaire.
Code retour : 0 = situation stable, 2 = réentraînement conseillé (utilisable en CI ou cron).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from src.config import PROJECT_ROOT, load_params  # noqa: E402
from src.data.preprocess import clean  # noqa: E402
from src.evaluation.metrics import compute_metrics  # noqa: E402
from src.features.build_features import add_derived_features  # noqa: E402
from src.monitoring.drift import column_drift, dataset_drift  # noqa: E402


def plot_distribution(ref: pd.DataFrame, cur: pd.DataFrame, col: str, out_dir: Path) -> None:
    plt.figure(figsize=(6, 3.4))
    plt.hist(ref[col].dropna(), bins=30, alpha=0.55, density=True, label="campagne de référence", color="#16A34A")
    plt.hist(cur[col].dropna(), bins=30, alpha=0.55, density=True, label="nouvelle campagne", color="#D97706")
    plt.title(f"Distribution de {col}")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_dir / f"derive_{col}.png", dpi=140)
    plt.close()


def run(nouvelles: Path, params: dict | None = None) -> dict:
    params = params or load_params()
    p, f, m = params["data"], params["features"], params["monitoring"]
    reference = add_derived_features(pd.read_csv(PROJECT_ROOT / p["processed_dir"] / "train.csv"))
    courant = add_derived_features(clean(pd.read_csv(nouvelles)))

    derives = column_drift(reference, courant, f["numeric"], f["categorical"], m["psi_threshold"])
    resume = dataset_drift(derives, m["drift_share_threshold"])

    raisons = []
    if resume["dataset_drift"]:
        raisons.append(f"{resume['share_drifted']:.0%} des variables ont changé (seuil {m['drift_share_threshold']:.0%})")
    if p["target"] in courant.columns:      # les vraies récoltes sont connues (après la saison)
        model = joblib.load(PROJECT_ROOT / params["train"]["model_output"])
        X = courant.drop(columns=[p["target"], p["id_column"], *p["drop_columns"]], errors="ignore")
        perf = compute_metrics(courant[p["target"]], model.predict_proba(X)[:, 1],
                               params["evaluate"]["decision_threshold"])
        resume["performance_reelle"] = perf
        if perf["recall"] < m["min_recall"]:
            raisons.append(f"rappel réel {perf['recall']:.2f} < {m['min_recall']}")
    resume.update({"reentrainer": bool(raisons), "raisons": raisons, "fichier": str(nouvelles)})

    out_dir = PROJECT_ROOT / "reports" / "monitoring"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "derive.json").write_text(json.dumps(resume, indent=2, ensure_ascii=False), encoding="utf-8")
    for d in sorted(derives, key=lambda d: d.psi, reverse=True)[:3]:
        if d.kind == "numeric":
            plot_distribution(reference, courant, d.column, out_dir)
    drapeau = out_dir / "REENTRAINER"
    if raisons:
        drapeau.write_text("\n".join(raisons), encoding="utf-8")
    elif drapeau.exists():
        drapeau.unlink()
    return resume


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--nouvelles", type=Path, default=PROJECT_ROOT / "data/nouvelles/campagne_secheresse.csv")
    res = run(parser.parse_args().nouvelles)
    for c in res["columns"]:
        etat = "CHANGEMENT" if c["drift_detected"] else "stable"
        print(f"  {c['column']:<22} PSI={c['psi']:.3f}  {etat}")
    print(json.dumps({k: v for k, v in res.items() if k != "columns"}, indent=2, ensure_ascii=False))
    sys.exit(2 if res["reentrainer"] else 0)
