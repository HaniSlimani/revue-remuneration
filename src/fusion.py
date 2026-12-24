"""Lecture des trois extractions et fusion en une seule table : une ligne par salarié."""

import pandas as pd

FORMAT_FRANCAIS = {"sep": ";", "decimal": ",", "encoding": "utf-8-sig"}


def normaliser_matricule(serie):
    """Excel supprime les zéros en tête : 1234 redevient 001234."""
    return serie.astype(str).str.strip().str.zfill(6)


def lire_rh(chemin):
    rh = pd.read_csv(chemin, dtype={"matricule": str}, **FORMAT_FRANCAIS)
    rh["matricule"] = normaliser_matricule(rh["matricule"])
    rh["date_effet"] = pd.to_datetime(rh["date_effet"], format="%d/%m/%Y")
    return rh


def lire_variable(chemin):
    variable = pd.read_csv(chemin, dtype={"employee_id": str})
    variable.columns = ["matricule", "devise_outil", "variable_precedent", "note"]
    variable["matricule"] = normaliser_matricule(variable["matricule"])
    return variable


def lire_propositions(chemin):
    propositions = pd.read_csv(chemin, dtype={"Matricule": str}, **FORMAT_FRANCAIS)
    propositions.columns = ["matricule", "augmentation", "variable_propose"]
    propositions["matricule"] = normaliser_matricule(propositions["matricule"])
    # "3,5 %" devient 0.035
    texte = propositions["augmentation"].str.replace("%", "").str.replace(",", ".").str.strip()
    propositions["augmentation"] = texte.astype(float) / 100
    return propositions


def retirer_doublons(rh):
    """Un salarié présent deux fois a changé de poste : on garde la ligne la plus récente."""
    rh = rh.sort_values(["matricule", "date_effet"])
    ancienne = rh.duplicated("matricule", keep="last")
    return rh[~ancienne].reset_index(drop=True), rh[ancienne].reset_index(drop=True)


def fusionner(rh, variable, propositions):
    """
    Part des données RH et ajoute les deux autres extractions.
    validate="one_to_one" fait planter la fusion si un matricule est en double,
    au lieu de multiplier les lignes en silence.
    """
    table = rh.merge(variable, on="matricule", how="left", validate="one_to_one", indicator="dans_variable")
    table = table.merge(propositions, on="matricule", how="left", validate="one_to_one", indicator="dans_propositions")
    table["dans_variable"] = table["dans_variable"] == "both"
    table["dans_propositions"] = table["dans_propositions"] == "both"
    return table


def ajouter_referentiels(table, pays, fourchettes, budgets):
    """Ajoute la fourchette du poste, la devise attendue, les taux et le budget du pays."""
    table = table.merge(
        fourchettes.drop(columns="devise"), on=["pays", "metier", "grade"], how="left", validate="many_to_one"
    )
    table = table.merge(
        pays.rename(columns={"devise": "devise_pays"}), on="pays", how="left", validate="many_to_one"
    )
    return table.merge(budgets, on="pays", how="left", validate="many_to_one")
