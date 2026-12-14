"""Re-classement en faveur des artistes africains (seance 5) et variantes."""
import numpy as np

from .modeles import top_k


def candidats(N, R, groupe, n_tous=100, n_groupe=20, reserve=None):
    """100 meilleurs candidats, plus les n_groupe meilleurs artistes du groupe.

    `reserve` : scores utilises pour choisir les artistes du groupe (par defaut N).
    """
    L = top_k(N, R, n_tous)
    if not n_groupe:
        return [np.array(l) for l in L]
    g = np.flatnonzero(groupe)
    S = (N if reserve is None else reserve)[:, g]
    Lg = g[top_k(S, R[:, g], min(n_groupe, len(g) - 1))]
    return [np.concatenate([a, b[~np.isin(b, a)]]) for a, b in zip(L, Lg)]


def glouton(N, C, groupe, gout, lam, k=10):
    """score final = (1 - lam) * score + lam * gout(categorie) * (1 - part deja dans la liste).

    Formule de la seance 5 (Abdollahpouri et al., 2019, variante lissee), deux categories :
    africain / autre. `gout` : vecteur, gout de chaque utilisateur pour la categorie africaine.
    """
    L = np.zeros((len(C), k), dtype=int)
    for u, c in enumerate(C):
        s, g = N[u, c].astype(float), groupe[c]
        pris, libres = [], np.ones(len(c), bool)
        nb = 0
        for r in range(k):
            part = nb / r if r else 0.0
            part_autre = (r - nb) / r if r else 0.0
            b = np.where(g, gout[u] * (1 - part), (1 - gout[u]) * (1 - part_autre))
            f = np.where(libres, (1 - lam) * s + lam * b, -np.inf)
            j = int(np.argmax(f))
            pris.append(c[j]); libres[j] = False; nb += bool(g[j])
        L[u] = pris
    return L


def minimum_garanti(N, C, groupe, m, k=10, rangs=None, reserve=None):
    """Au moins m artistes africains, places reservees `rangs` (base 0).

    `reserve` : scores qui ordonnent les artistes du groupe (par defaut N).
    """
    reserve = N if reserve is None else reserve
    rangs = list(range(k - m, k)) if rangs is None else rangs
    L = np.zeros((len(C), k), dtype=int)
    for u, c in enumerate(C):
        o = c[np.argsort(-N[u, c], kind="stable")]
        base = list(o[:k])
        manque = m - int(groupe[base].sum())
        if manque > 0:
            dispo = c[groupe[c] & ~np.isin(c, base)]
            ajout = list(dispo[np.argsort(-reserve[u, dispo], kind="stable")][:manque])
            # on retire les derniers non africains, puis on insere aux rangs reserves
            for _ in ajout:
                j = max(p for p, i in enumerate(base) if not groupe[i]); base.pop(j)
            for p, i in zip(rangs[-len(ajout):] if ajout else [], ajout):
                base.insert(min(p, len(base)), i)
        L[u] = base
    return L
