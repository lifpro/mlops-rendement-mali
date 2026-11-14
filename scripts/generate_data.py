"""Génère un jeu de données FICTIF de parcelles agricoles au Mali (licence CC BY 4.0).

Contexte simulé : un programme d'appui aux producteurs veut repérer, en milieu de
campagne, les parcelles qui risquent d'avoir un rendement faible, afin d'envoyer
en priorité les conseillers agricoles.

Les valeurs (pluviométrie, rendements, doses d'engrais) sont des ordres de grandeur
plausibles mais inventés : ce ne sont PAS des statistiques officielles.

Le générateur est déterministe (graine fixe) : tous les étudiants obtiennent les
mêmes données. Il introduit volontairement des défauts (doublons, valeurs
manquantes, accents/majuscules incohérents) pour le TP sur la qualité des données.

Usage :
    python scripts/generate_data.py                                   # campagne de référence
    python scripts/generate_data.py --secheresse --n 1500 --seed 7 \\
        --out data/nouvelles/campagne_secheresse.csv                   # année sèche
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

# Pluie "normale" d'une saison (mm) : ordres de grandeur, sud plus humide que le nord
PLUIE_NORMALE = {"sikasso": 1100, "koulikoro": 850, "kayes": 700, "segou": 600, "mopti": 450}
# Écriture "brute" des régions telle qu'elle arrive des fiches de terrain
REGION_BRUTE = {"sikasso": ["Sikasso", "sikasso"], "koulikoro": ["Koulikoro", "KOULIKORO"],
                "kayes": ["Kayes", "kayes"], "segou": ["Ségou", "Segou", "ségou"], "mopti": ["Mopti", "mopti"]}
# Cultures possibles par région
CULTURES = {"sikasso": ["coton", "mais", "sorgho", "mil"], "koulikoro": ["coton", "mais", "sorgho", "mil"],
            "kayes": ["mil", "sorgho", "mais"], "segou": ["riz", "mil", "coton", "sorgho"],
            "mopti": ["riz", "mil", "sorgho"]}
# Rendement potentiel (kg/ha) et objectif minimal attendu (kg/ha) : en dessous => rendement faible
POTENTIEL = {"coton": 1300, "mais": 2300, "sorgho": 1150, "mil": 1000, "riz": 4200}
OBJECTIF = {"coton": 1150, "mais": 2000, "sorgho": 1000, "mil": 880, "riz": 3800}


def generate(n: int = 6000, seed: int = 42, secheresse: bool = False,
             inject_defects: bool = True) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    regions = rng.choice(list(PLUIE_NORMALE), size=n, p=[0.28, 0.24, 0.14, 0.22, 0.12])
    culture = np.array([rng.choice(CULTURES[r]) for r in regions])
    sol = rng.choice(["sableux", "limoneux", "argileux"], size=n, p=[0.35, 0.40, 0.25])

    normale = np.array([PLUIE_NORMALE[r] for r in regions], dtype=float)
    pluie = normale * rng.normal(1.0, 0.18, size=n)
    if secheresse:
        pluie *= 0.75                      # année sèche : -25 % de pluie
    pluie = np.clip(pluie, 150, 1600).round(0)

    irrigation = np.where((culture == "riz") & (regions == "segou"), rng.random(n) < 0.85,
                          rng.random(n) < 0.05)
    superficie = np.clip(rng.lognormal(0.6, 0.6, size=n), 0.25, 15).round(2)
    semences = rng.random(n) < (0.45 if not secheresse else 0.40)
    conseil = rng.random(n) < 0.40
    cooperative = rng.random(n) < 0.55
    engrais = rng.normal(np.where(culture == "coton", 150, np.where(culture == "riz", 180, 60)), 35)
    engrais += 25 * cooperative            # les coopératives facilitent l'accès aux intrants
    if secheresse:
        engrais *= 0.80                    # intrants plus chers / moins disponibles
    engrais = np.clip(engrais, 0, 350).round(0)
    retard_semis = np.clip(rng.gamma(2.0, 6.0, size=n) + (5 if secheresse else 0), 0, 60).round(0)
    sarclages = rng.choice([0, 1, 2, 3], size=n, p=[0.08, 0.30, 0.42, 0.20])
    ravageurs = rng.choice([0, 1, 2, 3], size=n, p=([0.45, 0.30, 0.17, 0.08] if not secheresse
                                                    else [0.30, 0.32, 0.25, 0.13]))

    # --- Rendement simulé : potentiel x facteurs (eau, engrais, pratiques, ravageurs)
    eau = np.where(irrigation, 1.0, np.clip(pluie / normale, 0.3, 1.25) ** 0.9)
    f_engrais = 0.65 + 0.35 * np.clip(engrais / np.where(culture == "coton", 150,
                                                        np.where(culture == "riz", 180, 70)), 0, 1.3)
    f_pratiques = (1 + 0.15 * semences + 0.08 * conseil + 0.05 * sarclages
                   - 0.006 * retard_semis)
    f_sol = np.select([sol == "limoneux", sol == "argileux"], [1.05, 1.0], default=0.9)
    f_ravageurs = 1 - 0.12 * ravageurs
    potentiel = np.array([POTENTIEL[c] for c in culture])
    rendement = (potentiel * eau * f_engrais * f_pratiques * f_sol * f_ravageurs
                 * rng.lognormal(0, 0.12, size=n)).round(0)
    objectif = np.array([OBJECTIF[c] for c in culture])
    faible = (rendement < objectif).astype(int)

    reg_code = {"sikasso": "SIK", "koulikoro": "KLK", "kayes": "KAY", "segou": "SEG", "mopti": "MOP"}
    df = pd.DataFrame({
        "parcelle_id": [f"P-{reg_code[r]}-{seed:02d}{i:05d}" for i, r in enumerate(regions)],
        "campagne": 2026 if secheresse else 2025,
        "region": [rng.choice(REGION_BRUTE[r]) for r in regions],
        "culture": culture,
        "type_sol": sol,
        "superficie_ha": superficie,
        "pluie_mm": pluie,
        "irrigation": np.where(irrigation, "oui", "non"),
        "semences_ameliorees": np.where(semences, "oui", "non"),
        "engrais_kg_ha": engrais,
        "retard_semis_jours": retard_semis,
        "nb_sarclages": sarclages,
        "niveau_ravageurs": ravageurs,
        "conseil_agricole": np.where(conseil, "oui", "non"),
        "membre_cooperative": np.where(cooperative, "oui", "non"),
        "rendement_kg_ha": rendement,      # connu seulement APRÈS la récolte (piège : fuite !)
        "rendement_faible": faible,     # CIBLE : 1 = parcelle en difficulté
    })
    if inject_defects:
        miss = rng.choice(n, size=max(1, n // 50), replace=False)
        df.loc[miss, "engrais_kg_ha"] = np.nan                     # fiches incomplètes (2 %)
        upper = rng.choice(n, size=max(1, n // 20), replace=False)
        df.loc[upper, "culture"] = df.loc[upper, "culture"].str.capitalize()   # "Coton" vs "coton"
        dup = df.sample(n=max(1, n // 400), random_state=seed)     # saisie en double
        df = pd.concat([df, dup], ignore_index=True)
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--n", type=int, default=6000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--secheresse", action="store_true", help="simule une année sèche")
    parser.add_argument("--sans-defauts", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("data/raw/parcelles.csv"))
    args = parser.parse_args()
    df = generate(args.n, args.seed, args.secheresse, inject_defects=not args.sans_defauts)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    print(f"{len(df)} parcelles écrites dans {args.out} "
          f"(rendement faible : {df['rendement_faible'].mean():.0%})")


if __name__ == "__main__":
    main()
