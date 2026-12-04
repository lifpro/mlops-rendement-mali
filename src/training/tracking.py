"""Petite couche autour de MLflow (suivi des expériences).

Si MLflow n'est pas installé (ex. exécution minimale des tests), le code
d'entraînement continue de fonctionner : le tracking est simplement désactivé
avec un avertissement. En formation, MLflow est installé via requirements.txt.
"""
from __future__ import annotations

import logging
import os
from contextlib import contextmanager

logger = logging.getLogger(__name__)

try:  # pragma: no cover - dépend de l'environnement
    import mlflow
    import mlflow.sklearn
    from mlflow.models import infer_signature
    MLFLOW_AVAILABLE = True
except ImportError:  # pragma: no cover
    mlflow = None
    infer_signature = None
    MLFLOW_AVAILABLE = False


def tracking_enabled() -> bool:
    return MLFLOW_AVAILABLE and os.environ.get("MLFLOW_DISABLE", "0") != "1"


def setup(experiment_name: str) -> None:
    if not tracking_enabled():
        logger.warning("MLflow indisponible ou désactivé : tracking ignoré.")
        return
    uri = os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment(experiment_name)
    logger.info("MLflow tracking URI = %s ; expérience = %s", uri, experiment_name)


@contextmanager
def start_run(run_name: str, tags: dict | None = None):
    if not tracking_enabled():
        yield None
        return
    with mlflow.start_run(run_name=run_name, tags=tags or {}) as run:
        yield run


def log_params(params: dict) -> None:
    if tracking_enabled():
        mlflow.log_params(params)


def log_metrics(metrics: dict) -> None:
    if tracking_enabled():
        mlflow.log_metrics(metrics)


def log_artifact(path: str) -> None:
    if tracking_enabled():
        mlflow.log_artifact(path)


def log_model(model, X_example, registered_model_name: str | None = None):
    """Journalise le pipeline sklearn complet avec signature et exemple d'entrée."""
    if not tracking_enabled():
        return None
    y_example = model.predict_proba(X_example)[:, 1]
    signature = infer_signature(X_example, y_example)
    # skops (format par défaut de MLflow 3) refuse le pipeline : il contient
    # notre fonction de features et les arbres sklearn. cloudpickle les enregistre.
    return mlflow.sklearn.log_model(
        sk_model=model,
        name="model",
        signature=signature,
        input_example=X_example.head(3),
        registered_model_name=registered_model_name,
        serialization_format="cloudpickle",
    )


def set_alias(model_name: str, alias: str, model_info) -> None:
    """Pose un alias (ex. @challenger) sur la version qui vient d'être enregistrée."""
    if not tracking_enabled():
        return
    client = mlflow.MlflowClient()
    version = getattr(model_info, "registered_model_version", None)
    if version is None:
        version = max(int(v.version) for v in client.search_model_versions(f"name='{model_name}'"))
    client.set_registered_model_alias(model_name, alias, str(version))
    logger.info("Registre : %s v%s -> @%s", model_name, version, alias)
