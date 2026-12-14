# Documentation technique

## Enchaînement
```
00_wikidata.py   -> data/annotations/wikidata_afrique.json   (réseau ; déjà fourni)
01_candidats.py  -> data/annotations/candidats.csv
01_origine.py    -> data/annotations/artist_origin.csv, results/origine_bilan.json
02_reglages.py   -> results/reglages.json, results/grille_validation.csv
03_experiences.py-> results/*_par_graine.csv, cout_reclassement.csv, bilan.json
04_figures.py    -> results/figures/*.png, results/statistiques.json
05_demo.py       -> results/demonstration.md, results/demo_profils.json
06_notebook.py   -> notebooks/projet.ipynb
07_note.py       -> rapport/note_evaluation.docx et sa copie .pdf (vers_word.py : conversion)
tout.py          -> lance les étapes 01 à 05, puis 07
```

## Modules
| Fichier | Rôle |
|---|---|
| `src/donnees.py` | téléchargement, nettoyage, découpage, retrait des étiquettes qui trahiraient le test |
| `src/modeles.py` | popularité, voisinage, ALS (bibliothèque et version manuelle), TF-IDF, hybrides |
| `src/metriques.py` | P, R, NDCG, MRR, couverture, longue traîne, nouveauté, diversité, exposition, bootstrap |
| `src/equite.py` | re-classement du cours, bonus pour tous, places réservées |
| `src/pipeline.py` | grilles, réglage sur validation, entraînement final |
| `src/demo.py`, `app.py` | explications et démonstrateur |

## Protocole
- Découpage aléatoire par utilisateur : 70 % apprentissage, 10 % validation, 20 % test. Graines 0 à 4.
- Réglages refaits pour chaque graine, sur NDCG@10 de validation.
- Entraînement final sur apprentissage + validation, puis une seule lecture du test.
- Classement sur les 17 632 artistes, sans négatifs échantillonnés. Un artiste déjà écouté n'est jamais proposé.
- Popularité, IDF et profils sont calculés sur l'apprentissage seul.
- Une étiquette posée par un utilisateur sur un artiste caché pour lui est retirée.

## Formules
| Mesure | Définition |
|---|---|
| NDCG@10 | gain 0/1, remise 1 / log₂(rang + 1), idéal sur min(nombre de pertinents, 10) |
| Couverture | artistes proposés au moins une fois / artistes du catalogue |
| Longue traîne | part des propositions hors des 20 % d'artistes les plus écoutés à l'apprentissage |
| Nouveauté | moyenne de − log₂(part des utilisateurs qui écoutent l'artiste) |
| Diversité | 1 − cosinus moyen entre les étiquettes des artistes d'une liste |
| Exposition | part des remises 1 / log₂(rang + 1) occupée par des artistes africains |

Re-classement du cours : `(1 − λ) · score + λ · goût(catégorie) · (1 − part déjà dans la liste)`.

| Méthode | Goût utilisé | Candidats |
|---|---|---|
| Goût personnel (cours) | part d'artistes africains dans l'historique | 100 premiers |
| Bonus pour tous | 0,5 pour chaque auditeur | 100 premiers + 20 artistes africains |
| Places réservées | aucun : 1 à 3 places garanties | 100 premiers + 20 artistes africains |
| Longue traîne (témoin) | part de longue traîne dans l'historique | 100 premiers |

Les 20 artistes africains sont choisis par la ressemblance des étiquettes avec le profil de l'auditeur.

## Tests
`python -m pytest tests` vérifie les exemples chiffrés du cours (TD 1, TD 5, séance 5), l'absence de fuite et le re-classement.
