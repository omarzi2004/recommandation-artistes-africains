"""Comparaison des modeles, mesure du biais et re-classement, sur 5 graines.

Les reglages (modeles et lambda) viennent de la validation ; le test est lu une seule fois par graine.
"""
import json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import numpy as np
import pandas as pd
from src import donnees, equite as eq, metriques as me, modeles as mo, pipeline as pl

RES = donnees.RACINE / "results"
BASE = "Hybride pondéré"
LAMBDAS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
BUDGET = 0.05  # perte relative maximale de NDCG@10 acceptee, fixee avant les experiences
SEETHER = 490


def preparer(E, tg_propre, n, G):
    """Elements communs a toutes les methodes de re-classement."""
    V2, _ = mo.tfidf_etiquettes(tg_propre, n, 2); E["V2"] = V2  # vocabulaire complet : garde mbalax, gnawa...
    E["reserve"] = mo.minmax(mo.contenu(E["R"], V2, "log"), E["R"]) + 0.01 * mo.minmax(E["S"][BASE], E["R"])
    E["N"] = mo.minmax(E["S"][BASE], E["R"])
    X = E["R"] > 0
    nb = np.asarray(X.sum(axis=1)).ravel()
    E["traine"] = ~pl.tete_catalogue(E["pop"])
    E["gout_af"] = np.asarray(X[:, G].sum(axis=1)).ravel() / nb
    E["gout_tr"] = np.asarray(X[:, E["traine"]].sum(axis=1)).ravel() / nb
    return E


def listes(E, G):
    """Toutes les listes re-classees : cle (methode, parametre)."""
    N, R = E["N"], E["R"]
    C100 = eq.candidats(N, R, G, n_groupe=0)
    C120 = eq.candidats(N, R, G, n_groupe=20, reserve=E["reserve"])
    moitie = np.full(R.shape[0], 0.5)
    L = {("Sans correction", 0.0): mo.top_k(N, R, pl.K)}
    for l in LAMBDAS[1:]:
        L["Goût personnel (cours)", l] = eq.glouton(N, C100, G, E["gout_af"], l)
        L["Bonus pour tous", l] = eq.glouton(N, C120, G, moitie, l)
        L["Longue traîne (témoin)", l] = eq.glouton(N, C100, E["traine"], E["gout_tr"], l)
    for nb in (1, 2, 3):
        L["Places réservées, fin de liste", nb] = eq.minimum_garanti(N, C120, G, nb, reserve=E["reserve"])
        L["Places réservées, milieu de liste", nb] = eq.minimum_garanti(N, C120, G, nb, rangs=[2, 4, 6][:nb], reserve=E["reserve"])
    return L


def mesurer(L, rel, G, i_seether):
    q = me.par_utilisateur(L, rel, pl.K)
    r = {c: float(v.mean()) for c, v in q.items()}
    r.update(me.exposition(L, G))
    sans = G.copy(); sans[i_seether] = False
    r["exposition_sans_seether"] = me.exposition(L, sans)["exposition"]
    nb = np.bincount(L[G[L]], minlength=len(G)) if G[L].any() else np.zeros(len(G))
    r["part_premier_artiste"] = float(nb.max() / max(nb.sum(), 1))
    # artistes africains reellement ecoutes (test) et retrouves dans les listes
    caches = {(u, i) for u, s in rel.items() for i in s if G[i]}
    r["africains_caches"] = len(caches)
    r["africains_retrouves"] = sum(i in L[u] for u, i in caches)
    r["africains_caches_sans_seether"] = sum(i != i_seether for _, i in caches)
    r["africains_retrouves_sans_seether"] = sum(i in L[u] for u, i in caches if i != i_seether)
    return r, q


def main():
    ec, ar, tg = donnees.charger()
    m, n = ec["u"].nunique(), len(ar)
    choix = json.loads((RES / "reglages.json").read_text(encoding="utf8"))
    o = pd.read_csv(donnees.RACINE / "data/annotations/artist_origin.csv")["origine"].values
    G, GD = o == "africain", np.isin(o, ["africain", "diaspora"])
    i_s = int(np.flatnonzero(ar["artistID"] == SEETHER)[0])
    comp, rec, val, util, groupes, biblio, naifs = [], [], [], [], [], [], []
    for g, c in choix.items():
        g, t0 = int(g), time.time()
        d = donnees.decouper(ec, g)
        # --- validation : choix du parametre de chaque methode de re-classement
        E = pl.entrainer(d, tg, m, n, g, c, ("appr",))
        E = preparer(E, donnees.etiquettes_sans_fuite(tg, d[d["jeu"] != "appr"]), n, G)
        rel = pl.pertinents(d, "val")
        for (meth, p), L in listes(E, G).items():
            val.append({"graine": g, "methode": meth, "parametre": p, **mesurer(L, rel, G, i_s)[0]})
        print(f"  validation {time.time() - t0:.0f} s", flush=True)
        # --- test
        E = pl.entrainer(d, tg, m, n, g, c)
        E = preparer(E, donnees.etiquettes_sans_fuite(tg, d[d["jeu"] == "test"]), n, G)
        rel, tete = pl.pertinents(d, "test"), ~E["traine"]
        us = np.array(sorted(rel))
        pop_profil = np.asarray((E["R"] > 0) @ E["pop"]).ravel() / np.diff(E["R"].indptr)
        tiers = np.digitize(pop_profil[us], np.quantile(pop_profil[us], [1 / 3, 2 / 3]))
        auditeur_af = E["gout_af"][us] > 0
        for nom, S in E["S"].items():
            L = mo.top_k(S, E["R"], pl.K)
            r, q = mesurer(L, rel, G, i_s)
            r["exposition_diaspora_incluse"] = me.exposition(L, GD)["exposition"]
            comp.append({"graine": g, "modele": nom, **r, **me.catalogue(L, E["pop"], m, tete, E["V2"])})
            for k, lib in enumerate(["goûts de niche", "intermédiaires", "goûts grand public"]):
                groupes.append({"graine": g, "modele": nom, "groupe": lib, "NDCG": float(q["NDCG"][tiers == k].mean()), "n": int((tiers == k).sum())})
            util.append(pd.DataFrame({"graine": g, "u": us, "cle": nom, "NDCG": q["NDCG"], "auditeur_africain": auditeur_af}))
        # reference naive d'une place reservee : a chacun, l'artiste africain le plus ecoute qu'il n'a pas encore
        ia = np.flatnonzero(G)
        score = np.where(E["R"][:, ia].toarray() > 0, -1, E["pop"][ia])
        unique = ia[score.argmax(axis=1)]
        naifs.append(sum(unique[u] in s for u, s in rel.items()))
        for nom_def, groupe in (("africain", G), ("africain + diaspora", GD)):
            if nom_def != "africain":
                E = preparer(E, donnees.etiquettes_sans_fuite(tg, d[d["jeu"] == "test"]), n, groupe)
            for (meth, p), L in listes(E, groupe).items():
                r, q = mesurer(L, rel, groupe, i_s)
                rec.append({"graine": g, "definition": nom_def, "methode": meth, "parametre": p, **r,
                            **me.catalogue(L, E["pop"], m, tete)})
                if nom_def == "africain":
                    util.append(pd.DataFrame({"graine": g, "u": us, "cle": f"{meth}|{float(p)}", "NDCG": q["NDCG"], "auditeur_africain": auditeur_af}))
        if g == 0:  # controle : notre ALS ecrit a la main contre la bibliotheque, memes reglages
            S = mo.als_numpy(E["R"], **c["ALS implicite"], iterations=15)
            biblio = [pl.ndcg(S, E["R"], rel), pl.ndcg(E["S"]["ALS implicite"], E["R"], rel)]
        print(f"graine {g} : {time.time() - t0:.0f} s", flush=True)

    ecrire = lambda l, f: pd.DataFrame(l).to_csv(RES / f, index=False, encoding="utf-8-sig")
    ecrire(comp, "comparaison_par_graine.csv"); ecrire(rec, "reclassement_par_graine.csv")
    ecrire(val, "reclassement_validation.csv"); ecrire(groupes, "ndcg_par_groupe.csv")
    U = pd.concat(util)

    # --- parametre retenu : exposition maximale sous le budget de perte, lu sur la validation
    v = pd.DataFrame(val).groupby(["methode", "parametre"])[["NDCG", "exposition"]].mean()
    ref = v.loc[("Sans correction", 0.0), "NDCG"]
    ok = v[v["NDCG"] >= (1 - BUDGET) * ref].reset_index()
    ok = ok[ok["methode"] != "Sans correction"]
    retenus = ok.sort_values("exposition").groupby("methode").tail(1).set_index("methode")["parametre"].to_dict()

    # --- cout sur le test : moyenne par auditeur sur les graines, puis bootstrap sur les auditeurs
    P = U.pivot_table(index="u", columns="cle", values="NDCG")
    af = U[U["cle"] == BASE].groupby("u")["auditeur_africain"].max().reindex(P.index).values
    base, cout = P["Sans correction|0.0"], []
    R = pd.DataFrame(rec)[lambda x: x["definition"] == "africain"].groupby(["methode", "parametre"]).mean(numeric_only=True)
    for (meth, p), r in R.iterrows():
        x = P[f"{meth}|{float(p)}"]
        dm, lo, hi = me.bootstrap_apparie(base, x)
        cout.append({"methode": meth, "parametre": p, "retenu": retenus.get(meth) == p, "NDCG": r["NDCG"], "exposition": r["exposition"],
                     "auditeurs_touches": r["auditeurs_touches"], "artistes_distincts": r["artistes_distincts"],
                     "delta": dm, "ic_bas": lo, "ic_haut": hi, "delta_relatif": dm / base.mean(),
                     "delta_rel_bas": lo / base.mean(), "delta_rel_haut": hi / base.mean(),
                     "delta_auditeurs_africains": float((x - base)[af].mean()), "delta_autres": float((x - base)[~af].mean())})
    ecrire(cout, "cout_reclassement.csv")
    ecart = {}
    for a, b in (("ALS implicite", BASE), ("Voisinage article", "ALS implicite"), ("Popularité", BASE)):
        ecart[f"{b} - {a}"] = me.bootstrap_apparie(P[a], P[b])
    bilan = {"parametres_retenus": retenus, "budget": BUDGET, "ecarts_ndcg": ecart, "auditeurs_africains": int(af.sum()),
             "als_manuel_vs_bibliotheque": biblio, "base": BASE,
             "africains_retrouves_plus_ecoute_pour_tous": float(np.mean(naifs))}
    (RES / "bilan.json").write_text(json.dumps(bilan, ensure_ascii=False, indent=1), encoding="utf8")
    print(json.dumps(bilan, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
