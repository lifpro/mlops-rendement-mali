"""Tests du modèle : il apprend, il est robuste, il se comporte de façon logique."""
import joblib
import numpy as np
import pandas as pd
import pytest
from conftest import xy
from sklearn.model_selection import train_test_split

from api.schemas import EXEMPLE
from src.config import PROJECT_ROOT
from src.data.preprocess import clean
from src.evaluation.metrics import compute_metrics, quality_gate
from src.features.build_features import add_derived_features
from src.training.train import build_model


def test_ecart_pluie(raw_df):
    df = add_derived_features(clean(raw_df).head(50))
    assert np.isfinite(df["ecart_pluie_pct"]).all()


def test_le_modele_bat_le_hasard(raw_df, params):
    X, y = xy(clean(raw_df), params)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
    model = build_model(params).fit(X_tr, y_tr)
    assert compute_metrics(y_te, model.predict_proba(X_te)[:, 1])["roc_auc"] > 0.80


def test_la_colonne_rendement_n_est_pas_utilisee(params):
    """Le rendement réel n'est connu qu'après la récolte : l'utiliser serait tricher (fuite)."""
    assert "rendement_kg_ha" in params["data"]["drop_columns"]
    assert "rendement_kg_ha" not in params["features"]["numeric"]


def test_robuste_aux_trous_et_valeurs_inconnues(raw_df, params):
    X, y = xy(clean(raw_df), params)
    model = build_model(params).fit(X, y)
    sample = X.head(2).copy()
    sample.loc[sample.index[0], "engrais_kg_ha"] = np.nan
    sample.loc[sample.index[1], "type_sol"] = "rocailleux"      # valeur jamais vue
    p = model.predict_proba(sample)[:, 1]
    assert ((p >= 0) & (p <= 1)).all()


def test_quality_gate():
    assert quality_gate({"roc_auc": 0.9, "recall": 0.8}, {"roc_auc": 0.8, "recall": 0.7}) == []
    assert quality_gate({"roc_auc": 0.7}, {"roc_auc": 0.8})


@pytest.mark.skipif(not (PROJECT_ROOT / "models/model.joblib").exists(), reason="lancer `make train` d'abord")
def test_comportement_logique_du_modele():
    """Plus de ravageurs et moins de pluie => risque plus élevé (test de bon sens)."""
    model = joblib.load(PROJECT_ROOT / "models/model.joblib")
    base = pd.DataFrame([EXEMPLE, EXEMPLE]).drop(columns=["parcelle_id"])
    base.loc[0, ["niveau_ravageurs", "pluie_mm"]] = [0, 650]
    base.loc[1, ["niveau_ravageurs", "pluie_mm"]] = [3, 350]
    p = model.predict_proba(base)[:, 1]
    assert p[1] > p[0]
