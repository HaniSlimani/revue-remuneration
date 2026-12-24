"""Chemins et réglages communs à tout le projet."""

from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
DOSSIER_EXTRACTIONS = RACINE / "donnees" / "extractions"
DOSSIER_REFERENTIELS = RACINE / "donnees" / "referentiels"
DOSSIER_CORRIGE = RACINE / "donnees" / "corrige"
DOSSIER_SORTIES = RACINE / "sorties"

GRADES = ["Analyste", "Associé", "VP", "Directeur", "MD"]
METIERS = ["Marchés", "Financements", "Risques et conformité", "Fonctions support"]
TRANCHES_AGE = ["Moins de 30 ans", "30 à 39 ans", "40 à 49 ans", "50 ans et plus"]

# à changer chaque année, avec les nouvelles colonnes de pays.csv
DATE_EFFET = "2027-01-01"
TAUX_CAMPAGNE = "taux_24_12_2026"   # figé pour toute la campagne
TAUX_PRECEDENT = "taux_31_12_2025"  # sert seulement à mesurer l'effet du change
INFLATION = "inflation_2027"
BUDGET_MARCHE = "budget_marche_2027"
PPA = "ppa_2026"

# zones de la matrice : bas de fourchette sous 0,90, haut de fourchette à partir de 1,10
LIMITE_ZONE_BASSE = 0.90
LIMITE_ZONE_HAUTE = 1.10

TOLERANCE_MATRICE = 0.015  # au-delà de 1,5 point d'écart avec la matrice, le manager justifie
PLAFOND_VARIABLE = 2.0     # plafond européen des banques : deux fois le fixe, avec l'accord des actionnaires
SEUIL_ECART = 0.05         # seuil de 5 % de la directive sur la transparence des salaires
EFFECTIF_MINI = 3          # au moins 3 femmes et 3 hommes pour comparer un groupe


def lire_referentiel(nom):
    return pd.read_csv(DOSSIER_REFERENTIELS / f"{nom}.csv", sep=";", decimal=",", encoding="utf-8-sig")
