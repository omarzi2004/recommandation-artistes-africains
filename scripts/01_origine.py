"""Assemble l'etiquetage final et mesure la qualite du reperage automatique.

Entrees : candidats.csv (automatique) et decisions.csv (relecture, un motif par artiste).
Sortie  : artist_origin.csv et results/origine_bilan.json.
"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score
from src import donnees

ANN = donnees.RACINE / "data" / "annotations"


def main():
    ec, ar, tg = donnees.charger()
    c = pd.read_csv(ANN / "candidats.csv", keep_default_na=False).set_index("artistID")
    d = pd.read_csv(ANN / "decisions.csv", keep_default_na=False).set_index("artistID")
    aud = ec.groupby("artistID").size()
    lignes = []
    for aid, nom in zip(ar["artistID"], ar["name"]):
        if aid in d.index:
            o, pays, motif = d.loc[aid, ["origine", "pays", "motif"]]
        elif aid in c.index:
            o, pays, motif = "non africain", "", "homonyme ou étiquette trompeuse"
        else:
            o, pays, motif = "non repéré", "", ""
        tag = c.loc[aid, "etiquettes"] if aid in c.index else ""
        wd = c.loc[aid, "wikidata"] if aid in c.index else ""
        lignes.append([aid, nom, o, pays, motif, int(aud[aid]), tag, wd])
    f = pd.DataFrame(lignes, columns=["artistID", "nom", "origine", "pays", "motif", "auditeurs", "etiquettes", "wikidata"])
    f.to_csv(ANN / "artist_origin.csv", index=False, encoding="utf-8-sig")

    af = f["origine"] == "africain"
    T, W = f["etiquettes"] != "", f["wikidata"] != ""
    examines = T | W | f["artistID"].isin(d.index)
    q = lambda s: {"reperes": int(s.sum()), "precision": float((s & af).sum() / s.sum()), "rappel": float((s & af).sum() / af.sum())}
    b = {"comptes": f["origine"].value_counts().to_dict(), "examines": int(examines.sum()),
         "etiquettes": q(T), "wikidata": q(W), "union": q(T | W), "intersection": q(T & W),
         "ajoutes_a_la_relecture": int((af & ~(T | W)).sum()),
         "kappa_etiquettes_wikidata": float(cohen_kappa_score(T, W)),
         "africains": {"artistes": int(af.sum()), "part_catalogue": float(af.mean()),
                       "auditeurs_total": int(f.loc[af, "auditeurs"].sum()),
                       "part_relations": float(f.loc[af, "auditeurs"].sum() / len(ec)),
                       "un_seul_auditeur": int((f.loc[af, "auditeurs"] == 1).sum()),
                       "auditeurs_distincts": int(ec[ec["artistID"].isin(f.loc[af, "artistID"])]["u"].nunique()),
                       "sans_etiquette": int((af & ~f["artistID"].isin(tg["artistID"])).sum()),
                       "top": f[af].nlargest(8, "auditeurs")[["nom", "auditeurs"]].values.tolist()},
         "catalogue_un_seul_auditeur": float((f["auditeurs"] == 1).mean())}
    (donnees.RACINE / "results" / "origine_bilan.json").write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf8")
    print(json.dumps(b, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
