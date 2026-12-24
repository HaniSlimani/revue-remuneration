# Revue de rémunération internationale

[Français](#revue-de-rémunération-internationale) | [English](#international-compensation-review)

La campagne annuelle d'augmentations et de bonus d'une banque d'investissement fictive : 2 000 salariés, 5 pays, 5 devises.

Le projet part de trois extractions pleines d'erreurs. Il en sort un fichier prêt à charger, la liste des anomalies avec la personne qui doit les corriger, le suivi des budgets, une comparaison entre pays et une mesure des écarts femmes-hommes.

La banque, les salariés, les salaires et les fourchettes sont inventés. Les chiffres par pays (change, inflation, budgets du marché, salaire minimum) sont réels, avec leur [source](#données-réelles-et-sources).

## En chiffres

- 2 057 lignes RH reçues : 12 doublons, 45 salariés sortis, 63 lignes bloquées, 1 937 prêtes à charger
- 110 erreurs semées dans les fichiers, 110 retrouvées, aucune fausse alerte
- 5,66 M€ d'augmentations proposées pour 5,89 M€ de budget : le total passe, mais 72 managers sur 174 dépassent leur enveloppe
- 15 catégories de postes sur 67 ont un écart F/H d'au moins 5 % ; les ramener sous ce seuil coûterait 306 507 €, soit 5 % du budget d'augmentation
- Le calcul est fait deux fois, en Python et en formules Excel : mêmes résultats pour les 1 937 salariés

## Où regarder

| | |
|---|---|
| Excel | [`revue_remuneration.xlsx`](excel/revue_remuneration.xlsx) : tout le calcul en formules, la liste des anomalies à envoyer, un convertisseur entre deux pays |
| Power BI | [`powerbi/`](powerbi/README.md) : quatre pages, campagne, contrôles, pays, écarts femmes-hommes |
| Processus | [`processus_campagne.md`](docs/processus_campagne.md) : qui fait quoi, calendrier type, comment relancer la campagne l'an prochain |

![Tableau de bord Power BI, page Campagne](docs/images/power_bi_campagne.png)

## Une augmentation de 3 % vaut-elle la même chose partout ?

Non. Avec un budget unique de 3 %, un salarié en France ou à Singapour gagne 0,8 % de pouvoir d'achat, un salarié au Royaume-Uni ou aux États-Unis 0,2 %.

![Gain réel d'une augmentation de 3 %](sorties/figures/gain_reel_fr.png)

| | France | Royaume-Uni | États-Unis | Singapour | Japon |
|---|---|---|---|---|---|
| Inflation prévue en 2027 (FMI) | 2,2 % | 2,8 % | 2,8 % | 2,2 % | 2,6 % |
| Équivalent d'une augmentation de 3 % en France | 3,0 % | 3,6 % | 3,6 % | 3,0 % | 3,4 % |
| Même dépense totale, même gain réel pour tous | 2,7 % | 3,3 % | 3,3 % | 2,7 % | 3,1 % |
| Budget prévu par les entreprises du pays | 3,2 % | 3,5 % | 3,5 % | 4,0 % | 3,3 % |

Les deux dernières lignes ne racontent pas la même chose pour Singapour : 2,7 % suffisent pour le pouvoir d'achat, mais les entreprises du pays prévoient 4,0 %. Suivre seulement l'inflation, c'est risquer de perdre des salariés. C'est à l'équipe de trancher entre les deux.

### L'effet du change

Entre le 31/12/2025 et le 24/12/2026, l'euro a perdu 9 % face au dollar. La masse salariale en euros monte donc de 7,6 M€ sans que personne soit augmenté, plus que les 5,7 M€ d'augmentations.

![Augmentations et effet du change](sorties/figures/effet_change_fr.png)

C'est pour ça que les budgets sont suivis en monnaie locale et convertis avec un taux figé pour toute la campagne : un manager à New York ne doit pas dépasser son budget parce que le dollar a bougé.

### Et le salaire minimum ?

Il sert de garde-fou (aucun salaire sous le minimum légal du pays), pas de repère pour les augmentations : le salarié le moins payé de cette banque gagne déjà 1,7 fois le SMIC en France et 2,1 fois le minimum de New York.

## Comment ça marche

```
extraction_rh.csv            format français, un salarié peut apparaître deux fois
extraction_variable.csv      format de l'outil international (point décimal, titres en anglais)
propositions_managers.csv    passé par Excel : zéros en tête perdus, « 3,5 % » en texte
   │  src/fusion.py          matricules remis sur 6 chiffres, doublons retirés, une ligne par salarié
   ▼
table fusionnée  +  référentiels (pays, fourchettes, matrice, budgets)
   │  src/controles.py       une ligne avec une anomalie bloquante sort des calculs
   ▼
lignes valides
   │  src/campagne.py        compa-ratio, matrice d'augmentation, budget par manager
   │  src/international.py   change, inflation, pouvoir d'achat, répartition du budget
   │  src/equite.py          Index égalité professionnelle, indicateurs de la directive européenne
   │  src/powerbi.py         tables du tableau de bord, en étoile
   ▼
sorties/*.csv  +  sorties/figures/*.png  +  sorties/powerbi/*.csv
```

### Contrôles

| Anomalie | Suite donnée |
|---|---|
| Doublon | la ligne la plus récente est gardée, l'autre est signalée |
| Devise incohérente, montant anormal ou vide, salaire sous le minimum légal, statut inconnu | ligne bloquée, renvoyée aux RH du pays |
| Note manquante ou hors de l'échelle, proposition manquante, salarié sorti, variable au-dessus de deux fois le fixe | ligne bloquée, renvoyée au manager |
| Matricule inconnu, poste sans fourchette, salarié absent de l'extraction du variable | ligne bloquée, renvoyée à l'équipe rémunération |
| Proposition à plus de 1,5 point de la matrice | ligne gardée, le manager doit justifier |

Le plafond de deux fois le fixe vient des règles européennes pour les banques.

À la fin, chaque ligne reçue doit être expliquée : doublons + sortis + bloquées + à charger = lignes reçues. Sinon le script s'arrête. Il s'arrête aussi si un pays entier manque.

### Campagne

- Compa-ratio = salaire à temps plein / milieu de la fourchette du poste. Un salarié à 80 % est remis à 100 % avant d'être comparé.
- La matrice croise la note et la position dans la fourchette : à note égale, celui qui est bas dans sa fourchette est augmenté davantage.
- Budget d'un manager = budget du pays x masse salariale de son équipe.

### Écarts femmes-hommes

- Indicateur 1 de l'Index de l'égalité professionnelle, avec la règle officielle : groupes par tranche d'âge et par grade, au moins 3 femmes et 3 hommes, seuil de pertinence de 2 points, barème sur 40. Pour la France : 31/40 avant la campagne, 31/40 avec les propositions.
- Les 7 indicateurs de la directive européenne 2023/970, avant et après la campagne. Le 7e compare les salariés de même grade et de même métier, avec un seuil de 5 %.
- Le coût pour ramener chaque catégorie juste sous 5 % en augmentant les femmes de la catégorie.

## Lancer le projet

```bash
python -m venv .venv
.venv\Scripts\activate          # sous Linux / macOS : source .venv/bin/activate
pip install -r requirements.txt

python pipeline.py              # quelques secondes, écrit dans sorties/
pytest                          # 60 tests
python generer_donnees.py       # facultatif : recrée les mêmes données fictives
```

## Organisation

```
├── pipeline.py              # lance toute la chaîne
├── generer_donnees.py       # fabrique les extractions et sème les erreurs
├── donnees/
│   ├── extractions/         # les trois fichiers de départ
│   ├── referentiels/        # pays (réel), sources, fourchettes, matrice, budgets (inventés)
│   └── corrige/             # la liste des erreurs semées, utilisée par les tests
├── src/                     # une étape par fichier
├── tests/                   # dont la comparaison entre Python et Excel
├── sorties/                 # fichier à charger, anomalies, budgets, pays, écarts F/H
├── excel/                   # le classeur, et les requêtes Power Query pour fusionner les extractions
├── powerbi/                 # le tableau de bord, au format texte (PBIP)
└── docs/                    # le processus de la campagne
```

## Données réelles et sources

Valeurs dans [`pays.csv`](donnees/referentiels/pays.csv), pages consultées dans [`sources_pays.csv`](donnees/referentiels/sources_pays.csv).

| Donnée | Source | Date |
|---|---|---|
| Taux de change | Banque centrale européenne, taux de référence | 31/12/2025 et 24/12/2026 |
| Inflation 2026 et 2027 | FMI, World Economic Outlook | octobre 2026 |
| Parité de pouvoir d'achat | FMI, World Economic Outlook | octobre 2026 |
| Budgets d'augmentation 2027 | WorldatWork, Salary Budget Survey 2026-2027 (médiane) | juillet 2026 |
| Salaires minimums | textes en vigueur au 01/01/2027 (New York et Tokyo pour les États-Unis et le Japon) | décembre 2026 |

## Limites

- Tout dépend de la prévision d'inflation. Pour la France en 2027, le FMI dit 2,2 % et la [Commission européenne](https://economy-finance.ec.europa.eu/economic-surveillance-eu-member-states/country-pages-including-country-reports/france/economic-forecast-france_en) 2,9 %. Avec 2,9 %, une augmentation de 3 % à Paris n'équivaut plus qu'à 2,9 % à Londres. J'ai gardé le FMI parce qu'il couvre les 5 pays avec la même méthode.
- La parité de pouvoir d'achat est une moyenne nationale, alors que Londres ou New York coûtent plus cher que le reste du pays. Une équipe rémunération achète des indices de coût de la vie par ville.
- Les budgets du marché couvrent tous les secteurs, pas seulement la banque.
- Les 63 lignes bloquées ne sont dans aucun calcul : les totaux sont provisoires jusqu'à leur correction.
- Le classeur Excel est prévu pour 5 pays et ces trois extractions : pour en ajouter, il faut étendre les plages. En Python, il suffit d'ajouter des lignes dans les référentiels.
- Dans les petits pays, peu de catégories ont assez de femmes et d'hommes : au Japon, elles couvrent 46 % des salariés. Sur un groupe de 6 personnes, 5 % d'écart peut venir du hasard.

---

# International compensation review

[Français](#revue-de-rémunération-internationale) | [English](#international-compensation-review)

The annual salary and bonus review of a fictional investment bank: 2,000 employees, 5 countries, 5 currencies.

The project starts from three extracts full of errors. It produces a file ready to upload, a list of issues with the person who has to fix each one, budget tracking, a comparison between countries and a gender pay gap analysis.

The bank, the employees, the salaries and the pay ranges are made up. The country figures (exchange rates, inflation, market budgets, minimum wages) are real and [sourced](#real-data-and-sources).

## Key figures

- 2,057 HR rows received: 12 duplicates, 45 leavers, 63 blocked rows, 1,937 ready to upload
- 110 errors planted in the files, 110 found, no false alarm
- €5.66m of proposed raises against a €5.89m budget: the total fits, but 72 managers out of 174 are over their own budget
- 15 job categories out of 67 show a gender pay gap of 5% or more; bringing them below that threshold would cost €306,507, about 5% of the raise budget
- The calculation is done twice, in Python and in live Excel formulas: same results for all 1,937 employees

## Where to look

| | |
|---|---|
| Excel | [`revue_remuneration.xlsx`](excel/revue_remuneration.xlsx): the whole calculation in formulas, the list of issues to send out, a converter between two countries |
| Power BI | [`powerbi/`](powerbi/README.md): four pages, review, data checks, countries, gender pay gap |
| Process | [`processus_campagne.md`](docs/processus_campagne.md#annual-review-process): who does what, typical calendar, how to run it again next year |

![Power BI dashboard, review page](docs/images/power_bi_campagne.png)

## Is a 3% raise worth the same everywhere?

No. With a flat 3% budget, an employee in France or Singapore gains 0.8% in purchasing power, an employee in the UK or the US 0.2%.

![Real gain from a 3% raise](sorties/figures/gain_reel_en.png)

| | France | United Kingdom | United States | Singapore | Japan |
|---|---|---|---|---|---|
| Inflation forecast for 2027 (IMF) | 2.2% | 2.8% | 2.8% | 2.2% | 2.6% |
| Equivalent of a 3% raise in France | 3.0% | 3.6% | 3.6% | 3.0% | 3.4% |
| Same total cost, same real gain for everyone | 2.7% | 3.3% | 3.3% | 2.7% | 3.1% |
| Budget planned by local employers | 3.2% | 3.5% | 3.5% | 4.0% | 3.3% |

The last two rows disagree for Singapore: 2.7% is enough to protect purchasing power, but local employers plan 4.0%. Following inflation alone means a risk of losing people. The team has to choose between the two.

### Exchange rate effect

Between 31 December 2025 and 24 December 2026, the euro lost 9% against the dollar. The pay bill in euros therefore rises by €7.6m without a single raise, more than the €5.7m of proposed raises.

![Raises and exchange rate effect](sorties/figures/effet_change_en.png)

This is why budgets are tracked in local currency and converted at a rate frozen for the whole review: a manager in New York should not go over budget because the dollar moved.

### What about the minimum wage?

It is a safety check (no salary below the legal minimum), not a guide for raises: the lowest-paid employee of this bank already earns 1.7 times the minimum wage in France and 2.1 times the New York City minimum.

## How it works

1. `src/fusion.py` merges the three extracts into one row per employee: IDs back to 6 digits (Excel drops leading zeros), duplicates removed, most recent row kept.
2. `src/controles.py` checks every row. A blocking issue (wrong currency, extra zero, missing rating, leaver, job without a pay range, bonus above twice the fixed pay...) keeps the row out of every calculation and goes to the person who can fix it. Every row received must be accounted for, and no country may be missing, otherwise the script stops.
3. `src/campagne.py` computes the compa-ratio (full-time salary / range midpoint), reads the merit matrix (rating x position in range) and tracks each manager's budget.
4. `src/international.py` separates three effects: inflation (real raise), exchange rates (pay bill in euros) and price levels (purchasing power parity).
5. `src/equite.py` computes indicator 1 of the French gender equality index and the 7 indicators of the EU Pay Transparency Directive (2023/970), before and after the review, plus the cost of bringing each category just below the 5% threshold.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate       # on Windows: .venv\Scripts\activate
pip install -r requirements.txt

python pipeline.py              # writes to sorties/
pytest                          # 60 tests
python generer_donnees.py       # optional: rebuilds the same fictional data
```

## Real data and sources

Values are in [`pays.csv`](donnees/referentiels/pays.csv), pages consulted in [`sources_pays.csv`](donnees/referentiels/sources_pays.csv).

| Data | Source | Date |
|---|---|---|
| Exchange rates | European Central Bank, reference rates | 31 Dec 2025 and 24 Dec 2026 |
| Inflation 2026 and 2027 | IMF, World Economic Outlook | October 2026 |
| Purchasing power parity | IMF, World Economic Outlook | October 2026 |
| Salary increase budgets 2027 | WorldatWork, Salary Budget Survey 2026-2027 (median) | July 2026 |
| Minimum wages | in force on 1 January 2027 (New York City and Tokyo for the US and Japan) | December 2026 |

## Limits

- Everything depends on the inflation forecast. For France in 2027, the IMF says 2.2% and the [European Commission](https://economy-finance.ec.europa.eu/economic-surveillance-eu-member-states/country-pages-including-country-reports/france/economic-forecast-france_en) 2.9%. With 2.9%, a 3% raise in Paris is only worth 2.9% in London. I kept the IMF because it covers all 5 countries with one method.
- Purchasing power parity is a national average, while London or New York cost more than the rest of the country. Compensation teams buy city-level cost of living indices.
- Market budgets cover all industries, not only banking.
- The 63 blocked rows are left out of every calculation, so totals are provisional until they are fixed.
- The Excel workbook is built for these 5 countries and three extracts: adding more means extending the ranges. In Python, adding rows to the reference files is enough.
- In small countries, few categories have enough women and men: in Japan they cover 46% of employees. In a group of 6 people, a 5% gap can be pure chance.

## Glossary

| Français | English |
|---|---|
| campagne de révision des rémunérations | annual compensation review |
| salaire fixe / variable | base salary / bonus, variable pay |
| fourchette de salaire, milieu de fourchette | pay range, midpoint |
| compa-ratio | compa-ratio |
| matrice d'augmentation | merit matrix |
| enveloppe d'augmentation | merit budget, salary increase budget |
| augmentation réelle | real pay increase |
| masse salariale | pay bill, payroll cost |
| effet de change | FX effect |
| parité de pouvoir d'achat (PPA) | purchasing power parity (PPP) |
| équivalent temps plein (ETP) | full-time equivalent (FTE) |
| variable différé | deferred bonus |
| écart de rémunération femmes-hommes | gender pay gap |
| transparence des rémunérations | pay transparency |
