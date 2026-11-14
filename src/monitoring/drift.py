"""Détection de dérive (data drift) : PSI + test de Kolmogorov-Smirnov / Chi².

Implémentation transparente, utilisée en cours pour comprendre ce que font
les outils comme Evidently. Le rapport Evidently (evidently_report.py) donne
la même information sous forme de tableau de bord HTML.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from scipy import stats

EPS = 1e-6


def psi_numeric(reference: pd.Series, current: pd.Series, bins: int = 10) -> float:
    """Population Stability Index : < 0.1 stable ; 0.1–0.2 à surveiller ; > 0.2 changement important."""
    reference = reference.dropna().astype(float)
    current = current.dropna().astype(float)
    # 10 tranches = déciles de la référence
    q = np.linspace(0, 1, bins + 1)
    edges = np.unique(np.quantile(reference, q))
    if len(edges) < 3:                     # variable presque constante
        edges = np.array([reference.min() - EPS, reference.median(), reference.max() + EPS])
    edges[0], edges[-1] = -np.inf, np.inf
    n_ref = np.histogram(reference, edges)[0]
    n_cur = np.histogram(current, edges)[0]
    p_ref = np.clip(n_ref / max(len(reference), 1), EPS, None)
    p_cur = np.clip(n_cur / max(len(current), 1), EPS, None)
    ecart = (p_cur - p_ref) * np.log(p_cur / p_ref)
    return float(ecart.sum())


def psi_categorical(reference: pd.Series, current: pd.Series) -> float:
    cats = sorted(set(reference.dropna()) | set(current.dropna()))
    p_ref = reference.value_counts(normalize=True).reindex(cats, fill_value=0).to_numpy()
    p_cur = current.value_counts(normalize=True).reindex(cats, fill_value=0).to_numpy()
    p_ref, p_cur = np.clip(p_ref, EPS, None), np.clip(p_cur, EPS, None)
    return float(np.sum((p_cur - p_ref) * np.log(p_cur / p_ref)))


@dataclass
class ColumnDrift:
    column: str
    kind: str
    psi: float
    p_value: float
    drift_detected: bool


def column_drift(reference: pd.DataFrame, current: pd.DataFrame, numeric: list[str],
                 categorical: list[str], psi_threshold: float = 0.2) -> list[ColumnDrift]:
    out: list[ColumnDrift] = []
    for col in numeric:
        if col not in reference or col not in current:
            continue
        psi = psi_numeric(reference[col], current[col])
        p = stats.ks_2samp(reference[col].dropna(), current[col].dropna()).pvalue
        out.append(ColumnDrift(col, "numeric", round(psi, 4), float(p), psi > psi_threshold))
    for col in categorical:
        if col not in reference or col not in current:
            continue
        psi = psi_categorical(reference[col], current[col])
        cats = sorted(set(reference[col].dropna()) | set(current[col].dropna()))
        table = np.vstack([
            reference[col].value_counts().reindex(cats, fill_value=0).to_numpy(),
            current[col].value_counts().reindex(cats, fill_value=0).to_numpy(),
        ])
        p = stats.chi2_contingency(table + 1)[1]
        out.append(ColumnDrift(col, "categorical", round(psi, 4), float(p), psi > psi_threshold))
    return out


def dataset_drift(drifts: list[ColumnDrift], share_threshold: float = 0.3) -> dict:
    n_drift = sum(d.drift_detected for d in drifts)
    share = n_drift / max(len(drifts), 1)
    return {
        "n_columns": len(drifts),
        "n_drifted": n_drift,
        "share_drifted": round(share, 3),
        "dataset_drift": share >= share_threshold,
        "columns": [asdict(d) for d in drifts],
    }
