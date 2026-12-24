import pandas as pd
import pytest

from src.powerbi import exporter_powerbi, table_postes, table_salaries


@pytest.fixture(scope="module")
def salaries(resultats):
    return table_salaries(resultats["valides"], table_postes())


def test_chaque_poste_existe_une_seule_fois(salaries):
    postes = table_postes()
    assert postes["id_poste"].is_unique and len(postes) == 20
    assert set(salaries["id_poste"]) <= set(postes["id_poste"])


def test_le_tableau_de_bord_part_des_memes_totaux(salaries, resultats):
    budgets = resultats["budgets"]
    assert salaries["salaire_eur"].sum() == pytest.approx(budgets["masse_salariale_eur"].sum())
    assert salaries["augmentation_eur"].sum() == pytest.approx(budgets["cout_eur"].sum())
    assert salaries["budget_eur"].sum() == pytest.approx(budgets["budget_eur"].sum())


def test_hors_matrice(salaries, resultats):
    assert salaries["hors_matrice"].sum() == (resultats["anomalies"]["anomalie"] == "hors matrice").sum()


def test_aucune_anomalie_sans_pays(resultats, tmp_path):
    # une clé vide créerait une ligne "(Vide)" dans tous les visuels par pays
    exporter_powerbi(resultats["valides"], resultats["anomalies"], resultats["pays"], tmp_path)
    anomalies, pays = pd.read_csv(tmp_path / "fait_anomalies.csv"), pd.read_csv(tmp_path / "dim_pays.csv")
    assert set(anomalies["pays"]) <= set(pays["pays"])
    assert (anomalies["pays"] == "Inconnu").sum() == (anomalies["anomalie"] == "matricule inconnu").sum()
