# frontend – interface web de l'API Rendement Mali

Petite application **Next.js** pour appeler l'API sans Postman :

- **Une parcelle** : un formulaire (listes déroulantes, bornes du contrat), le résultat s'affiche avec la probabilité, le niveau de risque et l'action conseillée. Le bouton « Voir la requête » montre le `curl` équivalent.
- **Un lot de parcelles** : on charge un CSV (par exemple `data/nouvelles/campagne_secheresse.csv`). Les lignes qui ne respectent pas le contrat sont listées et mises de côté, les autres sont envoyées à `POST /predict/batch` par paquets de 1 000. On obtient une synthèse (risque élevé / moyen / faible, comparaison avec la réalité si la colonne `rendement_faible` existe), un tableau trié par probabilité et un export CSV.

## Prérequis

- Node.js ≥ 20.9 (`node -v`)
- L'API lancée sur le port 8000 : `make api` (à la racine du dépôt) ou `docker compose up -d api`

## Lancement

```bash
cd frontend
npm install            # la première fois
npm run dev            # http://localhost:3001
```

Le port **3001** est utilisé parce que Grafana occupe déjà le 3000.

Version de production :

```bash
npm run build && npm run start     # http://localhost:3001
```

## Avec Docker Compose

Depuis la racine du dépôt :

```bash
docker compose up -d --build frontend     # démarre aussi l'API (et MLflow)
docker compose logs -f frontend
```

Le `Dockerfile` fait `npm install`, `npm run build` puis `npm start` (port 3001). Dans Compose, l'interface joint l'API par le nom de service `http://api:8000`.

## Comment l'interface joint l'API

Le navigateur appelle `/api-rendement/...` sur le serveur Next.js, qui relaie vers l'API (réécriture dans `next.config.ts`). Avantage : pas de configuration CORS dans FastAPI.

L'adresse de l'API se règle avec la variable `API_URL` (par défaut `http://127.0.0.1:8000`) :

```bash
cp .env.example .env.local     # puis modifier API_URL si besoin
```

Avec `npm run build`, l'adresse est figée au moment du build : refaire le build après l'avoir changée.

## Fichiers

```
app/page.tsx                    page avec les deux onglets
components/FormulaireParcelle   une parcelle -> POST /predict
components/PredictionLot        CSV -> POST /predict/batch
components/EtatApi              pastille d'état (GET /health toutes les 15 s)
lib/contrat.ts                  copie du contrat Pydantic (api/schemas.py) : valeurs permises et bornes
lib/api.ts                      appels HTTP et messages d'erreur (422, 503, API injoignable)
lib/csv.ts                      lecture / écriture CSV sans dépendance
public/exemple_lot.csv          petit lot de démonstration (dont une ligne volontairement invalide)
```

Si le contrat de l'API change (nouvelle colonne, nouvelle région…), mettre à jour `lib/contrat.ts`.

## Dépannage

| Symptôme | Solution |
|---|---|
| Pastille rouge « API injoignable » | lancer l'API (`make api`) ; vérifier `API_URL` |
| Pastille orange « API sans modèle » | `make all` à la racine, puis redémarrer l'API |
| Erreur 422 | une valeur ne respecte pas le contrat : le détail champ par champ est affiché |
| `npm run dev` : port 3001 occupé | `npx next dev -p 3002` |
