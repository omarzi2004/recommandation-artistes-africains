"""Chargement, nettoyage et decoupage du jeu HetRec 2011 Last.fm 2K."""
import hashlib
import pathlib
import ssl
import urllib.request
import zipfile

import numpy as np
import pandas as pd
import scipy.sparse as sp

RACINE = pathlib.Path(__file__).resolve().parents[1]
BRUT = RACINE / "data" / "raw"
URL = "https://files.grouplens.org/datasets/hetrec2011/hetrec2011-lastfm-2k.zip"
SHA256 = "6738f48195667ff03caaab4d32ca9a3133d8cc026b7c3cdaf6ce1010e913c59c"


def telecharger():
    """Telecharge l'archive si besoin et verifie son empreinte."""
    f = BRUT / "hetrec2011-lastfm-2k.zip"
    BRUT.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        try:
            import certifi  # certaines machines Windows n'ont pas l'autorite racine de GroupLens
            ctx = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            ctx = ssl.create_default_context()
        f.write_bytes(urllib.request.urlopen(URL, context=ctx, timeout=120).read())
    if hashlib.sha256(f.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Empreinte SHA-256 inattendue : supprimer l'archive et recommencer.")
    return f


def charger():
    """Renvoie (ecoutes, artistes, etiquettes) avec des indices u et i contigus."""
    z = zipfile.ZipFile(telecharger())
    lire = lambda n, enc="utf-8": pd.read_csv(z.open(n), sep="\t", encoding=enc, quoting=3)
    ec = lire("user_artists.dat").drop_duplicates(["userID", "artistID"])
    ec = ec[ec["weight"] > 0]
    ar = lire("artists.dat")[["id", "name"]].rename(columns={"id": "artistID"})
    ar = ar[ar["artistID"].isin(ec["artistID"])].sort_values("artistID").reset_index(drop=True)
    us = {u: k for k, u in enumerate(sorted(ec["userID"].unique()))}
    it = {a: k for k, a in enumerate(ar["artistID"])}
    ec = ec.assign(u=ec["userID"].map(us), i=ec["artistID"].map(it)).reset_index(drop=True)
    tg = lire("user_taggedartists.dat")[["userID", "artistID", "tagID"]].drop_duplicates()
    tg = tg.merge(lire("tags.dat", "latin-1"), on="tagID")
    tg = tg[tg["artistID"].isin(it)]
    tg = tg.assign(u=tg["userID"].map(us), i=tg["artistID"].map(it), tag=tg["tagValue"].str.lower().str.strip())
    return ec, ar, tg.reset_index(drop=True)


def matrice(df, m, n, valeurs=None):
    v = df["weight"].values.astype(float) if valeurs is None else valeurs
    return sp.csr_matrix((v, (df["u"].values, df["i"].values)), shape=(m, n))


def decouper(ec, graine, part_test=0.2, part_val=0.1):
    """Decoupage aleatoire par utilisateur (les ecoutes ne sont pas datees).

    Renvoie une colonne 'jeu' : appr, val ou test. Un utilisateur qui a moins de
    5 artistes reste entierement en apprentissage.
    """
    rng = np.random.default_rng(graine)
    d = ec.assign(h=rng.random(len(ec))).sort_values(["u", "h"])
    rang = d.groupby("u").cumcount().values
    taille = d.groupby("u")["i"].transform("size").values
    nt, nv = np.floor(part_test * taille), np.floor(part_val * taille)
    jeu = np.where(rang < nt, "test", np.where(rang < nt + nv, "val", "appr"))
    jeu[taille < 5] = "appr"
    return d.drop(columns="h").assign(jeu=jeu).sort_index()


def etiquettes_sans_fuite(tg, caches):
    """Retire les etiquettes posees par u sur un artiste cache pour u (validation ou test)."""
    cle = set(zip(caches["u"], caches["i"]))
    garde = [(u, i) not in cle for u, i in zip(tg["u"], tg["i"])]
    return tg[garde]
