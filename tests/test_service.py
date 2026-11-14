"""Tests de la logique de l'API, sans serveur web."""
import numpy as np
import pytest
from pydantic import ValidationError

from api import service
from api.schemas import EXEMPLE, Parcelle


def test_le_schema_accepte_l_exemple():
    Parcelle(**EXEMPLE)


@pytest.mark.parametrize("champ, valeur", [("region", "Bamako-ville"), ("niveau_ravageurs", 5),
                                           ("superficie_ha", -1)])
def test_le_schema_refuse_les_valeurs_invalides(champ, valeur):
    with pytest.raises(ValidationError):
        Parcelle(**{**EXEMPLE, champ: valeur})


def test_contrat_de_sortie():
    class Faux:
        def predict_proba(self, df):
            return np.array([[0.2, 0.8]] * len(df))

    out = service.predict(service.LoadedModel(Faux(), "test"), [EXEMPLE])[0]
    assert out["niveau_risque"] == "eleve" and out["rendement_faible"] is True
    assert "conseiller" in out["recommandation"]
