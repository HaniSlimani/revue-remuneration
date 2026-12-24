"""Le classeur Excel refait tout le calcul en formules : il doit donner les mêmes résultats que Python."""

import pandas as pd
import pytest
from openpyxl import load_workbook

from src.config import RACINE


@pytest.fixture(scope="module")
def classeur():
    # data_only=True lit les valeurs calculées, pas le texte des formules
    return load_workbook(RACINE / "excel" / "revue_remuneration.xlsx", data_only=True, read_only=True)


def lire(classeur, feuille, ligne_titres=1):
    lignes = list(classeur[feuille].iter_rows(min_row=ligne_titres, values_only=True))
    return pd.DataFrame(lignes[1:], columns=lignes[0])


def test_memes_nouveaux_salaires(classeur, resultats):
    fusion = lire(classeur, "Fusion")
    excel = fusion[fusion["à charger"] == 1].set_index("matricule")["nouveau salaire"].sort_index()
    python = resultats["valides"].set_index("matricule")["nouveau_salaire"].sort_index()
    assert list(excel.index) == list(python.index)
    assert list(excel) == list(python)


def test_memes_anomalies(classeur, resultats):
    excel = lire(classeur, "Anomalies", 4).dropna(subset="matricule")
    excel = excel[excel["matricule"] != ""]
    python = resultats["anomalies"]
    assert sorted(zip(excel["matricule"], excel["anomalie"])) == sorted(zip(python["matricule"], python["anomalie"]))


def test_memes_budgets(classeur, resultats):
    excel = lire(classeur, "Budgets", 4).set_index("manager")
    python = resultats["budgets"].set_index("manager")
    excel = excel.loc[python.index]
    assert excel["consommation"].astype(float).to_numpy() == pytest.approx(python["consommation"].to_numpy())
    assert list(excel["statut"] == "dépassé") == list(python["depasse"])


def test_memes_ecarts_femmes_hommes(classeur, resultats):
    excel = lire(classeur, "Écarts FH", 12)
    excel = excel[excel["résultat"].isin(["ok", "à justifier"])].set_index(["pays", "catégorie"])
    python = resultats["categories_fh"].set_index(["pays", "categorie"])
    assert set(excel.index) == set(python.index)
    excel = excel.loc[python.index]
    assert excel["écart après"].astype(float).to_numpy() == pytest.approx(python["ecart_fixe_apres"].to_numpy())
    assert excel["coût de correction (€)"].sum() == pytest.approx(python["cout_correction_eur"].sum())


def test_meme_comparaison_entre_pays(classeur, resultats):
    pays = classeur["Pays"]
    ajuste = [ligne[0] for ligne in pays.iter_rows(min_row=25, max_row=29, min_col=4, max_col=4, values_only=True)]
    change = [ligne[0] for ligne in pays.iter_rows(min_row=15, max_row=19, min_col=5, max_col=5, values_only=True)]
    assert ajuste == pytest.approx(list(resultats["repartition_budget"]["budget_ajuste"]))
    assert change == pytest.approx(list(resultats["comparaison_pays"]["effet_change_eur"]))
