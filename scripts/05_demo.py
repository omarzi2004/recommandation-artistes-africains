"""Choisit trois auditeurs concrets et ecrit leurs listes (copie de secours de la demonstration)."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
from src import donnees
from src.demo import Moteur

RES = donnees.RACINE / "results"


def main():
    mt = Moteur()
    nb_af = np.array([mt.G[mt.R[u].indices].sum() for u in range(mt.R.shape[0])])
    pop_moy = np.array([mt.pop[mt.R[u].indices].mean() if mt.R[u].nnz else 0 for u in range(mt.R.shape[0])])
    ok = np.array([mt.R[u].nnz >= 35 and u in mt.test for u in range(mt.R.shape[0])])
    # regles fixes, sans choisir les cas flatteurs : plus d'ecoutes africaines, puis quantiles 90 % et 10 % de popularite
    rang = np.argsort(pop_moy + np.where(ok & (nb_af == 0), 0, np.inf))
    nb = int((ok & (nb_af == 0)).sum())
    profils = {"Auditeur de musiques africaines": int(np.argmax(np.where(ok, nb_af, -1))),
               "Auditeur grand public": int(rang[int(.9 * nb)]), "Auditeur aux goûts de niche": int(rang[int(.1 * nb)])}
    (RES / "demo_profils.json").write_text(json.dumps(profils, ensure_ascii=False, indent=1), encoding="utf8")
    txt = ["# Démonstration : trois auditeurs\n", "Listes produites par `scripts/05_demo.py` (graine 0). Les artistes marqués « écouté (test) » étaient cachés au modèle.\n"]
    for nom, u in profils.items():
        txt.append(f"## {nom} (n° {u})\n\nÉcoute surtout : {', '.join(mt.noms[i] for i in mt.historique(u))}. Artistes africains écoutés : {nb_af[u]}.\n")
        txt.append("| Rang | Popularité | ALS implicite | Contenu | Hybride |\n|---|---|---|---|---|")
        Ls = [mt.liste(u, m) for m in ("Popularité", "ALS implicite", "Contenu TF-IDF", "Hybride pondéré")]
        rel = mt.test.get(u, set())
        for r in range(10):
            txt.append(f"| {r + 1} | " + " | ".join(mt.noms[L[r]] + (" ✓" if L[r] in rel else "") for L in Ls) + " |")
        txt.append("\n**Liste corrigée, une place réservée**\n")
        t = mt.tableau(u, mt.liste_corrigee(u, 1))
        txt.append("| Rang | Artiste | Africain | Écouté (test) | Explication |\n|---|---|---|---|---|")
        for _, x in t.iterrows():
            txt.append(f"| {x['rang']} | {x['artiste']} | {x['pays'] if x['africain'] else ''} | {x['écouté (test)']} | {x['explication']} |")
        txt.append("")
    (RES / "demonstration.md").write_text("\n".join(txt), encoding="utf8")


if __name__ == "__main__":
    main()
