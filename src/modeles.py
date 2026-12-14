"""Modeles : popularite, voisinage article, ALS implicite, contenu TF-IDF, hybrides.

Chaque fonction renvoie une matrice dense de scores (utilisateurs x artistes) calculee
sur l'apprentissage seul. Les artistes deja ecoutes sont ecartes par `top_k`.
"""
import numpy as np
import scipy.sparse as sp
from threadpoolctl import threadpool_limits


def transformer(R, mode):
    """Les ecoutes vont de 1 a plus de 300 000 : on compare trois ponderations."""
    X = R.copy().astype(np.float32)
    if mode == "binaire":
        X.data[:] = 1.0
    elif mode == "log":
        X.data = np.log1p(X.data)
    elif mode == "part":  # ecoutes rapportees a la moyenne de l'utilisateur
        s = np.asarray(X.sum(axis=1)).ravel() / np.maximum(np.diff(X.indptr), 1)
        X.data = X.data / np.repeat(s, np.diff(X.indptr))
    return X


def popularite(R):
    pop = np.asarray((R > 0).sum(axis=0)).ravel().astype(np.float32)
    return np.tile(pop, (R.shape[0], 1))


def normer(X):
    n = np.sqrt(np.asarray(X.multiply(X).sum(axis=1)).ravel())
    n[n == 0] = 1
    return sp.diags(1 / n) @ X


def voisinage_article(R, k=50, mode="log"):
    """Item-based, cosinus, k voisins (TP 2), en matrices creuses."""
    X = transformer(R, mode).tocsr()
    C = normer(X.T.tocsr()).tocsr()
    S = (C @ C.T).tocsr()
    S.setdiag(0); S.eliminate_zeros()
    for j in range(S.shape[0]):  # ne garder que les k plus proches voisins de chaque artiste
        a, b = S.indptr[j], S.indptr[j + 1]
        if b - a > k:
            v = S.data[a:b]
            v[np.argpartition(-v, k)[k:]] = 0
    S.eliminate_zeros()
    return np.asarray((X @ S.T).todense(), dtype=np.float32)


def als_implicite(R, facteurs=64, lam=1.0, alpha=1.0, mode="log", iterations=15, graine=0):
    """ALS pondere de Hu, Koren et Volinsky (2008), bibliotheque implicit."""
    from implicit.cpu.als import AlternatingLeastSquares
    X = transformer(R, mode)
    m = AlternatingLeastSquares(factors=facteurs, regularization=lam, alpha=alpha, iterations=iterations,
                                random_state=graine)
    with threadpool_limits(1, "blas"):  # recommande par la bibliotheque
        m.fit(X, show_progress=False)
    return np.asarray(m.user_factors @ m.item_factors.T, dtype=np.float32)


def als_numpy(R, facteurs=20, lam=1.0, alpha=1.0, mode="log", iterations=10, graine=0):
    """Meme modele ecrit a la main, comme au TP 3 : sert a controler la bibliotheque."""
    X = transformer(R, mode).tocsr()
    rng = np.random.default_rng(graine)
    P = rng.normal(0, 0.01, (X.shape[0], facteurs)); Q = rng.normal(0, 0.01, (X.shape[1], facteurs))

    def resoudre(F, M):
        FtF = F.T @ F + lam * np.eye(facteurs)
        out = np.zeros((M.shape[0], facteurs))
        for u in range(M.shape[0]):
            a, b = M.indptr[u], M.indptr[u + 1]
            if a == b:
                continue
            Fv, c = F[M.indices[a:b]], 1 + alpha * M.data[a:b]
            out[u] = np.linalg.solve(FtF + (Fv.T * (c - 1)) @ Fv, Fv.T @ c)
        return out

    Xt = X.T.tocsr()
    with threadpool_limits(1, "blas"):  # petits systemes : un seul fil est bien plus rapide
        for _ in range(iterations):
            P = resoudre(Q, X); Q = resoudre(P, Xt)
    return (P @ Q.T).astype(np.float32)


def tfidf_etiquettes(tg, n, df_min=2):
    """Un artiste = un document dont les mots sont ses etiquettes ; idf = log10(N / df)."""
    c = tg.groupby(["i", "tag"]).size().reset_index(name="tf")
    df = c.groupby("tag")["i"].nunique()
    vocab = {t: j for j, t in enumerate(sorted(df[df >= df_min].index))}
    c = c[c["tag"].isin(vocab)]
    N = c["i"].nunique()
    idf = {t: np.log10(N / df[t]) for t in vocab}
    v = np.log1p(c["tf"].values) * c["tag"].map(idf).values
    V = sp.csr_matrix((v, (c["i"].values, c["tag"].map(vocab).values)), shape=(n, len(vocab)))
    return normer(V).tocsr().astype(np.float32), list(vocab)


def contenu(R, V, mode="log"):
    """Profil = somme ponderee des vecteurs des artistes ecoutes ; score = cosinus."""
    P = normer(transformer(R, mode) @ V).tocsr()
    return np.asarray((P @ V.T).todense(), dtype=np.float32)


def minmax(S, R):
    """Scores ramenes entre 0 et 1 par utilisateur, sur les artistes non ecoutes (TP 4)."""
    T = S.astype(np.float32).copy()
    x = R.tocoo()
    T[x.row, x.col] = np.nan
    a, b = np.nanmin(T, axis=1, keepdims=True), np.nanmax(T, axis=1, keepdims=True)
    T = (T - a) / np.where(b > a, b - a, 1)
    return np.nan_to_num(T, nan=0.0)


def hybride_pondere(Ncf, Ncb, a):
    return a * Ncf + (1 - a) * Ncb


def hybride_commutation(Ncf, Ncb, pop, seuil):
    """Moins de `seuil` auditeurs a l'apprentissage : score de contenu, sinon collaboratif."""
    return np.where((pop < seuil)[None, :], Ncb, Ncf)


def top_k(S, R, k=10):
    """Les k meilleurs artistes non ecoutes, ordre deterministe. Renvoie une matrice u x k."""
    T = S.astype(np.float32).copy()
    x = R.tocoo()
    T[x.row, x.col] = -np.inf
    c = np.argpartition(-T, k, axis=1)[:, :k]
    c.sort(axis=1)  # a score egal, l'indice le plus petit passe devant
    o = np.argsort(-np.take_along_axis(T, c, axis=1), axis=1, kind="stable")
    return np.take_along_axis(c, o, axis=1)
