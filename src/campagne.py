"""Calculs de la campagne : compa-ratio, repère de la matrice, coût et budget par manager."""

import numpy as np

from src.config import LIMITE_ZONE_BASSE, LIMITE_ZONE_HAUTE, TAUX_CAMPAGNE


def calculer_compa_ratio(table):
    """
    Compa-ratio = salaire à temps plein / milieu de la fourchette.
    Sans la remise à temps plein, un 80 % aurait l'air payé 20 % de moins.
    """
    table = table.copy()
    table["salaire_etp"] = table["salaire_fixe"] / table["taux_activite"]
    table["compa_ratio"] = table["salaire_etp"] / table["milieu"]
    table["zone"] = np.select(
        [table["compa_ratio"] < LIMITE_ZONE_BASSE, table["compa_ratio"] >= LIMITE_ZONE_HAUTE],
        ["basse", "haute"], "milieu",
    )
    return table


def ajouter_guide(table, matrice):
    """Lit l'augmentation repère dans la matrice note × zone."""
    longue = matrice.melt(id_vars="note", var_name="zone", value_name="guide")
    return table.merge(longue, on=["note", "zone"], how="left", validate="many_to_one")


def arrondir(montants):
    """Arrondi habituel (0,5 monte), comme dans Excel. Celui de Python va au pair : 2,5 donne 2."""
    return np.floor(montants.round(6) + 0.5)


def calculer_couts(valides):
    valides = valides.copy()
    valides["cout_augmentation"] = valides["salaire_fixe"] * valides["augmentation"]
    valides["nouveau_salaire"] = arrondir(valides["salaire_fixe"] + valides["cout_augmentation"])
    for colonne in ["salaire_fixe", "cout_augmentation", "variable_propose"]:
        valides[f"{colonne}_eur"] = valides[colonne] / valides[TAUX_CAMPAGNE]
    return valides


def suivre_budgets(valides):
    """Budget de chaque manager = budget du pays × masse salariale de son équipe."""
    suivi = valides.groupby(["pays", "metier", "manager"], as_index=False).agg(
        effectif=("matricule", "size"),
        masse_salariale_eur=("salaire_fixe_eur", "sum"),
        cout_eur=("cout_augmentation_eur", "sum"),
        budget_augmentation=("budget_augmentation", "first"),
    )
    suivi["budget_eur"] = suivi["masse_salariale_eur"] * suivi["budget_augmentation"]
    suivi["consommation"] = suivi["cout_eur"] / suivi["budget_eur"]
    suivi["depasse"] = suivi["consommation"] > 1
    return suivi.sort_values("consommation", ascending=False)
