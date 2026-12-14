"""Moteur du demonstrateur : listes de chaque modele et explications lisibles (graine 0)."""
import json

import numpy as np
import pandas as pd

from . import donnees, equite as eq, modeles as mo, pipeline as pl

METHODE = "Places réservées, fin de liste"


class Moteur:
    def __init__(self, graine=0):
        ec, ar, tg = donnees.charger()
        self.noms = ar["name"].astype(str).values
        o = pd.read_csv(donnees.RACINE / "data/annotations/artist_origin.csv", keep_default_na=False)
        self.origine, self.pays = o["origine"].values, o["pays"].values
        self.G = self.origine == "africain"
        choix = json.loads((donnees.RACINE / "results/reglages.json").read_text(encoding="utf8"))[str(graine)]
        m, n = ec["u"].nunique(), len(ar)
        d = donnees.decouper(ec, graine)
        E = pl.entrainer(d, tg, m, n, graine, choix)
        t = donnees.etiquettes_sans_fuite(tg, d[d["jeu"] == "test"])
        self.V, self.vocab = mo.tfidf_etiquettes(t, n, 2)
        self.R, self.S, self.pop = E["R"], E["S"], E["pop"]
        self.N = mo.minmax(self.S["Hybride pondéré"], self.R)
        self.reserve = mo.minmax(mo.contenu(self.R, self.V, "log"), self.R) + 0.01 * self.N
        self.C = eq.candidats(self.N, self.R, self.G, reserve=self.reserve)
        self.A = mo.normer(mo.transformer(self.R, "log").T.tocsr()).tocsr()  # profils d'ecoute des artistes
        self.test = pl.pertinents(d, "test")

    def historique(self, u, k=10):
        r = self.R[u]
        return r.indices[np.argsort(-r.data)][:k]

    def liste(self, u, modele):
        return mo.top_k(self.S[modele][u:u + 1], self.R[u:u + 1], 10)[0]

    def liste_corrigee(self, u, places=1):
        if places == 0:
            return self.liste(u, "Hybride pondéré")
        return eq.minimum_garanti(self.N[u:u + 1], self.C[u:u + 1], self.G, places, reserve=self.reserve[u:u + 1])[0]

    def expliquer(self, u, i):
        """Artiste ecoute par u le plus proche de i (auditeurs communs, sinon etiquettes communes)."""
        h = self.R[u].indices
        s = np.asarray((self.A[h] @ self.A[i].T).todense()).ravel()
        c = np.asarray((self.V[h] @ self.V[i].T).todense()).ravel()
        if c.max() > 0.15:
            j = h[int(np.argmax(c))]
            x = np.asarray(self.V[i].multiply(self.V[j]).todense()).ravel()
            e = [self.vocab[t] for t in np.argsort(-x)[:2] if x[t] > 0]
            return f"parce que vous écoutez {self.noms[j]} (étiquettes communes : {', '.join(e)})"
        if s.max() > 0:
            j = h[np.argsort(-s)[:2]]
            return "parce que ses auditeurs écoutent aussi " + " et ".join(self.noms[j])
        return "parce que c'est une découverte : aucun lien direct avec vos écoutes"

    def tableau(self, u, L):
        rel = self.test.get(u, set())
        return pd.DataFrame([{"rang": r + 1, "artiste": self.noms[i], "africain": "oui" if self.G[i] else "", "pays": self.pays[i],
                              "écouté (test)": "oui" if i in rel else "", "explication": "Proposé " + self.expliquer(u, i)}
                             for r, i in enumerate(L)])
