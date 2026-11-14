"""API REST de prédiction du risque de rendement faible (FastAPI).

Lancement local :  uvicorn api.main:app --reload --port 8000
Documentation   :  http://localhost:8000/docs  (Swagger, générée automatiquement)
"""
from __future__ import annotations

import logging
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from prometheus_client import Counter, Histogram, make_asgi_app

from api import service
from api.schemas import Lot, LotPredictions, Parcelle, Prediction, Sante

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"))
logger = logging.getLogger("api-rendement")
SEUIL = float(os.environ.get("DECISION_THRESHOLD", "0.5"))

# --- Métriques Prometheus (comme pour n'importe quel service web) ---------
REQUETES = Counter("api_requests_total", "Nombre de requêtes HTTP", ["endpoint", "status"])
LATENCE = Histogram("api_request_latency_seconds", "Durée des requêtes", ["endpoint"],
                    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5))
# --- Métriques "ML" : que prédit le modèle ? -------------------------------
PROBA = Histogram("rendement_probabilite_faible", "Probabilités de rendement faible prédites",
                  buckets=(0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0))
PREDICTIONS = Counter("rendement_predictions_total", "Prédictions par niveau de risque", ["niveau_risque"])

ETAT: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        ETAT["modele"] = service.load_model()      # chargé UNE fois, au démarrage
    except Exception as exc:  # noqa: BLE001
        logger.exception("Modèle non chargé : %s", exc)
        ETAT["modele"] = None                      # l'API démarre en mode dégradé
    yield
    ETAT.clear()


app = FastAPI(title="API Rendement Mali", version="2.0.0", lifespan=lifespan,
              description="Probabilité qu'une parcelle ait un rendement faible, et action conseillée.")
app.mount("/metrics", make_asgi_app())


@app.middleware("http")
async def mesurer(request: Request, call_next):
    debut = time.perf_counter()
    reponse = await call_next(request)
    chemin = request.url.path
    if not chemin.startswith("/metrics"):
        LATENCE.labels(chemin).observe(time.perf_counter() - debut)
        REQUETES.labels(chemin, str(reponse.status_code)).inc()
    return reponse


def _predire(parcelles: list[Parcelle]) -> list[dict]:
    modele = ETAT.get("modele")
    if modele is None:
        raise HTTPException(status_code=503, detail="Modèle indisponible")
    records = [p.model_dump() for p in parcelles]
    preds = service.predict(modele, records, SEUIL)
    for p in preds:
        PROBA.observe(p["probabilite_rendement_faible"])
        PREDICTIONS.labels(p["niveau_risque"]).inc()
    service.log_predictions(records, preds)
    return preds


@app.get("/health", response_model=Sante, tags=["exploitation"])
def health() -> Sante:
    m = ETAT.get("modele")
    return Sante(statut="ok" if m else "degrade", modele_charge=m is not None,
                 version_modele=m.version if m else "aucun")


@app.post("/predict", response_model=Prediction, tags=["prédiction"])
def predict(parcelle: Parcelle) -> Prediction:
    return Prediction(**_predire([parcelle])[0])


@app.post("/predict/batch", response_model=LotPredictions, tags=["prédiction"])
def predict_batch(lot: Lot) -> LotPredictions:
    return LotPredictions(predictions=[Prediction(**p) for p in _predire(lot.parcelles)])
