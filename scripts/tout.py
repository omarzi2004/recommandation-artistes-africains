"""Reproduit tous les resultats, du telechargement des donnees a la note."""
import pathlib, subprocess, sys, time

ici = pathlib.Path(__file__).resolve().parent
for d in ("results/figures", "rapport"):
    (ici.parent / d).mkdir(parents=True, exist_ok=True)
ETAPES = ["01_candidats", "01_origine", "02_reglages", "03_experiences", "04_figures", "05_demo", "07_note"]

for e in ETAPES:
    t = time.time()
    print(f"--- {e}", flush=True)
    subprocess.run([sys.executable, "-W", "ignore", str(ici / f"{e}.py")], check=True, cwd=ici.parent)
    print(f"    {time.time() - t:.0f} s", flush=True)
