"""Étape 4 – Entraînement d'un modèle (forêt aléatoire) avec suivi MLflow.

Commande (étape DVC `train`) :  python -m src.training.train

On entraîne aussi un "modèle naïf" (il répond toujours la même chose) : c'est la
référence minimale à battre. Si notre modèle ne fait pas mieux, il ne sert à rien.
"""
from __future__ import annotations

import json
import logging

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import Pipeline

from src.config import PROJECT_ROOT, load_params
from src.evaluation.metrics import compute_metrics
from src.features.build_features import build_preprocessor
from src.training import tracking

logger = logging.getLogger(__name__)


def load_split(name: str, params: dict) -> tuple[pd.DataFrame, pd.Series]:
    """Charge train ou test et sépare X (questions) et y (réponse à prédire)."""
    p = params["data"]
    df = pd.read_csv(PROJECT_ROOT / p["processed_dir"] / f"{name}.csv")
    y = df[p["target"]]
    X = df.drop(columns=[p["target"], p["id_column"], *p["drop_columns"]], errors="ignore")
    return X, y


def build_model(params: dict, estimator=None) -> Pipeline:
    f = params["features"]
    estimator = estimator or RandomForestClassifier(**params["train"]["random_forest"])
    return Pipeline([("preparation", build_preprocessor(f["numeric"], f["categorical"])),
                     ("modele", estimator)])


def train(params: dict | None = None) -> dict:
    params = params or load_params()
    t = params["train"]
    threshold = params["evaluate"]["decision_threshold"]
    X_train, y_train = load_split("train", params)
    tracking.setup(t["experiment_name"])

    # 1) Référence naïve : prédit toujours la classe la plus fréquente
    with tracking.start_run("modele-naif", tags={"type": "reference"}):
        naive = build_model(params, DummyClassifier(strategy="most_frequent"))
        naive_auc = cross_val_score(naive, X_train, y_train, cv=5, scoring="roc_auc").mean()
        tracking.log_params({"modele": "naif"})
        tracking.log_metrics({"cv_roc_auc": round(naive_auc, 4)})

    # 2) Forêt aléatoire, évaluée par validation croisée (5 découpages du train)
    model = build_model(params)
    with tracking.start_run("random-forest", tags={"type": "candidat"}):
        scores = cross_val_score(model, X_train, y_train, cv=5, scoring="roc_auc")
        model.fit(X_train, y_train)
        train_metrics = compute_metrics(y_train, model.predict_proba(X_train)[:, 1], threshold)
        tracking.log_params({"modele": "random_forest", **t["random_forest"], "n_train": len(X_train)})
        tracking.log_metrics({"cv_roc_auc": round(scores.mean(), 4), "cv_roc_auc_std": round(scores.std(), 4),
                              **{f"train_{k}": v for k, v in train_metrics.items()}})
        info = tracking.log_model(model, X_train, registered_model_name=t["registered_model_name"])
    if info is not None:
        tracking.set_alias(t["registered_model_name"], "challenger", info)

    out = PROJECT_ROOT / t["model_output"]
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, out)

    summary = {"modele_naif_cv_roc_auc": round(float(naive_auc), 4),
               "random_forest_cv_roc_auc": round(float(scores.mean()), 4),
               "random_forest_cv_roc_auc_ecart_type": round(float(scores.std()), 4)}
    (PROJECT_ROOT / "reports").mkdir(exist_ok=True)
    (PROJECT_ROOT / "reports" / "train_metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    print(json.dumps(train(), indent=2))
