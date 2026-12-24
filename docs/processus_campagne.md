# Processus de la campagne annuelle

[Français](#processus-de-la-campagne-annuelle) | [English](#annual-review-process)

Qui fait quoi, dans quel ordre, et ce qu'on vérifie avant de passer à la suite. La banque est fictive : les étapes et le calendrier sont un modèle, à adapter.

## Les étapes

| | Étape | Qui | Vérifié avant de continuer | Dans le projet |
|---|---|---|---|---|
| 1 | Fixer les règles : fourchettes, matrice, budget par pays, taux de change de la campagne | Équipe rémunération, avec la direction financière pour les budgets | chaque pays a un taux, une inflation, un budget ; chaque poste a une fourchette | `donnees/referentiels/` |
| 2 | Recevoir les extractions : données RH, variable de l'an dernier et notes | RH des pays, équipe rémunération | aucun pays absent, colonnes attendues présentes | `donnees/extractions/` |
| 3 | Ouvrir la campagne aux managers, avec leur budget et la matrice | Équipe rémunération | chaque manager voit son équipe et son enveloppe | |
| 4 | Recevoir les propositions et tout fusionner | Managers, puis équipe rémunération | autant de lignes après la fusion qu'avant | `src/fusion.py` |
| 5 | Contrôler et envoyer les anomalies à la personne qui peut corriger | Équipe rémunération | chaque ligne reçue est expliquée | `src/controles.py`, `sorties/anomalies.csv` |
| 6 | Corriger, renvoyer les fichiers, relancer le contrôle | RH des pays, managers | la liste des anomalies bloquantes est vide | étapes 4 et 5 |
| 7 | Suivre les budgets et faire justifier les propositions hors matrice | Managers, équipe rémunération | total dans l'enveloppe, dépassements acceptés par écrit | `src/campagne.py`, `sorties/suivi_budgets.csv` |
| 8 | Mesurer les écarts femmes-hommes avec les propositions, avant qu'elles soient définitives | Équipe rémunération | catégories à 5 % ou plus justifiées ou corrigées | `src/equite.py`, `sorties/ecarts_fh_categories.csv` |
| 9 | Valider, charger le fichier final, informer les salariés | Direction, équipe rémunération, managers | total du fichier chargé = total validé | `sorties/fichier_a_charger.csv` |
| 10 | Faire le bilan : anomalies les plus fréquentes, délais, règles à changer | Équipe rémunération | | |

Les étapes 4 à 8 tournent en boucle : à chaque nouvelle version d'un fichier, on relance tout. Rien n'est corrigé à la main dans les sorties, sinon la correction disparaît au passage suivant.

L'étape 8 passe avant la validation parce qu'une campagne peut creuser les écarts : ici, 15 catégories sont à 5 % ou plus une fois les propositions prises en compte.

## Calendrier type

Pour une date d'effet au 1er janvier.

| Mois | Campagne | Autres travaux de l'équipe |
|---|---|---|
| Septembre | budgets par pays, avec les enquêtes de marché publiées l'été | |
| Octobre | mise à jour des référentiels (prévisions du FMI d'octobre), test de la chaîne avec les données de l'an dernier | |
| Novembre | extractions RH, premiers contrôles, ouverture aux managers | |
| Décembre | propositions, contrôles et relances, taux de change figé | nouveaux salaires minimums au 1er janvier |
| Janvier | arbitrages, écarts femmes-hommes, validation | |
| Février | fichier chargé, lettres aux salariés | France : Index de l'égalité professionnelle, à publier au plus tard le 1er mars |
| Mars | versement du variable, bilan de la campagne | Royaume-Uni : écart de rémunération femmes-hommes, à publier au plus tard le 4 avril |
| Avril à août | | révision des fourchettes, enquêtes de marché, automatisation de ce qui a pris le plus de temps |

## Relancer la campagne l'an prochain

1. Ajouter les nouvelles colonnes dans `donnees/referentiels/pays.csv` (taux, inflation, budgets du marché, salaires minimums) et la source de chaque chiffre dans `sources_pays.csv`.
2. Changer les noms de ces colonnes et la date d'effet dans `src/config.py` : c'est le seul fichier de code à toucher.
3. Mettre à jour `budgets.csv`, `fourchettes.csv` et `matrice_augmentation.csv`.
4. Déposer les trois extractions dans `donnees/extractions/`, sous le même nom.
5. Lancer `python pipeline.py`, puis lire d'abord `sorties/anomalies.csv`.
6. Dans Excel, coller les nouvelles extractions et mettre à jour la feuille Paramètres. Dans Power BI, actualiser et changer les dates des sous-titres.

`tests/` compare les résultats aux erreurs semées dans les données fictives : avec d'autres données, les tests qui lisent le corrigé et le classeur Excel ne s'appliquent plus, ceux des formules restent valables.

## Si le script s'arrête

| Message | Cause | Quoi faire |
|---|---|---|
| `MergeError: Merge keys are not unique` | un salarié est deux fois dans l'extraction du variable ou dans les propositions | demander laquelle des deux lignes est la bonne |
| `KeyError: 'salaire_fixe'` (ou un autre nom) | une colonne a changé de nom dans l'extraction | remettre le nom attendu, prévenir la personne qui extrait |
| `Aucune ligne à charger pour : …` | un pays entier manque | redemander l'extraction du pays |
| `… lignes RH reçues, mais … expliquées` | une ligne a disparu entre deux étapes | ne rien charger, chercher la ligne |

---

# Annual review process

[Français](#processus-de-la-campagne-annuelle) | [English](#annual-review-process)

Who does what, in which order, and what is checked before moving on. The bank is fictional: steps and calendar are a template to adapt.

## Steps

| | Step | Who | Checked before moving on | In the project |
|---|---|---|---|---|
| 1 | Set the rules: pay ranges, merit matrix, budget per country, exchange rates for the review | Compensation team, with finance for the budgets | every country has a rate, an inflation figure and a budget; every job has a pay range | `donnees/referentiels/` |
| 2 | Receive the extracts: HR data, last year's bonus and ratings | Country HR, compensation team | no country missing, expected columns present | `donnees/extractions/` |
| 3 | Open the review to managers, with their budget and the matrix | Compensation team | every manager sees their team and their budget | |
| 4 | Receive the proposals and merge everything | Managers, then compensation team | same number of rows after the merge as before | `src/fusion.py` |
| 5 | Run the checks and send each issue to the person who can fix it | Compensation team | every row received is accounted for | `src/controles.py`, `sorties/anomalies.csv` |
| 6 | Fix, resend the files, run the checks again | Country HR, managers | no blocking issue left | steps 4 and 5 |
| 7 | Track budgets, ask managers to justify proposals outside the matrix | Managers, compensation team | total within budget, overspends accepted in writing | `src/campagne.py`, `sorties/suivi_budgets.csv` |
| 8 | Measure the gender pay gap with the proposals, before they are final | Compensation team | categories at 5% or more justified or corrected | `src/equite.py`, `sorties/ecarts_fh_categories.csv` |
| 9 | Approve, upload the final file, inform employees | Management, compensation team, managers | uploaded total = approved total | `sorties/fichier_a_charger.csv` |
| 10 | Review the review: most frequent issues, delays, rules to change | Compensation team | | |

Steps 4 to 8 run in a loop: every new version of a file means running everything again. Nothing is fixed by hand in the outputs, otherwise the fix is lost on the next run.

Step 8 comes before approval because a review can widen the gaps: here, 15 categories stand at 5% or more once the proposals are included.

## Typical calendar

For an effective date of 1 January.

| Month | Review | Other work |
|---|---|---|
| September | budgets per country, using the market surveys published in the summer | |
| October | reference data updated (IMF October forecasts), dry run with last year's data | |
| November | HR extracts, first checks, review opened to managers | |
| December | proposals, checks and reminders, exchange rates frozen | new minimum wages on 1 January |
| January | trade-offs, gender pay gap, approval | |
| February | file uploaded, letters to employees | France: gender equality index, to be published by 1 March |
| March | bonus payment, review of the review | United Kingdom: gender pay gap, to be published by 4 April |
| April to August | | pay range update, market surveys, automating whatever took the most time |

## Running it again next year

1. Add the new columns to `donnees/referentiels/pays.csv` (rates, inflation, market budgets, minimum wages) and the source of each figure to `sources_pays.csv`.
2. Change those column names and the effective date in `src/config.py`: it is the only code file to touch.
3. Update `budgets.csv`, `fourchettes.csv` and `matrice_augmentation.csv`.
4. Drop the three extracts in `donnees/extractions/`, under the same names.
5. Run `python pipeline.py`, then read `sorties/anomalies.csv` first.
6. In Excel, paste the new extracts and update the Paramètres sheet. In Power BI, refresh and change the dates in the subtitles.

`tests/` compares the results with the errors planted in the fictional data: with other data, the tests that read the answer key and the Excel workbook no longer apply; those on the formulas still do.

## If the script stops

| Message | Cause | What to do |
|---|---|---|
| `MergeError: Merge keys are not unique` | an employee appears twice in the bonus extract or in the proposals | ask which of the two rows is right |
| `KeyError: 'salaire_fixe'` (or another name) | a column was renamed in the extract | restore the expected name, tell the person who runs the extract |
| `Aucune ligne à charger pour : …` | a whole country is missing | ask for that country's extract again |
| `… lignes RH reçues, mais … expliquées` | a row was lost between two steps | upload nothing, find the row |
