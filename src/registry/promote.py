"""Promotion dans le registre MLflow : @challenger devient @champion s'il est au moins aussi bon.

    python -m src.registry.promote           # compare puis promeut si meilleur
    python -m src.registry.promote --force   # promotion manuelle

Analogie DevOps : c'est un déploiement "blue/green" du modèle. L'API charge toujours
`models:/modele-rendement@champion` ; promouvoir = déplacer l'étiquette (alias).
Revenir en arrière = remettre l'alias sur l'ancienne version (@ancien-champion).
"""
from __future__ import annotations

import argparse
import logging
import os

import mlflow
from mlflow import MlflowClient

from src.config import load_params
from src.evaluation.metrics import compute_metrics, quality_gate
from src.training.train import load_split

logger = logging.getLogger(__name__)


def score(model_uri: str, params: dict) -> dict:
    model = mlflow.sklearn.load_model(model_uri)
    X_test, y_test = load_split("test", params)
    return compute_metrics(y_test, model.predict_proba(X_test)[:, 1], params["evaluate"]["decision_threshold"])


def promote(force: bool = False) -> bool:
    params = load_params()
    name = params["train"]["registered_model_name"]
    mlflow.set_tracking_uri(os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db"))
    client = MlflowClient()

    challenger = client.get_model_version_by_alias(name, "challenger")
    nouveau = score(f"models:/{name}@challenger", params)
    echecs = quality_gate(nouveau, params["evaluate"]["quality_gate"])
    if echecs and not force:
        logger.error("v%s refusée par le quality gate : %s", challenger.version, echecs)
        return False
    try:
        champion = client.get_model_version_by_alias(name, "champion")
        actuel = score(f"models:/{name}@champion", params)
    except Exception:  # aucun champion encore
        champion, actuel = None, {"roc_auc": -1.0}

    if force or nouveau["roc_auc"] >= actuel["roc_auc"]:
        client.set_registered_model_alias(name, "champion", challenger.version)
        if champion is not None and champion.version != challenger.version:
            client.set_registered_model_alias(name, "ancien-champion", champion.version)
        logger.info("v%s devient @champion (ROC-AUC %.3f contre %.3f)", challenger.version,
                    nouveau["roc_auc"], actuel["roc_auc"])
        return True
    logger.info("Champion conservé (ROC-AUC %.3f >= %.3f)", actuel["roc_auc"], nouveau["roc_auc"])
    return False


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    promote(parser.parse_args().force)
