"""Métriques de classification binaire."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_metrics(y_true, proba, threshold: float = 0.5) -> dict[str, float]:
    y_pred = (np.asarray(proba) >= threshold).astype(int)
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, proba)), 4),
        "pr_auc": round(float(average_precision_score(y_true, proba)), 4),
    }


def quality_gate(metrics: dict, thresholds: dict) -> list[str]:
    """Retourne la liste des seuils non respectés (vide = modèle accepté)."""
    return [f"{k}={metrics.get(k, 0):.3f} < {v}" for k, v in thresholds.items()
            if metrics.get(k, 0.0) < v]
