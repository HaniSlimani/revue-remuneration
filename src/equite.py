"""
Écarts de rémunération entre les femmes et les hommes.

Deux lectures des mêmes données :
- l'indicateur 1 de l'Index de l'égalité professionnelle, obligatoire aujourd'hui en France ;
- les 7 indicateurs de la directive européenne sur la transparence, prévus pour le remplacer.
Tous les montants sont remis à temps plein avant d'être comparés.
"""

import numpy as np
import pandas as pd

from src.config import EFFECTIF_MINI, SEUIL_ECART, TAUX_CAMPAGNE

SEUIL_PERTINENCE = 0.02  # 2 points quand on classe par niveau de poste (5 par catégorie socioprofessionnelle)

# barème officiel de l'indicateur 1 : résultat en % (borne haute comprise) -> points sur 40
BAREME_INDEX = [
    (0, 40), (1, 39), (2, 38), (3, 37), (4, 36), (5, 35), (6, 34), (7, 33), (8, 31), (9, 29), (10, 27),
    (11, 25), (12, 23), (13, 21), (14, 19), (15, 17), (16, 14), (17, 11), (18, 8), (19, 5), (20, 2),
]


def ecart(hommes, femmes):
    """Écart en part du salaire des hommes : positif quand les femmes gagnent moins."""
    return (hommes - femmes) / hommes


def preparer(valides, moment):
    """Rémunération à temps plein, avant la campagne ou avec les propositions des managers."""
    fixe, variable = {"avant": ("salaire_fixe", "variable_precedent"),
                      "après": ("nouveau_salaire", "variable_propose")}[moment]
    df = valides[["matricule", "pays", "metier", "grade", "sexe", "tranche_age", TAUX_CAMPAGNE]].copy()
    df["fixe"] = valides[fixe] / valides["taux_activite"]
    df["variable"] = valides[variable] / valides["taux_activite"]
    df["total"] = df["fixe"] + df["variable"]
    # même grade et même métier : la même règle dans tous les pays, sinon on compare des métiers payés différemment
    df["categorie"] = df["grade"] + " - " + df["metier"]
    return df


def moyennes_par_groupe(df, cles, valeur):
    """Moyenne et effectif des femmes et des hommes, pour les groupes d'au moins 3 femmes et 3 hommes."""
    groupes = df.groupby(cles + ["sexe"])[valeur].agg(["mean", "size"]).unstack("sexe")
    groupes.columns = [f"{mesure}_{sexe}" for mesure, sexe in groupes.columns]
    groupes = groupes[(groupes["size_F"] >= EFFECTIF_MINI) & (groupes["size_H"] >= EFFECTIF_MINI)]
    return groupes.astype({"size_F": int, "size_H": int})


def indicateur_index(df, seuil=SEUIL_PERTINENCE):
    """
    Indicateur 1 de l'Index : écart par tranche d'âge et par niveau, moins le seuil de pertinence,
    pondéré par la taille des groupes. Renvoie (résultat en %, points sur 40), ou (None, None)
    si les groupes comparables couvrent moins de 40 % des salariés.
    """
    groupes = moyennes_par_groupe(df, ["tranche_age", "grade"], "total")
    effectif = groupes["size_F"] + groupes["size_H"]
    if effectif.sum() < 0.4 * len(df):
        return None, None
    brut = ecart(groupes["mean_H"], groupes["mean_F"])
    retenu = np.sign(brut) * (brut.abs() - seuil).clip(lower=0)
    resultat = round(abs(float((retenu * effectif).sum() / effectif.sum())) * 100, 1)
    points = next((p for borne, p in BAREME_INDEX if resultat <= borne), 0)
    return resultat, points


def sept_indicateurs(df):
    """Les 6 premiers indicateurs de la directive, pour un pays (le 7e est dans ecarts_par_categorie)."""
    femmes, hommes = df[df["sexe"] == "F"], df[df["sexe"] == "H"]
    # 4 groupes de même taille, du moins payé au mieux payé
    quartile = pd.qcut(df["total"].rank(method="first"), 4, labels=[1, 2, 3, 4])
    part_femmes = (df["sexe"] == "F").groupby(quartile, observed=True).mean()
    resultat = {
        "1. écart moyen": ecart(hommes["total"].mean(), femmes["total"].mean()),
        "2. écart moyen sur le variable": ecart(hommes["variable"].mean(), femmes["variable"].mean()),
        "3. écart médian": ecart(hommes["total"].median(), femmes["total"].median()),
        "4. écart médian sur le variable": ecart(hommes["variable"].median(), femmes["variable"].median()),
        "5. femmes avec un variable": (femmes["variable"] > 0).mean(),
        "5. hommes avec un variable": (hommes["variable"] > 0).mean(),
    }
    resultat.update({f"6. part de femmes, quart {q}": part for q, part in part_femmes.items()})
    return resultat


def ecarts_par_categorie(avant, apres):
    """
    Indicateur 7 : écart par catégorie de postes, sur le fixe et sur le variable, avant et après la campagne.
    Ajoute le coût pour ramener l'écart sur le fixe juste sous 5 % en augmentant les femmes de la catégorie.
    """
    cles = ["pays", "categorie"]
    fixe_avant = moyennes_par_groupe(avant, cles, "fixe")
    fixe_apres = moyennes_par_groupe(apres, cles, "fixe")
    variable_apres = moyennes_par_groupe(apres, cles, "variable")

    t = pd.DataFrame({
        "nb_femmes": fixe_apres["size_F"], "nb_hommes": fixe_apres["size_H"],
        "ecart_fixe_avant": ecart(fixe_avant["mean_H"], fixe_avant["mean_F"]),
        "ecart_fixe_apres": ecart(fixe_apres["mean_H"], fixe_apres["mean_F"]),
        "ecart_variable_apres": ecart(variable_apres["mean_H"], variable_apres["mean_F"]),
    })
    t["a_justifier"] = t["ecart_fixe_apres"] >= SEUIL_ECART

    taux = apres.groupby(cles)[TAUX_CAMPAGNE].first()
    cible = (1 - SEUIL_ECART + 0.001) * fixe_apres["mean_H"]  # 4,9 % : juste sous le seuil
    manque = (cible - fixe_apres["mean_F"]).clip(lower=0) * fixe_apres["size_F"]
    t["cout_correction_eur"] = (manque / taux).where(t["a_justifier"], 0)
    return t.reset_index()
