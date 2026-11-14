import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from generate_data import generate  # noqa: E402


@pytest.fixture(scope="session")
def raw_df():
    return generate(n=1500, seed=1)


@pytest.fixture(scope="session")
def params():
    from src.config import load_params
    return load_params()


def xy(df, params):
    p = params["data"]
    return df.drop(columns=[p["target"], p["id_column"], *p["drop_columns"]]), df[p["target"]]
