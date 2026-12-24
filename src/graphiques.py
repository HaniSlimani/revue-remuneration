"""Graphiques du README, en français et en anglais."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from src.config import DATE_EFFET

ANNEE = DATE_EFFET[:4]

BLEU, ORANGE = "#257de0", "#f47230"
TEXTE, TEXTE_LEGER, GRILLE = "#191919", "#666666", "#e6e6e6"
FOND_ETIQUETTE = {"facecolor": "white", "edgecolor": "none", "pad": 1.5}

PAYS_ANGLAIS = {"France": "France", "Royaume-Uni": "United Kingdom", "États-Unis": "United States",
                "Singapour": "Singapore", "Japon": "Japan"}


def _nombre(valeur, decimales, langue):
    texte = f"{valeur:.{decimales}f}"
    return texte.replace(".", ",") if langue == "fr" else texte


def _preparer_axes(largeur, hauteur):
    fig, ax = plt.subplots(figsize=(largeur, hauteur))
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.spines["left"].set_color(TEXTE_LEGER)
    ax.tick_params(length=0, labelsize=10, labelcolor=TEXTE)
    ax.tick_params(axis="x", labelcolor=TEXTE_LEGER)
    ax.grid(axis="x", color=GRILLE, linewidth=1)
    ax.set_axisbelow(True)
    return fig, ax


def _etiquettes_pays(ax, pays, langue):
    noms = [PAYS_ANGLAIS.get(p, p) if langue == "en" else p for p in pays]
    ax.set_yticks(range(len(noms)), noms)
    ax.invert_yaxis()


def graphique_gain_reel(repartition, chemin, langue="fr"):
    """Ce qui reste d'une augmentation de 3 % après l'inflation prévue."""
    t = repartition.sort_values("gain_reel_uniforme", ascending=False, kind="stable")
    valeurs = 100 * t["gain_reel_uniforme"]
    fig, ax = _preparer_axes(8, 3.2)
    ax.barh(range(len(t)), valeurs, height=0.5, color=BLEU)
    for i, valeur in enumerate(valeurs):
        ax.text(valeur + 0.012, i, _nombre(valeur, 1, langue) + (" %" if langue == "fr" else "%"),
                va="center", fontsize=10, color=TEXTE, bbox=FOND_ETIQUETTE)
    _etiquettes_pays(ax, t["pays"], langue)
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1], [_nombre(x, 2, langue) for x in (0, 0.25, 0.5, 0.75, 1)])
    ax.set_xlabel(f"Gain de pouvoir d'achat en {ANNEE}, en %" if langue == "fr" else f"Real pay gain in {ANNEE}, %",
                  color=TEXTE_LEGER)
    ax.set_title("Ce qui reste d'une augmentation de 3 % après l'inflation" if langue == "fr"
                 else "What is left of a 3% raise after inflation", loc="left", fontsize=12, color=TEXTE, pad=12)
    fig.tight_layout()
    fig.savefig(chemin, dpi=150)
    plt.close(fig)


def graphique_effet_change(comparaison, chemin, langue="fr"):
    """Hausse de la masse salariale en euros : la part des augmentations et celle du change."""
    t = comparaison
    augmentation, change = t["effet_augmentation_eur"] / 1e6, t["effet_change_eur"] / 1e6
    fig, ax = _preparer_axes(8, 3.6)
    noms = ("Augmentations proposées", "Effet du taux de change") if langue == "fr" else ("Proposed raises", "Exchange rate effect")
    ax.barh(range(len(t)), augmentation, height=0.5, color=BLEU, label=noms[0], edgecolor="white", linewidth=1.5)
    ax.barh(range(len(t)), change, left=augmentation, height=0.5, color=ORANGE, label=noms[1], edgecolor="white", linewidth=1.5)
    for i, total in enumerate(augmentation + change):
        ax.text(total + 0.06, i, _nombre(total, 1, langue), va="center", fontsize=10, color=TEXTE,
                bbox=FOND_ETIQUETTE)
    _etiquettes_pays(ax, t["pays"], langue)
    ax.set_xlim(0, 5.6)
    ax.set_xlabel("Millions d'euros" if langue == "fr" else "Million euros", color=TEXTE_LEGER)
    ax.set_title("Hausse de la masse salariale fixe, en euros" if langue == "fr"
                 else "Increase in the fixed pay bill, in euros", loc="left", fontsize=12, color=TEXTE, pad=30)
    ax.legend(frameon=False, ncols=2, loc="lower left", bbox_to_anchor=(-0.01, 0.99), fontsize=10, labelcolor=TEXTE,
              handlelength=1, handleheight=1, borderpad=0)
    fig.tight_layout()
    fig.savefig(chemin, dpi=150)
    plt.close(fig)
