"""Test de fumée d'une API déployée (local, Docker ou Kubernetes).

    python scripts/smoke_test_api.py --url http://localhost:8000
"""
import argparse
import json
import sys
import urllib.request

sys.path.insert(0, ".")
from api.schemas import EXEMPLE  # noqa: E402


def call(url: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8000")
    base = parser.parse_args().url.rstrip("/")
    health = call(f"{base}/health")
    print("health :", health)
    pred = call(f"{base}/predict", EXEMPLE)
    print("predict:", pred)
    ok = health["modele_charge"] and 0 <= pred["probabilite_rendement_faible"] <= 1
    sys.exit(0 if ok else 1)
