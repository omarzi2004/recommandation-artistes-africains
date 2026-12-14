"""Figures et statistiques descriptives (uniquement a partir des donnees et de results/)."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from src import donnees

RES, FIG = donnees.RACINE / "results", donnees.RACINE / "results" / "figures"
VERT, OCRE, VIOLET, GRIS, ENCRE = "#00897B", "#D06F12", "#6A4CB8", "#B9BDBC", "#2B2F2E"
plt.rcParams.update({"font.family": "Calibri", "font.size": 12, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#8A8F8D", "text.color": ENCRE, "axes.labelcolor": ENCRE, "xtick.color": ENCRE,
                     "ytick.color": ENCRE, "axes.grid": True, "grid.color": "#E6E8E7", "axes.axisbelow": True,
                     "figure.dpi": 200, "savefig.bbox": "tight", "legend.frameon": False})
fr = lambda x, d=3: f"{x:.{d}f}".replace(".", ",")
virgule = matplotlib.ticker.FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",").replace("-", "\u2212"))


def enregistrer(nom):
    plt.savefig(FIG / f"{nom}.png"); plt.close()


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    ec, ar, tg = donnees.charger()
    o = pd.read_csv(donnees.RACINE / "data/annotations/artist_origin.csv")
    aud = ec.groupby("i").size().sort_values(ascending=False)
    m, n = ec["u"].nunique(), len(ar)
    stats = {"utilisateurs": m, "artistes": n, "relations": len(ec), "densite": len(ec) / (m * n),
             "part_top10pc": float(aud.head(n // 10).sum() / len(ec)), "un_auditeur": float((aud == 1).mean()),
             "artistes_par_utilisateur_mediane": float(ec.groupby("u").size().median()),
             "utilisateurs_50_artistes": float((ec.groupby("u").size() == 50).mean()),
             "ecoutes_mediane": float(ec["weight"].median()), "ecoutes_max": int(ec["weight"].max()),
             "artistes_sans_etiquette": float(1 - ar["artistID"].isin(tg["artistID"]).mean()),
             "attributions": len(tg), "auditeurs_moyen": float(aud.mean())}
    af_, caches, invisibles = o.index[o["origine"] == "africain"], [], []
    for g in range(5):  # ecoutes africaines cachees, dont celles d'artistes sans aucun auditeur a l'apprentissage
        d = donnees.decouper(ec, g)
        t = d[(d["jeu"] == "test") & d["i"].isin(af_)]
        caches.append(len(t)); invisibles.append(int((~t["i"].isin(d[d["jeu"] != "test"]["i"])).sum()))
    stats["africains_caches"], stats["africains_invisibles"] = float(np.mean(caches)), float(np.mean(invisibles))
    (RES / "statistiques.json").write_text(json.dumps(stats, indent=1), encoding="utf8")

    # 1. longue traine, artistes africains reperes
    fig, ax = plt.subplots(figsize=(7, 3.2))
    af = set(o[o["origine"] == "africain"].index)
    r = np.arange(1, n + 1)
    ax.plot(r, aud.values, color=GRIS, lw=3, label="Tous les artistes")
    p = [k for k, i in enumerate(aud.index) if i in af]
    ax.scatter(r[p], aud.values[p], s=26, color=OCRE, edgecolor="white", lw=.6, zorder=3, label="Artistes africains (113)")
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("Rang de popularité"); ax.set_ylabel("Nombre d'auditeurs")
    q = p[0]; ax.annotate("Seether (29)", (r[q], aud.values[q]), (r[q] * .28, 9), arrowprops=dict(arrowstyle="-", color=ENCRE, lw=.8))
    ax.legend(loc="upper right"); enregistrer("longue_traine")

    # 2. comparaison des modeles
    c = pd.read_csv(RES / "comparaison_par_graine.csv")
    ordre = c.groupby("modele")["NDCG"].mean().sort_values().index
    g = c.groupby("modele")
    fig, ax = plt.subplots(1, 2, figsize=(8.6, 3.2), sharey=True)
    for a, col, titre, f in ((ax[0], "NDCG", "NDCG@10", 1), (ax[1], "exposition", "Exposition des artistes africains (%)", 100)):
        mo_, sd = g[col].mean()[ordre] * f, g[col].std()[ordre] * f
        a.barh(ordre, mo_, height=.6, color=VERT if col == "NDCG" else OCRE)
        a.errorbar(mo_, range(len(ordre)), xerr=sd, fmt="none", ecolor=ENCRE, lw=1)
        for y, (v, s) in enumerate(zip(mo_, sd)):
            a.text(v + s + mo_.max() * .02, y, fr(v, 3 if f == 1 else 2), va="center", fontsize=11)
        a.set_title(titre, fontsize=12, loc="left"); a.grid(axis="y", visible=False); a.xaxis.set_major_formatter(virgule)
        a.set_xlim(0, (mo_ + sd).max() * 1.2)
    part = float(o["origine"].eq("africain").mean() * 100)
    ax[1].axvline(part, color=ENCRE, ls="--", lw=1); ax[1].text(part - .01, 2.5, "part dans le\ncatalogue : 0,64", fontsize=10, va="center", ha="right")
    fig.tight_layout(); enregistrer("comparaison_modeles")

    # 3. courbe centrale : exposition contre cout
    k = pd.read_csv(RES / "cout_reclassement.csv")
    fig, ax = plt.subplots(figsize=(7.4, 3.7))
    for meth, coul, mk in (("Bonus pour tous", VERT, "o"), ("Places réservées, fin de liste", OCRE, "s"), ("Longue traîne (témoin)", "#7A807E", "D"), ("Goût personnel (cours)", VIOLET, "^")):
        x = k[(k["methode"] == meth) & (k["exposition"] < .22)].sort_values("parametre")
        x = pd.concat([k[k["methode"] == "Sans correction"], x])
        ax.plot(x["exposition"] * 100, x["delta_relatif"] * 100, color=coul, marker=mk, ms=7, lw=2, mec="white", label=meth)
    y = k[(k["methode"] == "Places réservées, fin de liste") & (k["parametre"] == 1)].iloc[0]
    x0, y0 = y["exposition"] * 100, y["delta_relatif"] * 100
    ax.annotate(f"1 place réservée : {fr(x0, 1)} % d'exposition,\n\u2212{fr(-y0, 1)} % de NDCG@10", (x0, y0), (8.6, -1.1), va="center",
                arrowprops=dict(arrowstyle="-", color=ENCRE, lw=.8, shrinkB=6))
    ax.axhline(-5, color=ENCRE, ls="--", lw=1); ax.text(21, -4.85, "budget fixé : \u22125 %", ha="right", va="bottom", fontsize=10)
    ax.set_xlim(-.6, 21.3); ax.set_ylim(-10.6, .7)
    ax.set_xlabel("Exposition des artistes africains dans le top 10 (%)"); ax.set_ylabel("Variation du NDCG@10 (%)")
    ax.legend(loc="lower left", bbox_to_anchor=(.05, 0)); ax.xaxis.set_major_formatter(virgule); ax.yaxis.set_major_formatter(virgule)
    enregistrer("exposition_cout")


if __name__ == "__main__":
    main()
