"""
Fabrique les trois extractions de la campagne pour une banque fictive.

Les salariés, les salaires, les primes, les notes et les fourchettes sont inventés.
Seuls les chiffres par pays (change, inflation, salaire minimum...) sont réels :
ils sont dans donnees/referentiels/pays.csv.

Des erreurs sont semées exprès dans les fichiers. La liste exacte est écrite dans
donnees/corrige/erreurs_semees.csv, et les tests vérifient qu'on les retrouve toutes.

    python generer_donnees.py
"""

import numpy as np
import pandas as pd

from src.config import (
    DOSSIER_CORRIGE, DOSSIER_EXTRACTIONS, DOSSIER_REFERENTIELS, GRADES, LIMITE_ZONE_BASSE,
    LIMITE_ZONE_HAUTE, METIERS, TRANCHES_AGE, lire_referentiel,
)

GRAINE = 2027

EFFECTIFS = {"France": 1000, "Royaume-Uni": 350, "États-Unis": 280, "Singapour": 210, "Japon": 160}
NB_SORTIS = 45
TAILLE_EQUIPE = 12

PART_GRADES = [0.24, 0.30, 0.26, 0.14, 0.06]
PART_METIERS = [0.22, 0.28, 0.22, 0.28]

# part de femmes par métier, puis correction par grade (moins de femmes en haut de l'échelle)
PART_FEMMES = {"Marchés": 0.28, "Financements": 0.42, "Risques et conformité": 0.50, "Fonctions support": 0.60}
CORRECTION_GRADE = {"Analyste": 1.05, "Associé": 1.00, "VP": 0.92, "Directeur": 0.75, "MD": 0.55}

PART_AGES = {
    "Analyste": [0.75, 0.20, 0.04, 0.01],
    "Associé": [0.30, 0.55, 0.12, 0.03],
    "VP": [0.03, 0.50, 0.35, 0.12],
    "Directeur": [0.00, 0.18, 0.50, 0.32],
    "MD": [0.00, 0.05, 0.45, 0.50],
}

# milieu de la fourchette de salaire par grade, en monnaie locale
MILIEUX = {
    "France": [52_000, 70_000, 98_000, 140_000, 210_000],
    "Royaume-Uni": [50_000, 72_000, 105_000, 150_000, 230_000],
    "États-Unis": [95_000, 130_000, 180_000, 240_000, 340_000],
    "Singapour": [80_000, 120_000, 175_000, 245_000, 360_000],
    "Japon": [8_000_000, 11_500_000, 16_500_000, 23_000_000, 34_000_000],
}
COEFFICIENT_METIER = {"Marchés": 1.10, "Financements": 1.05, "Risques et conformité": 0.95, "Fonctions support": 0.88}

# variable cible, en part du fixe
VARIABLE_GRADE = {"Analyste": 0.08, "Associé": 0.18, "VP": 0.32, "Directeur": 0.50, "MD": 0.80}
VARIABLE_METIER = {"Marchés": 1.5, "Financements": 1.1, "Risques et conformité": 0.6, "Fonctions support": 0.45}
VARIABLE_NOTE = {1: 0.0, 2: 0.4, 3: 1.0, 4: 1.35, 5: 1.8}

PART_NOTES = [0.02, 0.10, 0.52, 0.28, 0.08]

# nombre d'erreurs semées par type
NB_ERREURS = {
    "doublon": 12,
    "devise incohérente": 8,
    "montant anormal": 10,
    "absent de l'extraction variable": 9,
    "note manquante": 15,
    "proposition manquante": 14,
    "variable au-dessus du plafond": 7,
    "hors matrice": 18,
    "salarié sorti": 11,
    "matricule inconnu": 6,
}


def pas_arrondi(devise):
    """On arrondit à 100 près, et à 10 000 près pour le yen."""
    return np.where(devise == "JPY", 10_000, 100)


def creer_fourchettes(pays):
    lignes = []
    for p, devise in zip(pays["pays"], pays["devise"]):
        for metier in METIERS:
            for grade, milieu in zip(GRADES, MILIEUX[p]):
                milieu = milieu * COEFFICIENT_METIER[metier]
                lignes.append([p, metier, grade, devise, 0.8 * milieu, milieu, 1.2 * milieu])
    colonnes = ["pays", "metier", "grade", "devise", "minimum", "milieu", "maximum"]
    fourchettes = pd.DataFrame(lignes, columns=colonnes)
    fourchettes[["minimum", "milieu", "maximum"]] = fourchettes[["minimum", "milieu", "maximum"]].round(0)
    return fourchettes


def creer_salaries(alea, fourchettes, pays):
    """Une ligne par salarié, sans aucune erreur."""
    noms_pays = np.repeat(list(EFFECTIFS), list(EFFECTIFS.values()))
    noms_pays = np.append(noms_pays, alea.choice(list(EFFECTIFS), NB_SORTIS, p=np.array(list(EFFECTIFS.values())) / 2000))
    n = len(noms_pays)

    df = pd.DataFrame({
        "matricule": alea.choice(np.arange(1_000, 100_000), n, replace=False),
        "pays": noms_pays,
        "metier": alea.choice(METIERS, n, p=PART_METIERS),
        "grade": alea.choice(GRADES, n, p=PART_GRADES),
        "statut": np.where(np.arange(n) < n - NB_SORTIS, "Actif", "Sorti"),
        "note": alea.choice([1, 2, 3, 4, 5], n, p=PART_NOTES),
    })
    df["matricule"] = df["matricule"].astype(str).str.zfill(6)

    proba_femme = df["metier"].map(PART_FEMMES) * df["grade"].map(CORRECTION_GRADE)
    df["sexe"] = np.where(alea.random(n) < proba_femme, "F", "H")
    df["tranche_age"] = [alea.choice(TRANCHES_AGE, p=PART_AGES[g]) for g in df["grade"]]

    # temps partiel : 12 % des femmes, 3 % des hommes
    partiel = alea.random(n) < np.where(df["sexe"] == "F", 0.12, 0.03)
    df["taux_activite"] = np.where(partiel, alea.choice([0.8, 0.9], n), 1.0)

    df = df.merge(fourchettes, on=["pays", "metier", "grade"], how="left")

    # position dans la fourchette, avec un écart F/H inexpliqué plus fort sur les marchés et en haut de l'échelle
    malus = 0.01 + 0.02 * (df["metier"] == "Marchés") + 0.02 * df["grade"].isin(["Directeur", "MD"])
    position = alea.normal(0.98, 0.075, n).clip(0.82, 1.18) - np.where(df["sexe"] == "F", malus, 0)
    pas = pas_arrondi(df["devise"])
    df["salaire_etp"] = (df["milieu"] * position / pas).round() * pas
    df["salaire_fixe"] = (df["salaire_etp"] * df["taux_activite"]).round(0)
    df["compa_ratio"] = df["salaire_etp"] / df["milieu"]

    # une équipe = une douzaine de personnes du même pays et du même métier
    df["rang"] = df.groupby(["pays", "metier"]).cumcount() // TAILLE_EQUIPE
    df["manager"] = "M" + (df.groupby(["pays", "metier", "rang"]).ngroup() + 1).astype(str).str.zfill(3)
    return df


def calculer_variable(alea, df, evolution):
    part = (
        df["grade"].map(VARIABLE_GRADE) * df["metier"].map(VARIABLE_METIER) * df["note"].map(VARIABLE_NOTE)
        * alea.lognormal(0, 0.15, len(df)) * np.where(df["sexe"] == "F", 0.95, 1.0) * evolution
    ).clip(upper=1.9)  # on reste sous le plafond, sauf erreur semée plus bas
    pas = pas_arrondi(df["devise"])
    return (df["salaire_fixe"] * part / pas).round() * pas


def proposer_augmentation(alea, df, matrice):
    """Le manager part de la matrice, avec ses habitudes et un léger biais F/H."""
    zone = np.select([df["compa_ratio"] < LIMITE_ZONE_BASSE, df["compa_ratio"] >= LIMITE_ZONE_HAUTE],
                     ["basse", "haute"], "milieu")
    guide = np.array([matrice.loc[n, z] for n, z in zip(df["note"], zone)])
    habitude = pd.Series(alea.normal(-0.001, 0.0045, df["manager"].nunique()), index=df["manager"].unique())
    ecart = df["manager"].map(habitude) + alea.normal(0, 0.003, len(df)) - np.where(df["sexe"] == "F", 0.002, 0)
    ecart = ecart.clip(-0.014, 0.014)  # une proposition normale reste dans la tolérance
    proposition = np.where(guide == 0, 0, guide + ecart)
    return guide, np.round(proposition.clip(min=0), 3)


def semer_erreurs(alea, df):
    """Choisit au hasard les salariés touchés : une seule erreur par personne."""
    actifs = df.index[df["statut"] == "Actif"]
    hors_france = df.index[(df["statut"] == "Actif") & (df["pays"] != "France")]
    sortis = df.index[df["statut"] == "Sorti"]

    choisis = {"devise incohérente": alea.choice(hors_france, NB_ERREURS["devise incohérente"], replace=False)}
    libres = alea.permutation(actifs.difference(choisis["devise incohérente"]))
    debut = 0
    for nom in ["doublon", "montant anormal", "absent de l'extraction variable", "note manquante",
                "proposition manquante", "variable au-dessus du plafond", "hors matrice"]:
        choisis[nom] = libres[debut:debut + NB_ERREURS[nom]]
        debut += NB_ERREURS[nom]
    choisis["salarié sorti"] = alea.choice(sortis, NB_ERREURS["salarié sorti"], replace=False)
    return choisis


def main():
    alea = np.random.default_rng(GRAINE)
    pays = lire_referentiel("pays")
    matrice = lire_referentiel("matrice_augmentation").set_index("note")

    fourchettes = creer_fourchettes(pays)
    df = creer_salaries(alea, fourchettes, pays)
    df["variable_precedent"] = calculer_variable(alea, df, evolution=1.0)
    df["variable_propose"] = calculer_variable(alea, df, evolution=1.03)
    guide, df["augmentation"] = proposer_augmentation(alea, df, matrice)

    # ---- erreurs semées ----
    choisis = semer_erreurs(alea, df)
    lignes_corrige = [(df.loc[i, "matricule"], nom) for nom, index in choisis.items() for i in index]

    ancienne_position = df.loc[choisis["doublon"]].copy()  # la ligne d'avant un changement de poste
    ancienne_position["salaire_fixe"] = (ancienne_position["salaire_fixe"] * alea.uniform(0.88, 0.96, len(ancienne_position))).round(0)

    df["devise_saisie"] = df["devise"]
    df.loc[choisis["devise incohérente"], "devise_saisie"] = "EUR"
    ancienne_position["devise_saisie"] = ancienne_position["devise"]

    fois_dix, divise_par_dix = np.array_split(choisis["montant anormal"], 2)
    df.loc[fois_dix, "salaire_fixe"] *= 10
    df.loc[divise_par_dix, "salaire_fixe"] = (df.loc[divise_par_dix, "salaire_fixe"] / 10).round(0)

    plafond = choisis["variable au-dessus du plafond"]
    df.loc[plafond, "variable_propose"] = (df.loc[plafond, "salaire_fixe"] * alea.uniform(2.1, 2.8, len(plafond))).round(0)

    hors = choisis["hors matrice"]
    df.loc[hors, "augmentation"] = np.round(guide[hors] + alea.uniform(0.025, 0.055, len(hors)), 3)

    # ---- extraction 1 : données RH, format français ----
    df["date_effet"] = pd.to_datetime("2026-01-01") + pd.to_timedelta(alea.integers(0, 330, len(df)), unit="D")
    ancienne_position["date_effet"] = df.loc[choisis["doublon"], "date_effet"] - pd.Timedelta(days=400)
    rh = pd.concat([df, ancienne_position])
    rh = rh[["matricule", "pays", "metier", "grade", "sexe", "tranche_age", "manager", "devise_saisie",
             "salaire_fixe", "taux_activite", "statut", "date_effet"]].rename(columns={"devise_saisie": "devise"})
    rh["date_effet"] = rh["date_effet"].dt.strftime("%d/%m/%Y")

    # ---- extraction 2 : variable de l'an dernier et note, format de l'outil international ----
    variable = df.drop(choisis["absent de l'extraction variable"])
    variable = variable[["matricule", "devise", "variable_precedent", "note"]].copy()
    variable["note"] = variable["note"].astype("Int64")
    variable.loc[choisis["note manquante"], "note"] = pd.NA
    variable.columns = ["employee_id", "currency", "last_year_bonus", "performance_rating"]

    # ---- extraction 3 : fichiers des managers, passés par Excel (zéros en tête perdus, « 3,5 % » en texte) ----
    avec_proposition = (df["statut"] == "Actif") | df.index.isin(choisis["salarié sorti"])
    propositions = df[avec_proposition].drop(choisis["proposition manquante"])
    propositions = propositions[["matricule", "augmentation", "variable_propose"]].copy()
    inconnus = alea.choice(np.arange(100_000, 110_000), NB_ERREURS["matricule inconnu"], replace=False).astype(str)
    lignes_corrige += [(m, "matricule inconnu") for m in inconnus]
    propositions = pd.concat([propositions, pd.DataFrame({
        "matricule": inconnus, "augmentation": 0.03, "variable_propose": 10_000.0})])
    propositions["matricule"] = propositions["matricule"].str.lstrip("0")
    propositions["augmentation"] = (propositions["augmentation"] * 100).map(lambda x: f"{x:.1f} %".replace(".", ","))
    propositions.columns = ["Matricule", "Augmentation proposée", "Variable proposé"]

    # ---- écriture, dans le désordre comme dans de vrais fichiers ----
    francais = {"sep": ";", "decimal": ",", "encoding": "utf-8-sig", "index": False}
    rh.sample(frac=1, random_state=GRAINE).to_csv(DOSSIER_EXTRACTIONS / "extraction_rh.csv", **francais)
    variable.sample(frac=1, random_state=GRAINE + 1).to_csv(DOSSIER_EXTRACTIONS / "extraction_variable.csv", index=False)
    propositions.sample(frac=1, random_state=GRAINE + 2).to_csv(DOSSIER_EXTRACTIONS / "propositions_managers.csv", **francais)
    fourchettes.to_csv(DOSSIER_REFERENTIELS / "fourchettes.csv", **francais)
    pd.DataFrame(lignes_corrige, columns=["matricule", "anomalie"]).to_csv(
        DOSSIER_CORRIGE / "erreurs_semees.csv", **francais)

    print(f"{len(rh)} lignes RH, {len(variable)} lignes de variable, {len(propositions)} propositions")
    print(f"{len(lignes_corrige)} erreurs semées")


if __name__ == "__main__":
    main()
