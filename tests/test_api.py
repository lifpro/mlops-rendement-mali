"""Tests d'intégration de l'API (TestClient : pas besoin de lancer le serveur)."""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("prometheus_client")

from fastapi.testclient import TestClient  # noqa: E402

from api.schemas import EXEMPLE  # noqa: E402
from src.config import PROJECT_ROOT  # noqa: E402

pytestmark = pytest.mark.skipif(not (PROJECT_ROOT / "models/model.joblib").exists(),
                                reason="lancer `make train` d'abord")


@pytest.fixture(scope="module")
def client():
    from api.main import app
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["modele_charge"] is True


def test_predict(client):
    r = client.post("/predict", json=EXEMPLE)
    assert r.status_code == 200
    assert 0 <= r.json()["probabilite_rendement_faible"] <= 1


def test_donnee_invalide_refusee(client):
    assert client.post("/predict", json={**EXEMPLE, "culture": "cafe"}).status_code == 422


def test_lot_et_metriques(client):
    r = client.post("/predict/batch", json={"parcelles": [EXEMPLE, EXEMPLE]})
    assert r.status_code == 200 and len(r.json()["predictions"]) == 2
    assert "rendement_probabilite_faible_bucket" in client.get("/metrics/").text
