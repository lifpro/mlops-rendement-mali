"""Préparation des variables (features) DANS le pipeline du modèle.

Idée clé : tout ce qui transforme les données voyage AVEC le modèle dans un seul
fichier (model.joblib). L'API envoie des données brutes et obtient exactement les
mêmes transformations qu'à l'entraînement.
"""
from __future__ import annotations

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder

# Pluie "normale" d'une saison par région (mm) – mêmes valeurs que le générateur
PLUIE_NORMALE = {"sikasso": 1100, "koulikoro": 850, "kayes": 700, "segou": 600, "mopti": 450}
NUMERIQUES_BRUTES = ["superficie_ha", "pluie_mm", "engrais_kg_ha", "retard_semis_jours",
                     "nb_sarclages", "niveau_ravageurs"]


def add_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute `ecart_pluie_pct` : la pluie compare-t-elle bien à la normale de la région ?

    600 mm à Mopti, c'est une bonne année ; 600 mm à Sikasso, c'est une année très sèche.
    """
    out = df.copy()
    for col in NUMERIQUES_BRUTES:            # une valeur null de l'API devient NaN
        if col in out:
            out[col] = pd.to_numeric(out[col], errors="coerce").astype(float)
    normale = out["region"].map(PLUIE_NORMALE)
    out["ecart_pluie_pct"] = (out["pluie_mm"] - normale) / normale * 100
    return out


def build_preprocessor(numeric: list[str], categorical: list[str]) -> Pipeline:
    colonnes = ColumnTransformer([
        # nombres : on remplace les trous par la médiane (apprise sur le train)
        ("nombres", SimpleImputer(strategy="median"), numeric),
        # textes : une colonne 0/1 par valeur ("one-hot") ; valeur inconnue => tout à 0
        ("categories", Pipeline([
            ("trous", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]), categorical),
    ], remainder="drop", verbose_feature_names_out=False)
    return Pipeline([
        ("features_calculees", FunctionTransformer(add_derived_features, validate=False)),
        ("colonnes", colonnes),
    ])
