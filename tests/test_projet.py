"""Exemples calcules a la main dans le cours, absence de fuite, re-classement."""
import numpy as np
import pytest
import scipy.sparse as sp

from src import donnees, equite, metriques as me, modeles as mo


def test_td1_khady():
    r = {0: ["Telephone", "Sac", "Livre", "Chargeur", "Ecouteurs"]}
    m = me.par_utilisateur(r, {0: {"Pagne wax", "Sac"}}, k=5)
    assert m["P"][0] == pytest.approx(0.2) and m["R"][0] == pytest.approx(0.5)


def test_seance5_ndcg_aminata():
    rel = {"a", "b", "c"}
    l1, l2 = ["a", "x", "b", "c", "y"], ["x", "y", "a", "b", "c"]
    m = me.par_utilisateur({0: l1, 1: l2}, {0: rel, 1: rel}, k=5)
    assert m["NDCG"].round(3).tolist() == [0.906, 0.618]


def test_seance5_mrr():
    r = {0: ["p", "x", "p2"], 1: ["x", "p", "y"], 2: ["x", "y", "z"]}
    m = me.par_utilisateur(r, {0: {"p", "p2"}, 1: {"p"}, 2: {"q"}}, k=3)
    assert m["MRR"].mean() == pytest.approx(0.5)


def test_td5_couverture_traine_popularite():
    pop = np.array([120, 95, 40, 30, 20, 15, 12, 10, 8, 5])
    tete = np.arange(10) < 2
    A = np.array([[0, 2, 1], [0, 1, 3], [0, 1, 2], [1, 0, 4]])
    r = me.catalogue(A, pop, 120, tete)
    assert r["couverture"] == pytest.approx(0.5)
    assert r["longue_traine"] == pytest.approx(1 / 3)


def test_seance5_reclassement_ibrahima():
    """A, B, D connus ; C, E peu connus ; gout 0,4 pour le peu connu ; attendu A, C, B."""
    N = np.array([[1.0, 0.9, 0.6, 0.8, 0.4]])
    g = np.array([False, False, True, False, True])
    L = equite.glouton(N, [np.arange(5)], g, np.array([0.4]), 0.5, k=3)
    assert L[0].tolist() == [0, 2, 1]


def test_seance4_tfidf():
    import pandas as pd
    t = pd.DataFrame({"i": [0, 1, 2, 3, 0], "tag": ["wolof", "danse", "wolof", "wolof", "sabar"]})
    V, vocab = mo.tfidf_etiquettes(t, 4, df_min=1)
    x = V[0].toarray()[0]  # idf sabar = log10(4), idf wolof = log10(4/3)
    assert x[vocab.index("sabar")] / x[vocab.index("wolof")] == pytest.approx(np.log10(4) / np.log10(4 / 3), rel=1e-4)


def test_minimum_garanti():
    N = np.arange(20, 0, -1, dtype=float)[None, :]
    g = np.zeros(20, bool); g[[15, 17]] = True
    L = equite.minimum_garanti(N, [np.arange(20)], g, 1)
    assert L[0].tolist() == list(range(9)) + [15]
    assert len(set(L[0])) == 10


@pytest.fixture(scope="module")
def jeu():
    return donnees.charger()


def test_effectifs_annonces(jeu):
    ec, ar, _ = jeu
    assert (ec["u"].nunique(), len(ar), len(ec)) == (1892, 17632, 92834)


def test_pas_de_fuite(jeu):
    ec, ar, tg = jeu
    d = donnees.decouper(ec, 0)
    couples = {j: set(zip(x["u"], x["i"])) for j, x in d.groupby("jeu")}
    assert not couples["appr"] & couples["test"] and not couples["val"] & couples["test"]
    assert not couples["appr"] & couples["val"]
    caches = d[d["jeu"] != "appr"]
    propre = donnees.etiquettes_sans_fuite(tg, caches)
    assert not set(zip(propre["u"], propre["i"])) & set(zip(caches["u"], caches["i"]))
    assert len(propre) < len(tg)


def test_jamais_un_artiste_deja_ecoute(jeu):
    ec, ar, _ = jeu
    d = donnees.decouper(ec, 0)
    R = donnees.matrice(d[d["jeu"] == "appr"], 1892, len(ar))
    L = mo.top_k(mo.popularite(R), R, 10)
    assert R[np.repeat(np.arange(1892), 10), L.ravel()].sum() == 0


def test_als_bibliotheque_et_manuel_proches():
    rng = np.random.default_rng(0)
    G = np.kron(np.eye(2), np.ones((20, 15))) * (rng.random((40, 30)) < 0.6)
    R = sp.csr_matrix(G)
    a, b = mo.als_implicite(R, 4, 1.0, 1.0, "binaire"), mo.als_numpy(R, 4, 1.0, 1.0, "binaire")
    assert np.corrcoef(a.ravel(), b.ravel())[0, 1] > 0.95
