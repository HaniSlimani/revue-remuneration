import pandas as pd
import pytest

from src.config import DOSSIER_EXTRACTIONS
from src.fusion import fusionner, lire_propositions, lire_rh, normaliser_matricule, retirer_doublons


def test_zeros_en_tete_remis():
    assert list(normaliser_matricule(pd.Series(["1234", "001234", " 98765 "]))) == ["001234", "001234", "098765"]


def test_pourcentage_en_texte_converti(tmp_path):
    fichier = tmp_path / "propositions.csv"
    fichier.write_text("Matricule;Augmentation proposée;Variable proposé\n1234;3,5 %;12000,0\n", encoding="utf-8-sig")
    ligne = lire_propositions(fichier).iloc[0]
    assert ligne["matricule"] == "001234"
    assert ligne["augmentation"] == pytest.approx(0.035)
    assert ligne["variable_propose"] == 12000


def test_doublon_garde_la_ligne_la_plus_recente():
    rh = pd.DataFrame({
        "matricule": ["000001", "000001", "000002"],
        "date_effet": pd.to_datetime(["2026-06-01", "2025-01-01", "2026-03-01"]),
        "salaire_fixe": [60_000, 55_000, 70_000],
    })
    uniques, ecartees = retirer_doublons(rh)
    assert dict(zip(uniques["matricule"], uniques["salaire_fixe"])) == {"000001": 60_000, "000002": 70_000}
    assert list(ecartees["salaire_fixe"]) == [55_000]


def test_une_ligne_par_salarie():
    rh, _ = retirer_doublons(lire_rh(DOSSIER_EXTRACTIONS / "extraction_rh.csv"))
    assert rh["matricule"].is_unique
    assert (rh["statut"] == "Actif").sum() == 2000


def test_fusion_refuse_un_matricule_en_double():
    rh = pd.DataFrame({"matricule": ["000001"]})
    variable = pd.DataFrame({"matricule": ["000001", "000001"], "note": [3, 4]})
    propositions = pd.DataFrame({"matricule": ["000001"], "augmentation": [0.03]})
    with pytest.raises(pd.errors.MergeError):
        fusionner(rh, variable, propositions)
