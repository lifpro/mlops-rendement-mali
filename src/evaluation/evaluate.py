"""Étape 5 – Examen final sur le jeu de TEST + quality gate (barrière de qualité).

Commande (étape DVC `evaluate`) :  python -m src.evaluation.evaluate
Code retour 1 si le modèle est en dessous des seuils : la CI s'arrête (comme un test qui échoue).
"""
from __future__ import annotations

import json
import sys

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.inspection import permutation_importance  # noqa: E402
from sklearn.metrics import ConfusionMatrixDisplay  # noqa: E402

from src.config import PROJECT_ROOT, load_params  # noqa: E402
from src.evaluation.metrics import compute_metrics, quality_gate  # noqa: E402
from src.training.train import load_split  # noqa: E402


def evaluate(params: dict | None = None) -> dict:
    params = params or load_params()
    model = joblib.load(PROJECT_ROOT / params["train"]["model_output"])
    X_test, y_test = load_split("test", params)
    threshold = params["evaluate"]["decision_threshold"]
    proba = model.predict_proba(X_test)[:, 1]
    metrics = compute_metrics(y_test, proba, threshold)
    failures = quality_gate(metrics, params["evaluate"]["quality_gate"])

    fig_dir = PROJECT_ROOT / "reports" / "figures"
    fig_dir.mkdir(parents=True, exist_ok=True)
    ConfusionMatrixDisplay.from_predictions(
        y_test, (proba >= threshold).astype(int), display_labels=["rendement correct", "rendement faible"],
        cmap="Greens", colorbar=False)
    plt.xlabel("Prédiction du modèle")
    plt.ylabel("Réalité")
    plt.title("Matrice de confusion – parcelles de test")
    plt.savefig(fig_dir / "matrice_confusion.png", dpi=150, bbox_inches="tight")
    plt.close()

    # Quelles informations comptent le plus pour le modèle ? (importance par permutation)
    imp = permutation_importance(model, X_test, y_test, scoring="roc_auc", n_repeats=5, random_state=0)
    importances = pd.Series(imp.importances_mean, index=X_test.columns).sort_values()
    importances.plot.barh(color="#16A34A", figsize=(6.5, 4.2))
    plt.title("Ce qui influence le plus la prédiction")
    plt.xlabel("perte de ROC-AUC si on mélange la variable")
    plt.tight_layout()
    plt.savefig(fig_dir / "importance_variables.png", dpi=150)
    plt.close()

    result = {"metriques_test": metrics, "quality_gate_ok": not failures, "echecs": failures,
              "importance_variables": {k: round(float(v), 4) for k, v in importances.sort_values(ascending=False).items()}}
    (PROJECT_ROOT / "reports" / "evaluation.json").write_text(json.dumps(result, indent=2, ensure_ascii=False),
                                                              encoding="utf-8")
    return result


if __name__ == "__main__":
    res = evaluate()
    print(json.dumps(res, indent=2, ensure_ascii=False))
    if not res["quality_gate_ok"]:
        print("QUALITY GATE ÉCHOUÉ :", res["echecs"], file=sys.stderr)
        sys.exit(1)
