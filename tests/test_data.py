"""Tests des données : nettoyage, contrat, séparation."""
from src.data.preprocess import clean, normalise_texte, split
from src.data.validate import validate


def test_normalisation_du_texte():
    assert normalise_texte("Ségou") == "segou"
    assert normalise_texte(" Coton ") == "coton"
    assert normalise_texte(None) is None


def test_donnees_brutes_invalides_avant_nettoyage(raw_df):
    # "Ségou", "Coton"... ne respectent pas le contrat tant qu'on n'a pas nettoyé
    assert not validate(raw_df).is_valid


def test_donnees_valides_apres_nettoyage(raw_df):
    df = clean(raw_df)
    report = validate(df)
    assert report.is_valid, report.errors
    assert df["parcelle_id"].is_unique


def test_le_contrat_detecte_une_valeur_impossible(raw_df):
    df = clean(raw_df)
    df.loc[0, "niveau_ravageurs"] = 7
    assert any("niveau_ravageurs" in e for e in validate(df).errors)


def test_split_stratifie(raw_df):
    df = clean(raw_df)
    train, test = split(df, "rendement_faible", 0.2, 42)
    assert len(train) + len(test) == len(df)
    assert set(train.parcelle_id).isdisjoint(test.parcelle_id)
    assert abs(train.rendement_faible.mean() - test.rendement_faible.mean()) < 0.03
