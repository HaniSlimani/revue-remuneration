import pandas as pd
import pytest

from src.campagne import ajouter_guide, arrondir, calculer_compa_ratio, calculer_couts, suivre_budgets
from src.config import TAUX_CAMPAGNE, lire_referentiel


def test_temps_partiel_remis_a_temps_plein():
    table = pd.DataFrame({"salaire_fixe": [40_000], "taux_activite": [0.8], "milieu": [50_000]})
    assert calculer_compa_ratio(table)["compa_ratio"].iloc[0] == pytest.approx(1.0)


@pytest.mark.parametrize("salaire, zone", [(89_900, "basse"), (90_000, "milieu"), (109_900, "milieu"), (110_000, "haute")])
def test_limites_des_zones(salaire, zone):
    table = pd.DataFrame({"salaire_fixe": [salaire], "taux_activite": [1.0], "milieu": [100_000]})
    assert calculer_compa_ratio(table)["zone"].iloc[0] == zone


def test_lecture_de_la_matrice():
    table = pd.DataFrame({"note": [3, 5, 1], "zone": ["basse", "haute", "milieu"]})
    guide = ajouter_guide(table, lire_referentiel("matrice_augmentation"))["guide"]
    assert list(guide) == [0.035, 0.035, 0]


def test_arrondi_habituel():
    # 0,5 monte, comme ARRONDI dans Excel ; round() de pandas donnerait 2 et 4
    assert list(arrondir(pd.Series([2.5, 3.5, 2.4]))) == [3, 4, 2]


def test_budget_par_manager():
    # deux salariés à 100 000 €, budget de 3 % : 6 000 € d'enveloppe, 7 000 € proposés
    valides = pd.DataFrame({
        "matricule": ["000001", "000002"], "pays": "France", "metier": "Marchés", "manager": "M001",
        "salaire_fixe": [100_000.0, 100_000.0], "augmentation": [0.05, 0.02], "variable_propose": 0.0,
        "budget_augmentation": 0.03, TAUX_CAMPAGNE: 1.0,
    })
    ligne = suivre_budgets(calculer_couts(valides)).iloc[0]
    assert ligne["budget_eur"] == pytest.approx(6_000)
    assert ligne["cout_eur"] == pytest.approx(7_000)
    assert ligne["consommation"] == pytest.approx(7 / 6)
    assert ligne["depasse"]


def test_conversion_en_euros():
    valides = pd.DataFrame({"salaire_fixe": [106_950.0], "augmentation": [0.10], "variable_propose": [0.0],
                            TAUX_CAMPAGNE: [1.0695]})
    ligne = calculer_couts(valides).iloc[0]
    assert ligne["salaire_fixe_eur"] == pytest.approx(100_000)
    assert ligne["cout_augmentation_eur"] == pytest.approx(10_000)


def test_les_budgets_des_managers_font_le_total(resultats):
    budgets, valides = resultats["budgets"], resultats["valides"]
    assert budgets["cout_eur"].sum() == pytest.approx(valides["cout_augmentation_eur"].sum())
    assert budgets["effectif"].sum() == len(valides)
