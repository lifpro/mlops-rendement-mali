"""Étape 1 – Ingestion : lire les données brutes."""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


def load_raw(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"{path} introuvable. Lancez `make data` ou `dvc pull`.")
    df = pd.read_csv(path)
    logger.info("Ingestion : %d lignes, %d colonnes depuis %s", len(df), df.shape[1], path)
    return df
