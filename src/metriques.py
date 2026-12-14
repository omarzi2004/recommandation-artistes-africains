"""Metriques du cours (seances 1, 4 et 5), gains 0/1."""
import numpy as np


def remises(k):
    return 1.0 / np.log2(np.arange(2, k + 2))


def par_utilisateur(recos, pertinents, k=10):
    """recos : dict u -> liste ordonnee ; pertinents : dict u -> ensemble non vide.

    Renvoie un dict de vecteurs (une valeur par utilisateur evalue, u croissant).
    """
    w = remises(k)
    out = {"P": [], "R": [], "NDCG": [], "MRR": []}
    for u in sorted(pertinents):
        rel = pertinents[u]
        t = np.array([1.0 if i in rel else 0.0 for i in recos[u][:k]])
        dcg = float((t * w[:len(t)]).sum())
        idcg = float(w[:min(len(rel), k)].sum())
        out["P"].append(t.sum() / k)
        out["R"].append(t.sum() / len(rel))
        out["NDCG"].append(dcg / idcg)
        out["MRR"].append(1.0 / (np.argmax(t) + 1) if t.any() else 0.0)
    return {c: np.array(v) for c, v in out.items()}


def catalogue(L, pop, n_utilisateurs, tete, V=None):
    """L : matrice utilisateurs x k d'indices d'articles recommandes."""
    n = len(pop)
    distincts = np.unique(L)
    p = np.maximum(pop, 1) / n_utilisateurs  # jamais ecoute a l'apprentissage : compte comme 1 auditeur
    r = {"couverture": len(distincts) / n,
         "popularite_moy": float(pop[L].mean()),
         "longue_traine": float((~tete[L]).mean()),
         "nouveaute": float(-np.log2(p[L]).mean())}
    if V is not None:
        div = []
        for l in L:
            X = V[l]
            S = (X @ X.T).toarray()
            k = len(l)
            div.append(1 - (S.sum() - np.trace(S)) / (k * (k - 1)))
        r["diversite"] = float(np.mean(div))
    return r


def exposition(L, groupe):
    """Exposition d'un groupe d'artistes (vecteur booleen) dans les listes L."""
    w = remises(L.shape[1])
    G = groupe[L]
    return {"part_places": float(G.mean()),
            "exposition": float((G * w).sum() / (w.sum() * len(L))),
            "auditeurs_touches": float(G.any(axis=1).mean()),
            "artistes_distincts": int(len(np.unique(L[G])))}


def bootstrap_apparie(a, b, tirages=2000, graine=0):
    """Difference moyenne b - a et intervalle a 95 % (reechantillonnage des utilisateurs)."""
    rng = np.random.default_rng(graine)
    d = np.asarray(b) - np.asarray(a)
    m = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(tirages)])
    return float(d.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))
