"""Tests de la détection de dérive (PSI)."""
import numpy as np
import pandas as pd
from generate_data import generate

from src.data.preprocess import clean
from src.features.build_features import add_derived_features
from src.monitoring.drift import column_drift, dataset_drift, psi_categorical, psi_numeric


def test_psi_proche_de_zero_si_rien_ne_change():
    rng = np.random.default_rng(0)
    assert psi_numeric(pd.Series(rng.normal(size=5000)), pd.Series(rng.normal(size=5000))) < 0.02


def test_psi_eleve_si_la_distribution_bouge():
    rng = np.random.default_rng(0)
    assert psi_numeric(pd.Series(rng.normal(size=5000)), pd.Series(rng.normal(1, 1, size=5000))) > 0.2


def test_psi_categoriel():
    a = pd.Series(["oui"] * 50 + ["non"] * 50)
    assert psi_categorical(a, pd.Series(["oui"] * 90 + ["non"] * 10)) > 0.2


def test_annee_seche_detectee():
    ref = add_derived_features(clean(generate(2000, seed=1, inject_defects=False)))
    cur = add_derived_features(clean(generate(1500, seed=7, secheresse=True, inject_defects=False)))
    d = column_drift(ref, cur, ["pluie_mm", "ecart_pluie_pct", "retard_semis_jours", "superficie_ha"],
                     ["region"], psi_threshold=0.2)
    assert dataset_drift(d, 0.25)["dataset_drift"]


def test_annee_normale_stable():
    ref = add_derived_features(clean(generate(2000, seed=1, inject_defects=False)))
    cur = add_derived_features(clean(generate(1500, seed=11, inject_defects=False)))
    d = column_drift(ref, cur, ["pluie_mm", "ecart_pluie_pct", "retard_semis_jours"], ["region"], 0.2)
    assert not dataset_drift(d, 0.25)["dataset_drift"]
