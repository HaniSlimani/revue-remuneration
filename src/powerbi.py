"""
Tables du tableau de bord Power BI : un schéma en étoile avec deux tables de faits,
les salariés à charger et les anomalies, reliées aux pays et aux postes.
"""

import pandas as pd

from src.config import (
    BUDGET_MARCHE, GRADES, INFLATION, METIERS, PPA, TAUX_CAMPAGNE, TAUX_PRECEDENT, TOLERANCE_MATRICE,
)

PAYS_INCONNU = "Inconnu"


def table_postes():
    """Un poste = un grade et un métier. L'ordre sert à trier les grades du plus bas au plus haut."""
    postes = pd.DataFrame([(m, g, o) for o, g in enumerate(GRADES, 1) for m in METIERS],
                          columns=["metier", "grade", "ordre_grade"])
    postes["poste"] = postes["grade"] + " - " + postes["metier"]
    postes.insert(0, "id_poste", range(1, len(postes) + 1))
    return postes


def table_pays(pays):
    """
    Noms sans année : les mesures du tableau de bord restent valables d'une campagne à l'autre.
    La ligne "Inconnu" sert aux propositions reçues pour un matricule absent des données RH.
    """
    noms = {TAUX_PRECEDENT: "taux_precedent", TAUX_CAMPAGNE: "taux_campagne", INFLATION: "inflation",
            BUDGET_MARCHE: "budget_marche", PPA: "ppa"}
    table = pays.rename(columns=noms)[["pays", "ville", "devise", *noms.values()]]
    table = pd.concat([table, pd.DataFrame({"pays": [PAYS_INCONNU]})], ignore_index=True)
    table.insert(1, "ordre_pays", range(1, len(table) + 1))
    return table


def table_salaries(valides, postes):
    """Une ligne par salarié à charger, montants en euros au taux de la campagne."""
    v = valides.merge(postes[["id_poste", "metier", "grade"]], on=["metier", "grade"], validate="many_to_one")
    taux = v[TAUX_CAMPAGNE]
    return pd.DataFrame({
        "matricule": v["matricule"], "pays": v["pays"], "id_poste": v["id_poste"], "sexe": v["sexe"],
        "tranche_age": v["tranche_age"], "manager": v["manager"], "note": v["note"].astype(int), "zone": v["zone"],
        "compa_ratio": v["compa_ratio"], "augmentation": v["augmentation"], "repere": v["guide"],
        "hors_matrice": ((v["augmentation"] - v["guide"]).abs().round(4) > TOLERANCE_MATRICE).astype(int),
        "salaire_eur": v["salaire_fixe_eur"],
        "augmentation_eur": v["cout_augmentation_eur"],
        "budget_eur": v["salaire_fixe_eur"] * v["budget_augmentation"],
        "fixe_etp_avant_eur": v["salaire_etp"] / taux,
        "fixe_etp_apres_eur": v["nouveau_salaire"] / v["taux_activite"] / taux,
        "variable_propose_eur": v["variable_propose_eur"],
    }).sort_values("matricule")


def exporter_powerbi(valides, anomalies, pays, dossier):
    dossier.mkdir(parents=True, exist_ok=True)
    postes = table_postes()
    tables = {"fait_salaries": table_salaries(valides, postes), "fait_anomalies": anomalies.fillna({"pays": PAYS_INCONNU}),
              "dim_pays": table_pays(pays), "dim_poste": postes}
    for nom, table in tables.items():
        table.round(6).to_csv(dossier / f"{nom}.csv", index=False, encoding="utf-8")
