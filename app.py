"""Demonstrateur. Lancement : streamlit run app.py"""
import json
import pathlib

import pandas as pd
import streamlit as st

from src.demo import Moteur
from src.pipeline import MODELES

st.set_page_config(page_title="Radio dakaroise : artistes africains", layout="wide")
moteur = st.cache_resource(show_spinner="Entraînement des modèles (moins d'une minute)…")(Moteur)()

st.title("Mieux exposer les artistes africains")
gauche, droite = st.columns([1, 3])
with gauche:
    exemples = json.loads((pathlib.Path(__file__).parent / "results/demo_profils.json").read_text(encoding="utf8"))
    choix = st.selectbox("Auditeur", [*exemples, "Autre numéro"])
    u = exemples.get(choix)
    if u is None:
        u = int(st.number_input("Numéro (0 à 1891)", 0, 1891, 0))
    places = st.slider("Places réservées aux artistes africains", 0, 3, 1)
    st.markdown("**Ses artistes les plus écoutés**")
    st.write(", ".join(moteur.noms[i] for i in moteur.historique(u)))
with droite:
    corrigee, modeles = st.tabs(["Liste corrigée", "Liste de chaque modèle"])
    with corrigee:
        t = moteur.tableau(u, moteur.liste_corrigee(u, places)).drop(columns="africain")
        st.table(t, hide_index=True)
    with modeles:
        noms = [m for m in MODELES if m != "Aléatoire"]
        listes = {m: moteur.tableau(u, moteur.liste(u, m)) for m in noms}
        colonnes = {m: t["artiste"] + t["écouté (test)"].map(lambda x: " ✓" if x else "") for m, t in listes.items()}
        st.table(pd.DataFrame({"rang": range(1, 11), **colonnes}), hide_index=True)
    st.caption("« Écouté (test) » ou ✓ : l'auditeur écoute vraiment cet artiste, mais l'écoute était cachée au modèle.")
