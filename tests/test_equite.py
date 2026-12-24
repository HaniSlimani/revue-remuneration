import pandas as pd
import pytest

from src.config import TAUX_CAMPAGNE
from src.equite import ecart, ecarts_par_categorie, indicateur_index, sept_indicateurs


def groupe(age, grade, salaires_h, salaires_f):
    lignes = [("H", s) for s in salaires_h] + [("F", s) for s in salaires_f]
    df = pd.DataFrame(lignes, columns=["sexe", "total"])
    return df.assign(tranche_age=age, grade=grade)


def test_sens_de_l_ecart():
    assert ecart(100, 90) == pytest.approx(0.10)   # les femmes gagnent 10 % de moins
    assert ecart(100, 105) == pytest.approx(-0.05)


def test_index_sur_un_exemple_calcule_a_la_main():
    # groupe 1 : 10 % d'écart, moins 2 points de seuil = 8 %, pour 6 personnes
    # groupe 2 : 1 % en faveur des femmes, sous le seuil = 0, pour 8 personnes
    # résultat : 8 x 6 / 14 = 3,4 %, soit 36 points
    df = pd.concat([
        groupe("Moins de 30 ans", "Analyste", [50_000] * 3, [45_000] * 3),
        groupe("30 à 39 ans", "VP", [100_000] * 4, [101_000] * 4),
    ])
    assert indicateur_index(df) == (3.4, 36)


def test_index_ignore_les_groupes_trop_petits():
    correct = groupe("Moins de 30 ans", "Analyste", [50_000] * 5, [50_000] * 5)
    trop_petit = groupe("50 ans et plus", "MD", [300_000] * 5, [100_000] * 2)
    assert indicateur_index(pd.concat([correct, trop_petit])) == (0.0, 40)


def test_index_non_calculable_sous_40_pourcent():
    correct = groupe("Moins de 30 ans", "Analyste", [50_000] * 3, [50_000] * 3)
    trop_petit = groupe("50 ans et plus", "MD", [300_000] * 20, [100_000] * 2)
    assert indicateur_index(pd.concat([correct, trop_petit])) == (None, None)


def test_quartiles_et_ecart_moyen():
    df = pd.DataFrame({"sexe": ["F", "F", "H", "H"], "total": [10, 20, 30, 50], "variable": [0, 2, 4, 6]})
    r = sept_indicateurs(df)
    assert r["1. écart moyen"] == pytest.approx(1 - 15 / 40)
    assert r["5. femmes avec un variable"] == 0.5
    assert [r[f"6. part de femmes, quart {q}"] for q in (1, 2, 3, 4)] == [1, 1, 0, 0]


def test_cout_pour_repasser_sous_5_pourcent():
    # 3 hommes à 100 000 et 3 femmes à 90 000 : il manque 5 100 par femme pour arriver à 4,9 % d'écart
    df = pd.DataFrame({
        "pays": "France", "categorie": "VP - Marchés", "sexe": ["H"] * 3 + ["F"] * 3,
        "fixe": [100_000.0] * 3 + [90_000.0] * 3, "variable": 10.0, TAUX_CAMPAGNE: 1.0,
    })
    ligne = ecarts_par_categorie(df, df).iloc[0]
    assert ligne["a_justifier"]
    assert ligne["cout_correction_eur"] == pytest.approx(3 * 5_100)
    # une fois la correction versée, l'écart est bien sous le seuil
    df.loc[df["sexe"] == "F", "fixe"] += 5_100
    corrige = ecarts_par_categorie(df, df).iloc[0]
    assert not corrige["a_justifier"]
    assert corrige["cout_correction_eur"] == 0


def test_categories_du_projet(resultats):
    c = resultats["categories_fh"]
    assert (c[["nb_femmes", "nb_hommes"]] >= 3).all().all()
    assert (c["cout_correction_eur"] > 0).equals(c["a_justifier"])
