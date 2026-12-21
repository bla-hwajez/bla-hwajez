"""Lecture des fichiers de données du dépôt (centres et priorité par région)."""
from pathlib import Path

import pandas as pd
import streamlit as st

# Racine du dépôt. Ce fichier est dans dashboard/components/ : on remonte de
# deux dossiers pour retrouver processed/, Roger_Data/, data/ref/...
RACINE = Path(__file__).resolve().parents[2]


@st.cache_data
def charger_centres():
    """Lit processed/centres.csv : un centre par ligne (COAPH, ESSP, hôpitaux),
    avec son nom, sa région, sa province et ses coordonnées GPS.
    Le téléphone est lu comme du texte pour garder le 0 du début."""
    chemin = RACINE / "processed" / "centres.csv"
    return pd.read_csv(chemin, dtype={"telephone": str})


@st.cache_data
def charger_priorite():
    """Lit Roger_Data/processed/priorite_territoriale_region.csv : une ligne par
    région, avec son score de priorité et les indicateurs qui le composent."""
    chemin = RACINE / "Roger_Data" / "processed" / "priorite_territoriale_region.csv"
    return pd.read_csv(chemin)


def format_nombre(n):
    """Écrit un nombre à la française : 3512 devient « 3 512 ».
    L'espace est insécable, pour que le nombre ne soit jamais coupé en fin de ligne."""
    return f"{int(n):,}".replace(",", "\u00a0")


@st.cache_data
def charger_sources():
    """Lit sources.csv (à la racine du dépôt) et garde les jeux de données utilisés
    par le site. On écarte les fiches de l'assistant (kb/), les chiffres du pitch
    et le fichier fusionné, qui n'ajoutent pas de source."""
    sources = pd.read_csv(RACINE / "sources.csv")
    ecartes = (
        sources["fichier_produit"].str.startswith("kb/")
        | (sources["fichier_produit"] == "chiffres_pitch.md")
        | sources["fichier_produit"].str.startswith("processed/centres.csv")
    )
    return sources[~ecartes].reset_index(drop=True)
