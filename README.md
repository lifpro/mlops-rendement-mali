# mlops-rendement-mali

Projet fil rouge de la formation **MLOps (21 h, 7 séances de 3 h)** : une plateforme qui **repère en milieu de campagne les parcelles agricoles à risque de rendement faible** au Mali, pour envoyer en priorité les conseillers agricoles.

> Données **fictives** (générées par `scripts/generate_data.py`) : régions de Sikasso, Koulikoro, Kayes, Ségou, Mopti ; coton, maïs, sorgho, mil, riz. Les ordres de grandeur sont plausibles mais ce ne sont **pas** des statistiques officielles.

```
fiches parcelles ─► validation ─► nettoyage ─► entraînement (MLflow) ─► quality gate ─► registre (@champion)
                                                                                              │
     réentraînement ◄── contrôle de dérive (PSI) ◄── API FastAPI (Docker) ◄── CI GitHub Actions
                                ▲                         │
                                └── Prometheus / Grafana ◄┘
```

## 1. Prérequis

| Outil | Version |
|---|---|
| Python | 3.12 recommandé (3.11 à 3.13) |
| Git | ≥ 2.40 |
| Docker Desktop | ≥ 4.30 (Compose v2) – à partir de la séance 5 (voir section 6) |
| make | optionnel (sinon copier les commandes du `Makefile`) |

Windows : utiliser WSL2 (Ubuntu).

## 2. Installation

```bash
git clone <URL-de-votre-dépôt>/mlops-rendement-mali.git
cd mlops-rendement-mali
python -m venv .venv && source .venv/bin/activate     # Windows : .venv\Scripts\activate
pip install -U pip && pip install -r requirements-dev.txt
cp .env.example .env
```

## 3. Les données

```bash
make data
```

| Fichier | Contenu |
|---|---|
| `data/raw/parcelles.csv` | campagne 2025 de référence : 6 015 fiches (dont 15 doublons) |
| `data/nouvelles/campagne_normale.csv` | campagne « normale » : 1 503 fiches |
| `data/nouvelles/campagne_secheresse.csv` | campagne 2026 sèche : pluie −25 %, engrais −20 %, semis plus tardifs |

| Colonne | Signification |
|---|---|
| parcelle_id | identifiant (jamais utilisé par le modèle) |
| campagne | année (non utilisée) |
| region, culture, type_sol | où, quoi, quel sol |
| superficie_ha, pluie_mm | surface ; pluie cumulée de la saison |
| irrigation, semences_ameliorees, conseil_agricole, membre_cooperative | oui / non |
| engrais_kg_ha, retard_semis_jours, nb_sarclages, niveau_ravageurs (0–3) | pratiques et conditions |
| rendement_kg_ha | rendement réel, **connu seulement après la récolte** : interdit au modèle (fuite) |
| **rendement_faible** | **cible** : 1 si le rendement est sous l'objectif de la culture (39 % des parcelles) |

Défauts volontaires : doublons, 2 % d'engrais manquants, « Ségou » / « Segou » / « ségou », « Coton » / « coton ».

### Versionner avec DVC

```bash
dvc init
dvc add data/raw/parcelles.csv
git add data/raw/parcelles.csv.dvc data/raw/.gitignore && git commit -m "data: campagne 2025"
dvc remote add -d local /tmp/dvc-remote && dvc push
dvc repro          # prepare -> train -> evaluate
```

## 4. Entraînement et suivi

```bash
make mlflow        # terminal 2 : http://127.0.0.1:5050  (ou docker compose up -d mlflow)
export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
make all           # prepare + train + evaluate
make promote       # @challenger -> @champion
```

Sans MLflow : `export MLFLOW_DISABLE=1`.

Résultats de référence (13/11/2026, graine 42) :

| | Valeur |
|---|---|
| Modèle naïf (validation croisée) | ROC-AUC 0,50 |
| Forêt aléatoire (validation croisée) | ROC-AUC 0,92 |
| Test : exactitude / précision / rappel / F1 / ROC-AUC | 0,83 / 0,76 / 0,82 / 0,79 / 0,92 |
| Variables les plus influentes | pluie, ravageurs, région, engrais |

## 5. API

```bash
make api           # http://localhost:8000/docs
curl -X POST localhost:8000/predict -H "Content-Type: application/json" -d '{
 "region":"segou","culture":"mil","type_sol":"sableux","superficie_ha":2.5,"pluie_mm":420,
 "irrigation":"non","semences_ameliorees":"non","engrais_kg_ha":20,"retard_semis_jours":25,
 "nb_sarclages":1,"niveau_ravageurs":2,"conseil_agricole":"non","membre_cooperative":"non"}'
```

Réponse attendue : `probabilite_rendement_faible` ≈ 0,98, `niveau_risque` = `eleve`, recommandation « Visite prioritaire du conseiller agricole… ».

| Endpoint | Rôle |
|---|---|
| `GET /health` | l'API et le modèle sont-ils prêts ? |
| `POST /predict` | une parcelle |
| `POST /predict/batch` | jusqu'à 1 000 parcelles |
| `GET /metrics/` | métriques Prometheus |

## 6. Lancer les services

La plateforme compte **5 services**. MLflow est publié sur le port **5050** de votre poste : sur macOS, le port 5000 est pris par le Récepteur AirPlay. À l'intérieur du réseau Docker, l'API le joint toujours sur `mlflow:5000`.

| Service | Rôle | Adresse | Identifiants |
|---|---|---|---|
| `mlflow` | suivi des essais + registre des modèles | http://127.0.0.1:5050 | – |
| `api` | API de prédiction FastAPI | http://localhost:8000/docs | – |
| `prometheus` | collecte des métriques de l'API | http://localhost:9090 | – |
| `grafana` | tableaux de bord | http://localhost:3000 | `.env` : `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD` |
| `frontend` | interface web : une parcelle (formulaire) ou un lot (CSV) | http://localhost:3001 | – |

**Avant le premier lancement** (une seule fois) :

```bash
cp .env.example .env     # puis changer GRAFANA_ADMIN_PASSWORD
make data                # crée data/raw/parcelles.csv
make all                 # crée models/model.joblib (utilisé par l'API)
```

> Sans fichier `.env` (ou sans `GRAFANA_ADMIN_PASSWORD`), **toutes** les commandes `docker compose` s'arrêtent avec une erreur, même pour un seul service.

### 6.1 Tous les services en une commande

```bash
docker compose up -d --build     # ou : make up
docker compose ps                # état : running / healthy
python scripts/smoke_test_api.py --url http://localhost:8000
```

Ordre de démarrage automatique : `mlflow` (attend d'être *healthy*) → `api` → `prometheus` → `grafana`, et `frontend` dès que `api` est lancée.

Le premier `--build` du frontend télécharge les paquets npm (accès Internet nécessaire, quelques minutes).

### 6.2 Les services un par un (Docker Compose)

Lancer dans cet ordre, en vérifiant chaque service avant de passer au suivant :

```bash
# 1. MLflow
docker compose up -d --build mlflow
curl http://127.0.0.1:5050/health                 # réponse : OK

# 2. API (attend que MLflow soit healthy)
docker compose up -d --build api
curl http://localhost:8000/health                 # modèle chargé ?

# 3. Prometheus
docker compose up -d prometheus
#    http://localhost:9090/targets  -> la cible api-rendement doit être UP

# 4. Grafana
docker compose up -d grafana
#    http://localhost:3000 -> tableau de bord « API Rendement Mali – supervision »

# 5. Interface web (installation npm + build + démarrage dans l'image)
docker compose up -d --build frontend
#    http://localhost:3001 -> pastille verte « API prête »
```

> `docker compose up -d grafana` démarre aussi les services dont il dépend (`prometheus`, `api`, `mlflow`). Pour lancer **uniquement** le service demandé : ajouter `--no-deps`, par exemple `docker compose up -d --no-deps api`.

Commandes utiles pour un service (remplacer `api` par `mlflow`, `prometheus`, `grafana` ou `frontend`) :

```bash
docker compose logs -f api              # suivre les journaux (Ctrl+C pour quitter)
docker compose restart api              # redémarrer
docker compose up -d --build api        # reconstruire après une modification du code
docker compose stop api                 # arrêter sans supprimer
docker compose start api                # relancer un service arrêté
docker compose exec api sh              # ouvrir un terminal dans le conteneur
```

Tout arrêter :

```bash
docker compose down        # ou : make down   (les essais MLflow sont conservés)
docker compose down -v     # supprime AUSSI le volume MLflow (tous les essais sont perdus)
```

### 6.3 Sans Docker (séances 3 et 4)

Chaque commande dans **son propre terminal**, depuis la racine du dépôt (le `Makefile` utilise directement `.venv/`, créé par `make setup`) :

```bash
# Terminal 1 : MLflow
make mlflow                     # = mlflow server --backend-store-uri sqlite:///mlflow.db --host 127.0.0.1 --port 5050

# Terminal 2 : entraînement suivi dans MLflow
export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
make all && make promote

# Terminal 3 : API
make api                        # = uvicorn api.main:app --reload --port 8000
```

Prometheus et Grafana ne sont utilisés qu'avec Docker Compose : leur configuration vise le service `api` du réseau Docker (`api:8000`), pas une API lancée hors Docker.

### 6.4 Image de l'API seule (sans Compose)

```bash
docker build -t api-rendement .
docker run --rm -p 8000:8000 -v "$(pwd)/models:/app/models:ro" api-rendement
```

### 6.5 Interface web (sans Postman)

Un petit frontend Next.js appelle l'API par formulaire (une parcelle) ou par fichier CSV (un lot) : http://localhost:3001.

```bash
# Avec Docker (installation et build faits dans l'image)
docker compose up -d --build frontend

# Sans Docker, pour modifier le code (rechargement automatique)
cd frontend && npm install && npm run dev      # API lancée sur le port 8000
```

Ne pas lancer les deux en même temps : ils utilisent tous les deux le port 3001.

Détails : `frontend/README.md`.

## 7. CI/CD

`.github/workflows/ci.yml` : ruff + pytest → données + entraînement + **quality gate** → construction de l'image (publiée sur GHCR seulement sur `main`).

## 8. Surveillance

```bash
python -m src.monitoring.run_monitoring --nouvelles data/nouvelles/campagne_normale.csv     # code 0
python -m src.monitoring.run_monitoring --nouvelles data/nouvelles/campagne_secheresse.csv  # code 2
python scripts/simulate_traffic.py --csv data/nouvelles/campagne_secheresse.csv --n 300
```

Campagne sèche : 4 variables sur 14 changent (pluie, écart à la normale, retard de semis, engrais) → réentraînement conseillé ; le taux réel de rendement faible passe de 39 % à 84 %.

## 9. Tests

```bash
pytest -q          # 25 tests (les 4 tests de l'API demandent FastAPI installé)
```

## 10. Arborescence

```
api/            main.py (FastAPI) · schemas.py (contrat) · service.py (logique)
src/data/       ingest · validate (contrat de données) · preprocess (nettoyage, split)
src/features/   variables calculées + préparation dans le pipeline
src/training/   train (forêt aléatoire + modèle naïf) · tracking (MLflow)
src/evaluation/ métriques, quality gate, figures
src/registry/   promotion @challenger -> @champion
src/monitoring/ dérive (PSI), job de surveillance
tests/          pytest
docker/ monitoring/ k8s/ .github/workflows/
frontend/       interface web Next.js (formulaire + lot CSV)
```

Choix de simplicité : un seul modèle, MLflow avec SQLite (pas de base PostgreSQL), pas d'orchestrateur (Prefect/Airflow présentés en cours), pas d'Evidently (contrôle de dérive « maison » lisible), Kubernetes en simple exemple (`k8s/`).

## 11. Dépannage

| Symptôme | Solution |
|---|---|
| `FileNotFoundError: data/raw/parcelles.csv` | `make data` ou `dvc pull` |
| `ModuleNotFoundError: src` | lancer les commandes depuis la racine du dépôt |
| MLflow : erreur 403 « Invalid Host header » | ajouter l'hôte à `--allowed-hosts` (MLflow ≥ 3.5) |
| L'API répond 503 | aucun modèle : `make train`, ou vider `MODEL_URI` |
| Réponse 422 | une valeur ne respecte pas le contrat : lire le champ `detail` |
| Port 5000 occupé (macOS, AirPlay) | MLflow est publié sur 5050 : utiliser http://127.0.0.1:5050 |
| `InconsistentVersionWarning` | même version de scikit-learn partout (1.9.1) |
| Grafana vide | envoyer du trafic, attendre 15–30 s |

## Licence

Code : MIT. Données fictives : CC BY 4.0.
