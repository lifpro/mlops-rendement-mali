.PHONY: help setup data prepare train evaluate all promote api test lint mlflow up down monitor clean

VENV := .venv
PY ?= $(VENV)/bin/python

help:          ## Affiche cette aide
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-10s %s\n", $$1, $$2}'

setup:         ## Crée l'environnement virtuel et installe les dépendances
	python3 -m venv $(VENV) && $(VENV)/bin/pip install -U pip && $(VENV)/bin/pip install -r requirements-dev.txt

data:          ## Génère la campagne de référence et deux nouvelles campagnes
	$(PY) scripts/generate_data.py
	$(PY) scripts/generate_data.py --n 1500 --seed 11 --out data/nouvelles/campagne_normale.csv
	$(PY) scripts/generate_data.py --secheresse --n 1500 --seed 7 --out data/nouvelles/campagne_secheresse.csv

prepare:       ## Nettoyage + validation + séparation train/test
	$(PY) -m src.data.preprocess

train:         ## Entraîne le modèle (suivi MLflow)
	$(PY) -m src.training.train

evaluate:      ## Examen sur le test + quality gate
	$(PY) -m src.evaluation.evaluate

all: prepare train evaluate   ## Pipeline complet (équivalent : dvc repro)

promote:       ## @challenger -> @champion dans le registre MLflow
	$(PY) -m src.registry.promote

api:           ## Lance l'API en local
	$(VENV)/bin/uvicorn api.main:app --reload --port 8000

test:          ## Tests automatisés
	$(VENV)/bin/pytest -q

lint:          ## Analyse du code
	$(VENV)/bin/ruff check .

mlflow:        ## Serveur MLflow local (sans Docker)
	$(VENV)/bin/mlflow server --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5050

up:            ## Démarre la plateforme Docker Compose
	docker compose up -d --build

down:          ## Arrête la plateforme
	docker compose down

monitor:       ## Contrôle de dérive sur la campagne sèche
	$(PY) -m src.monitoring.run_monitoring --nouvelles data/nouvelles/campagne_secheresse.csv

clean:         ## Supprime les fichiers générés
	rm -rf data/processed models reports logs mlruns mlflow.db
