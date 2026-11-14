"""Logique de prédiction, indépendante de FastAPI (donc testable seule).

Chargement du modèle :
1. MODEL_URI (ex. models:/modele-rendement@champion) depuis le registre MLflow ;
2. sinon MODEL_PATH (ex. models/model.joblib) : fichier local.
"""
from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass
from pathlib import Path

import joblib
import pandas as pd

logger = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[1]

RECOMMANDATIONS = {
    "eleve": "Visite prioritaire du conseiller agricole (intrants, traitement, calendrier).",
    "moyen": "Suivi à distance : appel ou SMS du conseiller dans les 15 jours.",
    "faible": "Pas d'action particulière.",
}


@dataclass
class LoadedModel:
    model: object
    version: str


def load_model() -> LoadedModel:
    uri = os.environ.get("MODEL_URI")
    if uri:
        import mlflow

        if os.environ.get("MLFLOW_TRACKING_URI"):
            mlflow.set_tracking_uri(os.environ["MLFLOW_TRACKING_URI"])
        model = mlflow.sklearn.load_model(uri)
        version = uri
        try:
            name, alias = uri.removeprefix("models:/").split("@")
            mv = mlflow.MlflowClient().get_model_version_by_alias(name, alias)
            version = f"{name}:v{mv.version}@{alias}"
        except Exception:  # noqa: BLE001 - la version est seulement informative
            pass
        logger.info("Modèle chargé depuis MLflow : %s", version)
        return LoadedModel(model, version)
    path = Path(os.environ.get("MODEL_PATH", PROJECT_ROOT / "models" / "model.joblib"))
    logger.info("Modèle chargé depuis le fichier %s", path)
    return LoadedModel(joblib.load(path), f"fichier:{path.name}")


def niveau_risque(p: float) -> str:
    return "eleve" if p >= 0.7 else "moyen" if p >= 0.4 else "faible"


def predict(loaded: LoadedModel, records: list[dict], threshold: float = 0.5) -> list[dict]:
    df = pd.DataFrame.from_records(records)
    ids = df.pop("parcelle_id") if "parcelle_id" in df else pd.Series([None] * len(df))
    proba = loaded.model.predict_proba(df)[:, 1]
    resultats = []
    for pid, p in zip(ids, proba, strict=True):
        niveau = niveau_risque(float(p))
        resultats.append({
            "parcelle_id": pid,
            "probabilite_rendement_faible": round(float(p), 4),
            "rendement_faible": bool(p >= threshold),
            "niveau_risque": niveau,
            "recommandation": RECOMMANDATIONS[niveau],
            "version_modele": loaded.version,
        })
    return resultats


def log_predictions(records: list[dict], predictions: list[dict]) -> None:
    """Journal des prédictions (une ligne JSON par parcelle) : sert au monitoring."""
    path = os.environ.get("PREDICTION_LOG")
    if not path:
        return
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y-%m-%dT%H:%M:%S")
    with open(path, "a", encoding="utf-8") as fh:
        for rec, pred in zip(records, predictions, strict=True):
            fh.write(json.dumps({"ts": ts, **rec, **pred}, ensure_ascii=False) + "\n")
