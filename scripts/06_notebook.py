"""Construit notebooks/projet.ipynb (a executer ensuite de bout en bout)."""
import pathlib
import nbformat as nbf

R = pathlib.Path(__file__).resolve().parents[1]
md, co = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = [
md("""# Musique en ligne : la place des artistes africains
**MIAD-EC133 Systèmes de recommandation · Sujet B**

Question : de combien peut-on augmenter l'exposition des artistes africains dans un top 10, et combien cela coûte-t-il en NDCG@10 ?

Ce notebook s'exécute de bout en bout sur la **graine 0** (environ deux minutes). Les tableaux finaux, calculés sur **5 graines** par `scripts/03_experiences.py`, sont relus depuis `results/`."""),
co("""import sys, json, pathlib, warnings
warnings.filterwarnings("ignore")
RACINE = pathlib.Path.cwd() if (pathlib.Path.cwd() / "src").exists() else pathlib.Path.cwd().parent
sys.path.insert(0, str(RACINE))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from IPython.display import Image, Markdown, display
from src import donnees, metriques as me, modeles as mo, equite as eq, pipeline as pl
pd.set_option("display.precision", 4)
RES = RACINE / "results\""""),
md("## 1. Données\nL'archive est téléchargée depuis GroupLens si elle manque, puis son empreinte SHA-256 est vérifiée."),
co("""ec, ar, tg = donnees.charger()
m, n = ec["u"].nunique(), len(ar)
aud = ec.groupby("i").size()
print(f"{m} utilisateurs, {n} artistes, {len(ec)} relations d'écoute, densité {len(ec)/(m*n):.4%}")
print(f"Artistes avec un seul auditeur : {(aud == 1).mean():.1%} ; écoutes : médiane {ec['weight'].median():.0f}, maximum {ec['weight'].max()}")
ec.head()"""),
md("Les écoutes ne portent **aucune date** : le découpage temporel du cours est impossible. On découpe au hasard par utilisateur (70 % apprentissage, 10 % validation, 20 % test)."),
co("""d = donnees.decouper(ec, graine=0)
print(d["jeu"].value_counts())
caches = d[d["jeu"] == "test"]
propre = donnees.etiquettes_sans_fuite(tg, caches)
print(f"Étiquettes retirées car posées par un auditeur sur un artiste caché : {len(tg) - len(propre)} sur {len(tg)}")"""),
md("## 2. Qui est africain ?\nRepérage par étiquettes, puis par Wikidata, puis relecture. Une décision et un motif par artiste dans `data/annotations/decisions.csv`."),
co("""origine = pd.read_csv(RACINE / "data/annotations/artist_origin.csv", keep_default_na=False)
display(origine["origine"].value_counts().to_frame("artistes"))
bilan = json.loads((RES / "origine_bilan.json").read_text(encoding="utf8"))
display(pd.DataFrame({k: bilan[k] for k in ("etiquettes", "wikidata", "union", "intersection")}).T)
G = (origine["origine"] == "africain").values
origine[G].nlargest(8, "auditeurs")[["nom", "pays", "auditeurs", "motif"]]"""),
md("## 3. Entraînement avec les réglages choisis sur la validation"),
co("""choix = json.loads((RES / "reglages.json").read_text(encoding="utf8"))["0"]
display(choix)
E = pl.entrainer(d, tg, m, n, 0, choix)
rel = pl.pertinents(d, "test")"""),
md("Contrôle : notre ALS écrit à la main (TP 3) et la bibliothèque `implicit` donnent des résultats voisins."),
co("""S_main = mo.als_numpy(E["R"], **choix["ALS implicite"], iterations=15)
print("NDCG@10 ALS manuel     :", round(pl.ndcg(S_main, E["R"], rel), 4))
print("NDCG@10 ALS bibliothèque :", round(pl.ndcg(E["S"]["ALS implicite"], E["R"], rel), 4))"""),
md("## 4. Comparaison des modèles (graine 0)"),
co("""tete = pl.tete_catalogue(E["pop"])
lignes = []
for nom, S in E["S"].items():
    L = mo.top_k(S, E["R"], 10)
    q = {c: v.mean() for c, v in me.par_utilisateur(L, rel).items()}
    lignes.append({"modèle": nom, **q, **me.catalogue(L, E["pop"], m, tete, E["V"]), **me.exposition(L, G)})
pd.DataFrame(lignes).set_index("modèle")"""),
md("### Moyennes et écarts-types sur 5 graines"),
co("""c = pd.read_csv(RES / "comparaison_par_graine.csv")
cols = ["P", "R", "NDCG", "MRR", "couverture", "longue_traine", "nouveaute", "diversite", "exposition"]
g = c.groupby("modele")[cols]
display(g.mean().sort_values("NDCG", ascending=False)); display(g.std())
Image(str(RES / "figures/comparaison_modeles.png"), width=800)"""),
md("## 5. Corriger le biais et chiffrer son coût"),
co("""k = pd.read_csv(RES / "cout_reclassement.csv")
display(k[k["retenu"]][["methode", "parametre", "NDCG", "exposition", "auditeurs_touches", "artistes_distincts", "delta_relatif", "delta_rel_bas", "delta_rel_haut"]])
Image(str(RES / "figures/exposition_cout.png"), width=700)"""),
md("## 6. Démonstration : trois auditeurs"),
co("""display(Markdown((RES / "demonstration.md").read_text(encoding="utf8")))"""),
]
nb = nbf.v4.new_notebook(cells=C, metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"}})
nbf.write(nb, R / "notebooks" / "projet.ipynb")
