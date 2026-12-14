"""Reglage sur validation puis entrainement final, pour une graine donnee."""
import itertools

import numpy as np
import pandas as pd

from . import donnees, metriques as me, modeles as mo

K = 10
GRILLES = {
    "Voisinage article": [dict(k=k, mode=m) for k, m in itertools.product([50, 200, 800, 3200, 17632], ["binaire", "log"])],
    "ALS implicite": [dict(facteurs=f, lam=l, alpha=a, mode=m) for f, l, a, m in
                      itertools.product([32, 64, 128], [10.0, 50.0, 100.0, 200.0], [1.0, 10.0, 20.0], ["log", "part"])],
    "Contenu TF-IDF": [dict(df_min=d, mode=m) for d, m in itertools.product([2, 10, 40, 80, 160, 320], ["binaire", "log", "part"])],
    "Hybride pondéré": [dict(a=a) for a in [0.5, 0.6, 0.7, 0.8, 0.9, 0.95]],
    "Hybride commutation": [dict(seuil=s) for s in [1, 2, 3, 5]],
}
MODELES = ["Aléatoire", "Popularité", *GRILLES]


def pertinents(d, jeu):
    return d[d["jeu"] == jeu].groupby("u")["i"].apply(set).to_dict()


def ndcg(S, R, rel):
    return float(me.par_utilisateur(mo.top_k(S, R, K), rel, K)["NDCG"].mean())


def scores(nom, p, R, tg, cf=None, cb=None, graine=0):
    if nom == "Aléatoire":
        return np.random.default_rng(graine).random(R.shape, dtype=np.float32)
    if nom == "Popularité":
        return mo.popularite(R)
    if nom == "Voisinage article":
        return mo.voisinage_article(R, **p)
    if nom == "ALS implicite":
        return mo.als_implicite(R, graine=graine, **p)
    if nom == "Contenu TF-IDF":
        V, _ = mo.tfidf_etiquettes(tg, R.shape[1], p["df_min"])
        return mo.contenu(R, V, p["mode"])
    if nom == "Hybride pondéré":
        return mo.hybride_pondere(cf, cb, **p)
    pop = np.asarray((R > 0).sum(axis=0)).ravel()
    return mo.hybride_commutation(cf, cb, pop, **p)


def regler(d, tg, m, n, graine, journal=print):
    """Choisit les reglages sur la validation. Le test n'est jamais lu ici."""
    R = donnees.matrice(d[d["jeu"] == "appr"], m, n)
    t = donnees.etiquettes_sans_fuite(tg, d[d["jeu"] != "appr"])
    rel = pertinents(d, "val")
    choix, trace, Ncf, Ncb = {}, [], None, None
    for nom, grille in GRILLES.items():
        res = []
        for p in grille:
            S = scores(nom, p, R, t, Ncf, Ncb, graine)
            res.append((ndcg(S, R, rel), p, S if nom in ("ALS implicite", "Contenu TF-IDF") else None))
            trace.append({"graine": graine, "modele": nom, "reglage": str(p), "ndcg_val": res[-1][0]})
            if len(res) > 1:  # ne garder en memoire que le meilleur
                res = [max(res, key=lambda r: r[0])]
        choix[nom] = res[0][1]
        if nom == "ALS implicite":
            Ncf = mo.minmax(res[0][2], R)
        if nom == "Contenu TF-IDF":
            Ncb = mo.minmax(res[0][2], R)
        journal(f"  [{graine}] {nom:20s} {res[0][1]} NDCG@10 val = {res[0][0]:.4f}")
    return choix, pd.DataFrame(trace)


def entrainer(d, tg, m, n, graine, choix, apprentissage=("appr", "val")):
    """Entraine tous les modeles avec les reglages choisis. Renvoie R, pop, V et les scores."""
    dans = d["jeu"].isin(apprentissage)
    R = donnees.matrice(d[dans], m, n)
    t = donnees.etiquettes_sans_fuite(tg, d[~dans])
    S = {nom: scores(nom, choix.get(nom), R, t, graine=graine) for nom in MODELES[:5]}
    Ncf, Ncb = mo.minmax(S["ALS implicite"], R), mo.minmax(S["Contenu TF-IDF"], R)
    for nom in MODELES[5:]:
        S[nom] = scores(nom, choix[nom], R, t, Ncf, Ncb)
    V, vocab = mo.tfidf_etiquettes(t, n, choix["Contenu TF-IDF"]["df_min"])
    pop = np.asarray((R > 0).sum(axis=0)).ravel()
    return {"R": R, "pop": pop, "V": V, "vocab": vocab, "S": S, "Ncf": Ncf, "Ncb": Ncb}


def tete_catalogue(pop, part=0.2):
    """Tete = les 20 % d'artistes les plus ecoutes a l'apprentissage (seance 5)."""
    t = np.zeros(len(pop), bool)
    t[np.argsort(-pop, kind="stable")[:int(part * len(pop))]] = True
    return t
