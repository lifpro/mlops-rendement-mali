"""Étape 2 – Validation : vérifier que les données respectent un "contrat".

Analogie DevOps : c'est l'équivalent d'un test de schéma sur une API ou d'un
linter sur un fichier de configuration. Si le contrat est violé, on arrête tout.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

REGIONS = {"sikasso", "koulikoro", "kayes", "segou", "mopti"}
CULTURES = {"coton", "mais", "sorgho", "mil", "riz"}
OUI_NON = {"oui", "non"}

# Contrat appliqué APRÈS nettoyage (les noms de régions sont alors normalisés)
SCHEMA: dict[str, dict] = {
    "parcelle_id": {},
    "region": {"allowed": REGIONS},
    "culture": {"allowed": CULTURES},
    "type_sol": {"allowed": {"sableux", "limoneux", "argileux"}},
    "superficie_ha": {"min": 0.05, "max": 100},
    "pluie_mm": {"min": 0, "max": 2500},
    "irrigation": {"allowed": OUI_NON},
    "semences_ameliorees": {"allowed": OUI_NON},
    "engrais_kg_ha": {"min": 0, "max": 600, "max_null_rate": 0.05},
    "retard_semis_jours": {"min": 0, "max": 120},
    "nb_sarclages": {"min": 0, "max": 6},
    "niveau_ravageurs": {"min": 0, "max": 3},
    "conseil_agricole": {"allowed": OUI_NON},
    "membre_cooperative": {"allowed": OUI_NON},
}
TARGET = {"rendement_faible": {"allowed": {0, 1}}}


@dataclass
class ValidationReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return not self.errors

    def raise_if_invalid(self) -> None:
        if self.errors:
            raise ValueError("Données invalides :\n- " + "\n- ".join(self.errors))


def validate(df: pd.DataFrame, require_target: bool = True) -> ValidationReport:
    report = ValidationReport()
    schema = {**SCHEMA, **(TARGET if require_target else {})}
    for col, rules in schema.items():
        if col not in df.columns:
            report.errors.append(f"colonne manquante : {col}")
            continue
        values = df[col]
        null_rate = values.isna().mean()
        if null_rate > rules.get("max_null_rate", 0.0):
            report.errors.append(f"{col} : {null_rate:.1%} de valeurs manquantes")
        elif null_rate > 0:
            report.warnings.append(f"{col} : {null_rate:.1%} de valeurs manquantes (toléré)")
        present = values.dropna()
        if "allowed" in rules:
            inconnues = set(present.unique()) - rules["allowed"]
            if inconnues:
                report.errors.append(f"{col} : valeurs inattendues {sorted(map(str, inconnues))}")
        if "min" in rules and (pd.to_numeric(present) < rules["min"]).any():
            report.errors.append(f"{col} : valeurs < {rules['min']}")
        if "max" in rules and (pd.to_numeric(present) > rules["max"]).any():
            report.errors.append(f"{col} : valeurs > {rules['max']}")
    if "parcelle_id" in df.columns and df["parcelle_id"].duplicated().any():
        report.warnings.append(f"{int(df['parcelle_id'].duplicated().sum())} parcelles en double")
    return report
