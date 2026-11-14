"""Étape 3 – Nettoyage + séparation entraînement / test.

Commande (étape DVC `prepare`) :  python -m src.data.preprocess
Entrée  : data/raw/parcelles.csv
Sorties : data/processed/train.csv, data/processed/test.csv, reports/data_quality.json
"""
from __future__ import annotations

import json
import logging
import unicodedata

import pandas as pd
from sklearn.model_selection import train_test_split

from src.config import PROJECT_ROOT, load_params
from src.data.ingest import load_raw
from src.data.validate import validate

logger = logging.getLogger(__name__)
TEXT_COLUMNS = ["region", "culture", "type_sol", "irrigation", "semences_ameliorees",
                "conseil_agricole", "membre_cooperative"]


def normalise_texte(valeur):
    """'Ségou' -> 'segou', ' Coton ' -> 'coton' (minuscules, sans accents ni espaces)."""
    if not isinstance(valeur, str):
        return valeur
    sans_accents = unicodedata.normalize("NFKD", valeur).encode("ascii", "ignore").decode()
    return sans_accents.strip().lower()


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Corrections simples, ligne par ligne. Aucune statistique n'est calculée ici."""
    out = df.drop_duplicates(subset="parcelle_id", keep="first").copy()
    for col in TEXT_COLUMNS:
        if col in out:
            out[col] = out[col].map(normalise_texte)
    # NB : les engrais manquants ne sont PAS remplacés ici. Le remplacement (médiane)
    # est appris sur les données d'entraînement uniquement, dans le pipeline du modèle.
    logger.info("Nettoyage : %d -> %d lignes", len(df), len(out))
    return out.reset_index(drop=True)


def split(df: pd.DataFrame, target: str, test_size: float, random_state: int):
    """80 % pour apprendre, 20 % pour l'examen final (même proportion de parcelles en difficulté)."""
    return train_test_split(df, test_size=test_size, stratify=df[target], random_state=random_state)


def run(params: dict | None = None) -> dict:
    params = params or load_params()
    p = params["data"]
    raw = load_raw(PROJECT_ROOT / p["raw_path"])
    df = clean(raw)
    report = validate(df)
    for w in report.warnings:
        logger.warning(w)
    report.raise_if_invalid()

    train, test = split(df, p["target"], p["test_size"], p["random_state"])
    out_dir = PROJECT_ROOT / p["processed_dir"]
    out_dir.mkdir(parents=True, exist_ok=True)
    train.to_csv(out_dir / "train.csv", index=False)
    test.to_csv(out_dir / "test.csv", index=False)

    quality = {
        "lignes_brutes": len(raw),
        "lignes_propres": len(df),
        "doublons_supprimes": len(raw) - len(df),
        "avertissements": report.warnings,
        "taux_rendement_faible": round(float(df[p["target"]].mean()), 4),
        "taille_train": len(train),
        "taille_test": len(test),
    }
    (PROJECT_ROOT / "reports").mkdir(exist_ok=True)
    (PROJECT_ROOT / "reports" / "data_quality.json").write_text(
        json.dumps(quality, indent=2, ensure_ascii=False), encoding="utf-8")
    return quality


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    print(json.dumps(run(), indent=2, ensure_ascii=False))
