"""Reglage des hyperparametres sur la validation, pour chaque graine (sans lire le test)."""
import json, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pandas as pd
from src import donnees, pipeline as pl

GRAINES = range(5)


def main():
    ec, ar, tg = donnees.charger()
    m, n = ec["u"].nunique(), len(ar)
    choix, traces = {}, []
    for g in GRAINES:
        t0 = time.time()
        c, tr = pl.regler(donnees.decouper(ec, g), tg, m, n, g, journal=lambda s: print(s, flush=True))
        choix[g] = c; traces.append(tr)
        print(f"graine {g} : {time.time() - t0:.0f} s", flush=True)
    res = donnees.RACINE / "results"
    (res / "reglages.json").write_text(json.dumps(choix, ensure_ascii=False, indent=1), encoding="utf8")
    pd.concat(traces).to_csv(res / "grille_validation.csv", index=False, encoding="utf-8-sig")


if __name__ == "__main__":
    main()
