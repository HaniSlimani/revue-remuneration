"""
Contrôles de la table fusionnée.

Chaque anomalie donne une ligne : le salarié, le problème, la gravité et la personne
qui doit corriger. Une ligne avec une anomalie bloquante ne part pas dans le fichier à charger.
"""

import numpy as np
import pandas as pd

from src.config import PLAFOND_VARIABLE, TOLERANCE_MATRICE

COLONNES = ["matricule", "pays", "manager", "anomalie", "gravite", "a_traiter_par", "detail"]


def nombre(x):
    return f"{x:,.0f}".replace(",", " ")


def _lignes(table, masque, anomalie, gravite, responsable, detail):
    choisies = table[masque]
    return pd.DataFrame({
        "matricule": choisies["matricule"], "pays": choisies["pays"], "manager": choisies["manager"],
        "anomalie": anomalie, "gravite": gravite, "a_traiter_par": responsable,
        "detail": [detail(ligne) for ligne in choisies.itertuples()],
    }, columns=COLONNES)


def salaire_minimum_annuel(table):
    """Minimum légal du pays sur une année à temps plein (vide s'il n'y en a pas)."""
    return table["minimum_horaire"] * table["heures_par_an"]


def montant_anormal(table):
    """Un zéro en trop ou en moins sort largement de la fourchette, une vraie exception non. Vide = anormal."""
    return ~table["salaire_etp"].between(0.5 * table["minimum"], 1.5 * table["maximum"])


def controler_salaries(table):
    """Contrôles sur les données elles-mêmes, avant tout calcul de campagne."""
    # tout ce qui n'est pas "Sorti" est contrôlé : un statut inconnu ne doit pas faire disparaître un salarié
    present = table["statut"] != "Sorti"
    sans_fourchette = table["milieu"].isna()
    anormal = ~sans_fourchette & montant_anormal(table)
    regles = [
        (~present & table["dans_propositions"], "salarié sorti", "bloquante", "Manager",
         lambda s: "proposition reçue pour un salarié qui a quitté la banque"),
        (present & (table["statut"] != "Actif"), "statut inconnu", "bloquante", "RH du pays",
         lambda s: f"statut « {s.statut} »"),
        (present & sans_fourchette, "poste sans fourchette", "bloquante", "Équipe rémunération",
         lambda s: f"{s.pays}, {s.metier}, {s.grade} : absent de la grille"),
        (present & table["devise_pays"].notna() & (table["devise"] != table["devise_pays"]), "devise incohérente",
         "bloquante", "RH du pays", lambda s: f"{s.devise} au lieu de {s.devise_pays}"),
        (present & anormal, "montant anormal", "bloquante", "RH du pays",
         lambda s: "salaire vide" if pd.isna(s.salaire_etp) else
         f"salaire de {nombre(s.salaire_etp)} pour une fourchette de {nombre(s.minimum)} à {nombre(s.maximum)}"),
        (present & ~anormal & (table["salaire_etp"] < salaire_minimum_annuel(table)), "sous le minimum légal",
         "bloquante", "RH du pays", lambda s: f"salaire de {nombre(s.salaire_etp)} à temps plein"),
        (present & ~table["dans_variable"], "absent de l'extraction variable", "bloquante", "Équipe rémunération",
         lambda s: "ni variable de l'an dernier ni note"),
        (present & table["dans_variable"] & ~table["note"].isin([1, 2, 3, 4, 5]), "note manquante", "bloquante",
         "Manager", lambda s: "pas de note, donc pas de repère dans la matrice" if pd.isna(s.note)
         else f"note {s.note:.0f} hors de l'échelle"),
        (present & table[["augmentation", "variable_propose"]].isna().any(axis=1), "proposition manquante",
         "bloquante", "Manager",
         lambda s: "augmentation ou variable vide" if s.dans_propositions else "aucune proposition reçue"),
        (present & ~anormal & (table["variable_propose"] > PLAFOND_VARIABLE * table["salaire_fixe"]),
         "variable au-dessus du plafond", "bloquante", "Manager",
         lambda s: f"variable égal à {s.variable_propose / s.salaire_fixe:.1f} fois le fixe".replace(".", ",")),
    ]
    return pd.concat([_lignes(table, *regle) for regle in regles], ignore_index=True)


def controler_inconnus(propositions, rh):
    """Propositions dont le matricule n'existe pas dans les données RH."""
    inconnus = propositions[~propositions["matricule"].isin(rh["matricule"])]
    return pd.DataFrame({
        "matricule": inconnus["matricule"], "pays": None, "manager": None, "anomalie": "matricule inconnu",
        "gravite": "bloquante", "a_traiter_par": "Équipe rémunération", "detail": "absent des données RH",
    }, columns=COLONNES)


def signaler_doublons(doublons):
    return pd.DataFrame({
        "matricule": doublons["matricule"], "pays": doublons["pays"], "manager": doublons["manager"],
        "anomalie": "doublon", "gravite": "corrigée", "a_traiter_par": "RH du pays",
        "detail": "ligne du " + doublons["date_effet"].dt.strftime("%d/%m/%Y") + " écartée, la plus récente est gardée",
    }, columns=COLONNES)


def controler_matrice(table):
    """Propositions trop loin de la matrice : pas une erreur, mais le manager doit justifier."""
    ecart = (table["augmentation"] - table["guide"]).round(4)
    return _lignes(
        table, ecart.abs() > TOLERANCE_MATRICE, "hors matrice", "à justifier", "Manager",
        lambda s: f"{100 * s.augmentation:.1f} % proposé, repère de {100 * s.guide:.1f} %".replace(".", ","),
    )


def verifier_totaux(nb_lignes_rh, doublons, table, valides, anomalies, pays):
    """
    Rapprochement : chaque ligne reçue doit être expliquée.
    lignes RH = doublons + sortis + lignes bloquées + lignes à charger
    """
    absents = sorted(set(pays["pays"]) - set(valides["pays"]))
    if absents:
        raise ValueError(f"Aucune ligne à charger pour : {', '.join(absents)}. L'extraction est-elle complète ?")
    sorti = table["statut"] == "Sorti"
    bloquees = anomalies.loc[anomalies["gravite"] == "bloquante", "matricule"]
    sortis, actifs_bloques = sorti.sum(), (~sorti & table["matricule"].isin(bloquees)).sum()
    total = len(doublons) + sortis + actifs_bloques + len(valides)
    if total != nb_lignes_rh:
        raise ValueError(f"{nb_lignes_rh} lignes RH reçues, mais {total} expliquées")
    if not np.isfinite(valides[["salaire_fixe", "augmentation", "variable_propose"]]).all().all():
        raise ValueError("Une ligne à charger contient un montant vide")
    return {"lignes RH": nb_lignes_rh, "doublons": len(doublons), "sortis": int(sortis),
            "bloquées": int(actifs_bloques), "à charger": len(valides)}
