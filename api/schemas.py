"""Contrat de l'API (Pydantic v2) : ce que l'API accepte et ce qu'elle renvoie."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

OuiNon = Literal["oui", "non"]

EXEMPLE = {
    "parcelle_id": "P-SEG-4200017",
    "region": "segou",
    "culture": "mil",
    "type_sol": "sableux",
    "superficie_ha": 2.5,
    "pluie_mm": 420,
    "irrigation": "non",
    "semences_ameliorees": "non",
    "engrais_kg_ha": 20,
    "retard_semis_jours": 25,
    "nb_sarclages": 1,
    "niveau_ravageurs": 2,
    "conseil_agricole": "non",
    "membre_cooperative": "non",
}


class Parcelle(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [EXEMPLE]})

    parcelle_id: str | None = Field(None, description="Identifiant (non utilisé par le modèle)")
    region: Literal["sikasso", "koulikoro", "kayes", "segou", "mopti"]
    culture: Literal["coton", "mais", "sorgho", "mil", "riz"]
    type_sol: Literal["sableux", "limoneux", "argileux"]
    superficie_ha: float = Field(..., gt=0, le=100, description="Surface en hectares")
    pluie_mm: float = Field(..., ge=0, le=2500, description="Pluie cumulée de la saison (mm)")
    irrigation: OuiNon
    semences_ameliorees: OuiNon
    engrais_kg_ha: float | None = Field(None, ge=0, le=600, description="Engrais (kg/ha), peut être vide")
    retard_semis_jours: int = Field(..., ge=0, le=120)
    nb_sarclages: int = Field(..., ge=0, le=6)
    niveau_ravageurs: int = Field(..., ge=0, le=3, description="0 = aucun … 3 = forte attaque")
    conseil_agricole: OuiNon
    membre_cooperative: OuiNon


class Prediction(BaseModel):
    parcelle_id: str | None
    probabilite_rendement_faible: float = Field(..., ge=0, le=1)
    rendement_faible: bool
    niveau_risque: Literal["faible", "moyen", "eleve"]
    recommandation: str
    version_modele: str


class Lot(BaseModel):
    parcelles: list[Parcelle] = Field(..., min_length=1, max_length=1000)


class LotPredictions(BaseModel):
    predictions: list[Prediction]


class Sante(BaseModel):
    statut: Literal["ok", "degrade"]
    modele_charge: bool
    version_modele: str
