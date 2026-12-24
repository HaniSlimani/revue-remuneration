"""
Comparaison entre pays : une augmentation de 3 % n'a pas la même valeur partout.

Trois effets à ne pas mélanger :
- l'inflation, qui mange une partie de l'augmentation ;
- le taux de change, qui fait bouger la masse salariale en euros sans que personne soit augmenté ;
- le niveau des prix, qui change ce qu'on peut acheter avec un salaire.
"""

from src.config import BUDGET_MARCHE, INFLATION, PPA, TAUX_CAMPAGNE, TAUX_PRECEDENT


def augmentation_reelle(nominale, inflation):
    """Ce qui reste d'une augmentation une fois l'inflation passée."""
    return (1 + nominale) / (1 + inflation) - 1


def augmentation_equivalente(nominale, inflation_depart, inflation_arrivee):
    """Augmentation à donner dans le pays d'arrivée pour offrir le même gain de pouvoir d'achat."""
    return (1 + augmentation_reelle(nominale, inflation_depart)) * (1 + inflation_arrivee) - 1


def comparer_pays(valides, pays):
    """Une ligne par pays : augmentation, inflation, marché, effet du change, salaire minimum."""
    par_pays = valides.groupby("pays", as_index=False).agg(
        effectif=("matricule", "size"),
        masse_locale=("salaire_fixe", "sum"),
        cout_local=("cout_augmentation", "sum"),
        plus_bas_salaire=("salaire_etp", "min"),
    )
    t = pays.merge(par_pays, on="pays", validate="one_to_one")

    t["augmentation_moyenne"] = t["cout_local"] / t["masse_locale"]
    t["augmentation_reelle"] = augmentation_reelle(t["augmentation_moyenne"], t[INFLATION])
    t["ecart_au_marche"] = t["augmentation_moyenne"] - t[BUDGET_MARCHE]

    # la masse salariale en euros bouge à cause du change et à cause des augmentations
    t["masse_eur_ancien_taux"] = t["masse_locale"] / t[TAUX_PRECEDENT]
    t["masse_eur"] = t["masse_locale"] / t[TAUX_CAMPAGNE]
    t["effet_change_eur"] = t["masse_eur"] - t["masse_eur_ancien_taux"]
    t["effet_augmentation_eur"] = t["cout_local"] / t[TAUX_CAMPAGNE]

    # combien de fois le minimum légal gagne le salarié le moins payé (vide à Singapour : pas de minimum)
    t["multiple_du_minimum"] = t["plus_bas_salaire"] / (t["minimum_horaire"] * t["heures_par_an"])
    return t


def equivalences(pays, nominale=0.03):
    """Tableau croisé : une même augmentation au départ (ligne), son équivalent à l'arrivée (colonne)."""
    inflation = pays.set_index("pays")[INFLATION]
    tableau = {
        arrivee: augmentation_equivalente(nominale, inflation, inflation[arrivee]) for arrivee in inflation.index
    }
    return pays[["pays"]].assign(**{nom: valeurs.to_numpy() for nom, valeurs in tableau.items()})


def repartir_budget(comparaison, budget_uniforme=0.03):
    """
    Même dépense totale en euros, mais le même gain de pouvoir d'achat dans tous les pays.

    On cherche le gain réel r tel que la somme des masse × ((1 + r) × (1 + inflation) - 1)
    soit égale à l'enveloppe. Comme r est le même partout, il se sort de la somme.
    """
    masse, inflation = comparaison["masse_eur"], comparaison[INFLATION]
    enveloppe = budget_uniforme * masse.sum()
    gain_reel = (enveloppe - (masse * inflation).sum()) / (masse * (1 + inflation)).sum()

    t = comparaison[["pays", "masse_eur", INFLATION, BUDGET_MARCHE]].copy()
    t["budget_uniforme"] = budget_uniforme
    t["gain_reel_uniforme"] = augmentation_reelle(budget_uniforme, inflation)
    t["budget_ajuste"] = (1 + gain_reel) * (1 + inflation) - 1
    t["gain_reel_ajuste"] = gain_reel
    t["enveloppe_eur"] = t["masse_eur"] * t["budget_ajuste"]
    return t


def comparer_niveaux(fourchettes, pays, metier="Financements"):
    """
    Milieu de fourchette par grade, converti de deux façons :
    au taux de change, et en pouvoir d'achat français (ce qu'il faudrait gagner en France pour vivre pareil).
    """
    ppa_france = pays.loc[pays["pays"] == "France", PPA].iloc[0]
    t = fourchettes[fourchettes["metier"] == metier].merge(pays.drop(columns="devise"), on="pays")
    t["milieu_eur"] = t["milieu"] / t[TAUX_CAMPAGNE]
    t["milieu_pouvoir_achat"] = t["milieu"] / t[PPA] * ppa_france
    return t[["pays", "metier", "grade", "devise", "milieu", "milieu_eur", "milieu_pouvoir_achat"]]
