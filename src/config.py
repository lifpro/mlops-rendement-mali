"""Chargement de la configuration : params.yaml + variables d'environnement.

Règle : les paramètres *métier/ML* vivent dans params.yaml (versionnés),
les paramètres *d'infrastructure* et les secrets viennent de l'environnement
(.env en local, secrets GitHub/Kubernetes en production).
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=4)
def load_params(path: str | os.PathLike | None = None) -> dict:
    params_path = Path(path) if path else PROJECT_ROOT / "params.yaml"
    with open(params_path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def env(name: str, default: str | None = None) -> str | None:
    """Lit une variable d'environnement (après chargement éventuel de .env)."""
    return os.environ.get(name, default)


def _load_dotenv() -> None:
    """Chargement minimaliste d'un fichier .env (sans dépendance externe)."""
    dotenv = PROJECT_ROOT / ".env"
    if not dotenv.exists():
        return
    for line in dotenv.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"'))


_load_dotenv()
