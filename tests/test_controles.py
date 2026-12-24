import pandas as pd
import pytest

from pipeline import fichier_a_charger
from src.config import DOSSIER_CORRIGE
from src.controles import controler_salaries, verifier_totaux


@pytest.fixture(scope="module")
def corrige():
    return pd.read_csv(DOSSIER_CORRIGE / "erreurs_semees.csv", sep=";", encoding="utf-8-sig", dtype=str)


def couples(df):
    return set(zip(df["matricule"], df["anomalie"]))


def test_toutes_les_erreurs_semees_sont_trouvees(resultats, corrige):
    assert couples(corrige) - couples(resultats["anomalies"]) == set()


def test_aucune_fausse_alerte(resultats, corrige):
    assert couples(resultats["anomalies"]) - couples(corrige) == set()


def test_chaque_anomalie_a_un_responsable_et_un_detail(resultats):
    assert resultats["anomalies"][["gravite", "a_traiter_par", "detail"]].notna().all().all()


def test_aucune_ligne_bloquee_dans_le_fichier_final(resultats):
    anomalies = resultats["anomalies"]
    bloquees = set(anomalies.loc[anomalies["gravite"] == "bloquante", "matricule"])
    fichier = fichier_a_charger(resultats["valides"])
    assert fichier["employee_id"].is_unique
    assert bloquees.isdisjoint(fichier["employee_id"])
    assert fichier.notna().all().all()


def test_toutes_les_lignes_recues_sont_expliquees(resultats):
    t = resultats["totaux"]
    assert t["lignes RH"] == t["doublons"] + t["sortis"] + t["bloquées"] + t["à charger"]


def salarie(**modifs):
    """Un analyste français sans aucune anomalie, qu'on abîme pour chaque test."""
    base = {
        "matricule": "000001", "pays": "France", "metier": "Marchés", "grade": "Analyste", "manager": "M001", "statut": "Actif",
        "devise": "EUR", "devise_pays": "EUR", "salaire_fixe": 50_000.0, "salaire_etp": 50_000.0,
        "minimum": 40_000.0, "milieu": 50_000.0, "maximum": 60_000.0,
        "augmentation": 0.03, "variable_propose": 5_000.0, "note": 3.0,
        "dans_variable": True, "dans_propositions": True, "minimum_horaire": 12.51, "heures_par_an": 1820.0,
    }
    return pd.DataFrame([base | modifs])


@pytest.mark.parametrize("modifs, attendu", [
    ({}, []),
    ({"devise": "GBP"}, ["devise incohérente"]),
    ({"salaire_etp": 500_000.0}, ["montant anormal"]),
    ({"salaire_etp": 5_000.0}, ["montant anormal"]),
    ({"salaire_etp": None}, ["montant anormal"]),
    ({"note": None}, ["note manquante"]),
    ({"note": 6.0}, ["note manquante"]),
    ({"dans_variable": False, "note": None}, ["absent de l'extraction variable"]),
    ({"dans_propositions": False, "augmentation": None, "variable_propose": None}, ["proposition manquante"]),
    ({"augmentation": None}, ["proposition manquante"]),  # le manager a rendu une case vide
    ({"variable_propose": 100_001.0}, ["variable au-dessus du plafond"]),
    ({"variable_propose": 100_000.0}, []),  # pile deux fois le fixe : autorisé
    ({"statut": "Sorti"}, ["salarié sorti"]),
    ({"statut": "Congé"}, ["statut inconnu"]),
    ({"grade": "Stagiaire", "minimum": None, "milieu": None, "maximum": None}, ["poste sans fourchette"]),
    # fourchette fictive très basse : le salaire est dans la fourchette, mais sous le SMIC (22 768 € par an)
    ({"salaire_etp": 22_000.0, "salaire_fixe": 22_000.0, "minimum": 20_000.0, "maximum": 30_000.0},
     ["sous le minimum légal"]),
    # même salaire dans un pays sans minimum légal : rien à signaler
    ({"salaire_etp": 22_000.0, "salaire_fixe": 22_000.0, "minimum": 20_000.0, "maximum": 30_000.0,
      "minimum_horaire": None, "heures_par_an": None}, []),
])
def test_un_controle_a_la_fois(modifs, attendu):
    table = salarie(**modifs)
    montants = ["salaire_etp", "minimum", "milieu", "maximum", "augmentation", "variable_propose"]
    for colonne in montants + ["note", "minimum_horaire", "heures_par_an"]:
        table[colonne] = table[colonne].astype(float)
    assert list(controler_salaries(table)["anomalie"]) == attendu


def test_rapprochement_plante_si_une_ligne_disparait(resultats):
    valides = resultats["valides"]
    table = valides.assign(statut="Actif")
    aucune = resultats["anomalies"].iloc[0:0]
    with pytest.raises(ValueError, match="expliquées"):
        verifier_totaux(len(valides), table.iloc[0:0], table, valides.iloc[1:], aucune, resultats["pays"])


def test_rapprochement_plante_si_un_pays_manque(resultats):
    sans_japon = resultats["valides"].query("pays != 'Japon'")
    with pytest.raises(ValueError, match="Japon"):
        verifier_totaux(len(sans_japon), sans_japon.iloc[0:0], sans_japon, sans_japon, resultats["anomalies"], resultats["pays"])
