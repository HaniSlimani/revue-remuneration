import pandas as pd
import pytest

from src.config import BUDGET_MARCHE, INFLATION, TAUX_CAMPAGNE, TAUX_PRECEDENT, lire_referentiel
from src.international import augmentation_equivalente, augmentation_reelle, comparer_pays


def test_augmentation_reelle():
    assert augmentation_reelle(0.03, 0) == pytest.approx(0.03)
    assert augmentation_reelle(0.03, 0.03) == pytest.approx(0)
    assert augmentation_reelle(0.03, 0.02) == pytest.approx(0.0098, abs=1e-4)
    assert augmentation_reelle(0.02, 0.03) < 0  # augmenté, mais il perd du pouvoir d'achat


def test_equivalence_entre_deux_pays():
    # 3 % avec 2,2 % d'inflation valent 3,6 % avec 2,8 % d'inflation
    londres = augmentation_equivalente(0.03, 0.022, 0.028)
    assert londres == pytest.approx(0.036, abs=1e-4)
    # et le chemin inverse redonne 3 %
    assert augmentation_equivalente(londres, 0.028, 0.022) == pytest.approx(0.03)


def test_effet_du_change_sans_aucune_augmentation():
    # le dollar passe de 1,25 à 1,00 pour un euro : la même paie coûte 25 % de plus en euros
    pays = pd.DataFrame({
        "pays": ["États-Unis"], TAUX_PRECEDENT: [1.25], TAUX_CAMPAGNE: [1.0], INFLATION: [0.02],
        BUDGET_MARCHE: [0.03], "minimum_horaire": [10.0], "heures_par_an": [2000.0],
    })
    valides = pd.DataFrame({"matricule": ["000001"], "pays": ["États-Unis"], "salaire_fixe": [100_000.0],
                            "salaire_etp": [100_000.0], "cout_augmentation": [0.0]})
    ligne = comparer_pays(valides, pays).iloc[0]
    assert ligne["masse_eur_ancien_taux"] == pytest.approx(80_000)
    assert ligne["effet_change_eur"] == pytest.approx(20_000)
    assert ligne["effet_augmentation_eur"] == 0
    assert ligne["multiple_du_minimum"] == pytest.approx(5)


def test_repartition_meme_depense_meme_gain_reel(resultats):
    r = resultats["repartition_budget"]
    assert r["enveloppe_eur"].sum() == pytest.approx((r["masse_eur"] * r["budget_uniforme"]).sum())
    gains = augmentation_reelle(r["budget_ajuste"], r[INFLATION])
    assert gains.max() - gains.min() < 1e-9


def test_referentiel_des_pays_complet():
    pays = lire_referentiel("pays").set_index("pays")
    assert len(pays) == 5
    assert pays["devise"].is_unique
    assert pays.loc["France", [TAUX_CAMPAGNE, TAUX_PRECEDENT]].eq(1).all()
    # Singapour est le seul pays sans salaire minimum national
    assert list(pays.index[pays["minimum_horaire"].isna()]) == ["Singapour"]
