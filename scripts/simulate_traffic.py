"""Envoie les parcelles d'une campagne à l'API pour alimenter Prometheus/Grafana.

    python scripts/simulate_traffic.py --csv data/nouvelles/campagne_secheresse.csv --n 300
"""
import argparse
import json
import math
import sys
import time
import urllib.request

import pandas as pd

sys.path.insert(0, ".")
from src.data.preprocess import clean  # noqa: E402

CHAMPS = ["parcelle_id", "region", "culture", "type_sol", "superficie_ha", "pluie_mm", "irrigation",
          "semences_ameliorees", "engrais_kg_ha", "retard_semis_jours", "nb_sarclages", "niveau_ravageurs",
          "conseil_agricole", "membre_cooperative"]


def to_json(rec: dict) -> bytes:
    propre = {}
    for k in CHAMPS:
        v = rec[k]
        if isinstance(v, float) and math.isnan(v):
            v = None
        propre[k] = v.item() if hasattr(v, "item") else v
    return json.dumps(propre).encode()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000/predict")
    ap.add_argument("--csv", default="data/nouvelles/campagne_normale.csv")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--pause", type=float, default=0.05)
    args = ap.parse_args()
    df = clean(pd.read_csv(args.csv)).head(args.n)
    ok = 0
    for rec in df.to_dict(orient="records"):
        req = urllib.request.Request(args.url, data=to_json(rec), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5):
                ok += 1
        except Exception as exc:  # noqa: BLE001
            print("erreur :", exc)
        time.sleep(args.pause)
    print(f"{ok}/{len(df)} requêtes réussies")
