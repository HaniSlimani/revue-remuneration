"""
Lance toute la chaîne : lecture, fusion, contrôles, campagne, comparaison entre pays, écarts F/H.

    python generer_donnees.py   # pour recréer les données fictives
    python pipeline.py
"""

import pandas as pd

from src.campagne import ajouter_guide, calculer_compa_ratio, calculer_couts, suivre_budgets
from src.config import BUDGET_MARCHE, DATE_EFFET, DOSSIER_EXTRACTIONS, DOSSIER_SORTIES, lire_referentiel
from src.controles import (
    controler_inconnus, controler_matrice, controler_salaries, signaler_doublons, verifier_totaux,
)
from src.equite import ecarts_par_categorie, indicateur_index, preparer, sept_indicateurs
from src.fusion import ajouter_referentiels, fusionner, lire_propositions, lire_rh, lire_variable, retirer_doublons
from src.graphiques import graphique_effet_change, graphique_gain_reel
from src.international import comparer_niveaux, comparer_pays, equivalences, repartir_budget
from src.powerbi import exporter_powerbi


def calculer(dossier=DOSSIER_EXTRACTIONS):
    """Fait tous les calculs et renvoie les tableaux, sans rien écrire."""
    pays, fourchettes = lire_referentiel("pays"), lire_referentiel("fourchettes")
    matrice, budgets = lire_referentiel("matrice_augmentation"), lire_referentiel("budgets")

    # 1. fusion des trois extractions
    rh_brut = lire_rh(dossier / "extraction_rh.csv")
    variable = lire_variable(dossier / "extraction_variable.csv")
    propositions = lire_propositions(dossier / "propositions_managers.csv")
    rh, doublons = retirer_doublons(rh_brut)
    table = ajouter_referentiels(fusionner(rh, variable, propositions), pays, fourchettes, budgets)
    table = calculer_compa_ratio(table)

    # 2. contrôles : une ligne bloquée n'entre dans aucun calcul
    anomalies = pd.concat(
        [signaler_doublons(doublons), controler_inconnus(propositions, rh), controler_salaries(table)],
        ignore_index=True,
    )
    bloquees = anomalies.loc[anomalies["gravite"] == "bloquante", "matricule"]
    valides = table[(table["statut"] == "Actif") & ~table["matricule"].isin(bloquees)]

    # 3. campagne
    valides = calculer_couts(ajouter_guide(valides, matrice))
    anomalies = pd.concat([anomalies, controler_matrice(valides)], ignore_index=True)
    totaux = verifier_totaux(len(rh_brut), doublons, table, valides, anomalies, pays)

    # 4. comparaison entre pays
    comparaison = comparer_pays(valides, pays)

    # 5. écarts femmes-hommes, avant la campagne puis avec les propositions
    moments = {moment: preparer(valides, moment) for moment in ("avant", "après")}
    indicateurs = pd.DataFrame([
        {"pays": p, "moment": moment, "indicateur": nom, "valeur": valeur}
        for moment, df in moments.items() for p in pays["pays"]
        for nom, valeur in sept_indicateurs(df[df["pays"] == p]).items()
    ])
    index_france = {moment: indicateur_index(df[df["pays"] == "France"]) for moment, df in moments.items()}

    return {
        "valides": valides, "anomalies": anomalies, "totaux": totaux, "pays": pays,
        "budgets": suivre_budgets(valides),
        "comparaison_pays": comparaison,
        "equivalences": equivalences(pays),
        "repartition_budget": repartir_budget(comparaison),
        "niveaux": comparer_niveaux(fourchettes, pays),
        "indicateurs_fh": indicateurs,
        "categories_fh": ecarts_par_categorie(moments["avant"], moments["après"]),
        "index_france": index_france,
    }


def fichier_a_charger(valides):
    """Le fichier final, au format de l'outil : une ligne par salarié sans anomalie bloquante."""
    return pd.DataFrame({
        "employee_id": valides["matricule"],
        "currency": valides["devise"],
        "new_base_salary": valides["nouveau_salaire"].astype(int),
        "increase_pct": (valides["augmentation"] * 100).round(1),
        "bonus": valides["variable_propose"].astype(int),
        "effective_date": DATE_EFFET,
    }).sort_values("employee_id")


def exporter(resultats, dossier=DOSSIER_SORTIES):
    (dossier / "figures").mkdir(parents=True, exist_ok=True)
    fichier_a_charger(resultats["valides"]).to_csv(dossier / "fichier_a_charger.csv", index=False)
    noms = {
        "anomalies": "anomalies", "budgets": "suivi_budgets", "comparaison_pays": "comparaison_pays",
        "equivalences": "equivalences_3_pourcent", "repartition_budget": "repartition_budget",
        "niveaux": "niveaux_par_pays", "indicateurs_fh": "ecarts_fh_indicateurs", "categories_fh": "ecarts_fh_categories",
    }
    for cle, nom in noms.items():
        resultats[cle].round(5).to_csv(dossier / f"{nom}.csv", sep=";", decimal=",", encoding="utf-8-sig", index=False)
    exporter_powerbi(resultats["valides"], resultats["anomalies"], resultats["pays"], dossier / "powerbi")
    for langue in ("fr", "en"):
        graphique_gain_reel(resultats["repartition_budget"], dossier / "figures" / f"gain_reel_{langue}.png", langue)
        graphique_effet_change(resultats["comparaison_pays"], dossier / "figures" / f"effet_change_{langue}.png", langue)


def afficher(r):
    def pct(x):
        return f"{100 * x:.1f} %".replace(".", ",")

    def euros(x):
        return f"{x:,.0f} €".replace(",", " ")

    print("Lignes RH : " + ", ".join(f"{nom} {n}" for nom, n in r["totaux"].items()))
    for (anomalie, gravite), n in r["anomalies"].groupby(["anomalie", "gravite"]).size().items():
        print(f"  {n:>3}  {anomalie} ({gravite})")

    b = r["budgets"]
    print(f"\nBudget : {euros(b['cout_eur'].sum())} proposés pour {euros(b['budget_eur'].sum())} "
          f"({pct(b['cout_eur'].sum() / b['budget_eur'].sum())}), "
          f"{b['depasse'].sum()} managers sur {len(b)} dépassent leur enveloppe")

    print("\nPays            propose   réel   marché   effet change   même gain pour tous")
    for c, rep in zip(r["comparaison_pays"].itertuples(), r["repartition_budget"].itertuples()):
        print(f"{c.pays:<14}{pct(c.augmentation_moyenne):>9}{pct(c.augmentation_reelle):>8}{pct(getattr(c, BUDGET_MARCHE)):>8}"
              f"{euros(c.effet_change_eur):>15}{pct(rep.budget_ajuste):>14}")

    c = r["categories_fh"]
    print(f"\nÉcarts F/H : {c['a_justifier'].sum()} catégories sur {len(c)} à 5 % ou plus, "
          f"{euros(c['cout_correction_eur'].sum())} pour les ramener sous le seuil")
    (avant, points_avant), (apres, points_apres) = r["index_france"]["avant"], r["index_france"]["après"]
    print(f"Index France, indicateur 1 : {avant} % soit {points_avant}/40 avant la campagne, "
          f"{apres} % soit {points_apres}/40 avec les propositions".replace(".", ","))


def main():
    resultats = calculer()
    exporter(resultats)
    afficher(resultats)


if __name__ == "__main__":
    main()
