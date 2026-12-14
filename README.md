# LISEZMOI : la place des artistes africains dans la recommandation musicale

Projet de groupe MIAD-EC133, sujet B. Membres : ROUZAQUI OMAR, LY AMADOU MOCTAR, DIOP THIERNO, EBEH OLUWADARA EMMANUEL.

**Question.** Une radio en ligne dakaroise veut mieux exposer les artistes africains. Combien cela coûte-t-il en précision ?

**Réponse.** Réserver la dixième place à un artiste africain porte leur exposition de 0,03 % à 6,4 %, et coûte 2,7 % de NDCG@10 (test, 5 graines).

| Modèle | P@10 | R@10 | NDCG@10 | Couverture | Exposition africaine |
|---|---|---|---|---|---|
| Hybride pondéré | 0,207 | 0,209 | 0,252 | 8,6 % | 0,03 % |
| ALS implicite | 0,202 | 0,205 | 0,246 | 7,8 % | 0,02 % |
| Hybride commutation | 0,191 | 0,194 | 0,235 | 9,1 % | 0,04 % |
| Voisinage article | 0,177 | 0,179 | 0,219 | 15,5 % | 0,04 % |
| Contenu TF-IDF | 0,130 | 0,133 | 0,158 | 16,7 % | 0,08 % |
| Popularité | 0,067 | 0,069 | 0,078 | 0,1 % | 0,00 % |
| Aléatoire | 0,001 | 0,001 | 0,001 | 65,8 % | 0,64 % |

![Prix de l'exposition](results/figures/exposition_cout.png)

## Livrables
- Note d'évaluation : [document Word](rapport/note_evaluation.docx) et [copie PDF](rapport/note_evaluation.pdf)
- Présentation : [presentation/presentation.pptx](presentation/presentation.pptx)
- Documentation technique : [docs/documentation_technique.md](docs/documentation_technique.md)
- Résultats : dossier [results/](results), listes d'exemple dans [results/demonstration.md](results/demonstration.md)
- Notebook : [notebooks/projet.ipynb](notebooks/projet.ipynb)

## Installation
Projet réalisé avec Python 3.14 sous Windows.
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
Sous Linux ou macOS, la deuxième ligne devient `source .venv/bin/activate`.

## Utilisation
```
python -m pytest tests          # vérifications, dont les exemples chiffrés du cours
python scripts/tout.py          # tous les résultats et la note, environ 20 minutes
streamlit run app.py            # démonstrateur
```
La note est un document Word ; sa copie PDF demande Word (Windows) ou LibreOffice. Les graines 0 à 4 sont fixées dans le code.

## Données
Le jeu HetRec 2011 Last.fm 2K est téléchargé automatiquement depuis GroupLens et vérifié par son empreinte SHA-256. Sa licence le réserve à un usage non commercial : il n'est pas redistribué ici. Détails et citation : [data/README.md](data/README.md).

L'origine des artistes est notre annotation : [règles](docs/guide_annotation.md) et [décisions avec motifs](data/annotations/decisions.csv).

## Organisation
`src/` contient les fonctions, `scripts/` les étapes numérotées, `tests/` les vérifications, `results/` les sorties.
