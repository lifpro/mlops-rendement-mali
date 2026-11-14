# Image de l'API de prédiction du rendement
# Build :  docker build -t api-rendement:latest .
# Run   :  docker run -p 8000:8000 -v $(pwd)/models:/app/models:ro api-rendement:latest
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MODEL_PATH=/app/models/model.joblib

WORKDIR /app

# 1) Dépendances d'abord : couche mise en cache tant que requirements-api.txt ne change pas
COPY requirements-api.txt .
RUN pip install --upgrade pip && pip install -r requirements-api.txt

# 2) Code applicatif (le pipeline sérialisé référence le package `src`)
COPY src/ src/
COPY api/ api/
COPY params.yaml .

# 3) Utilisateur non-root (bonne pratique de sécurité)
RUN useradd --create-home --uid 1000 appuser && mkdir -p /app/models /app/logs \
    && chown -R appuser /app
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health').status==200 else 1)"

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
