"""Identité visuelle du site Bla Hwajez : couleurs, polices et style."""
from pathlib import Path

import streamlit as st

# Palette du projet (réutilisée plus tard pour les cartes et les graphiques).
COULEURS = {
    "sable": "#F3EDE2",        # fond des pages (couleur papier)
    "sable_fonce": "#E9E0CF",  # zones secondaires, bandeaux
    "encre": "#12302F",        # texte principal
    "encre_douce": "#4A5E5C",  # texte secondaire (légendes, sources)
    "terracotta": "#A8432A",   # accent : liens, boutons, étiquettes
    "sarcelle": "#1F6F6B",     # couleur des données (centres, graphiques)
    "filet": "#C9BFAA",        # fines lignes de séparation
}

# Dégradé pour les cartes colorées par score : du clair (priorité faible)
# au foncé (priorité forte). Une seule teinte qui s'assombrit : on n'oppose
# pas rouge et vert, donc lisible aussi par les personnes daltoniennes.
RAMPE_PRIORITE = ["#F3E6D3", "#E8C39E", "#D68C5E", "#B5532F", "#6E2A16"]

# Chargement des polices depuis Google Fonts (doit rester la première règle CSS).
_POLICES = (
    "@import url('https://fonts.googleapis.com/css2?"
    "family=Atkinson+Hyperlegible:ital,wght@0,400;0,700;1,400"
    "&family=Fraunces:opsz,wght@9..144,400;9..144,600&display=swap');"
)

# Variables CSS : chaque couleur de COULEURS devient utilisable dans le CSS
# sous la forme var(--nom), par exemple var(--encre).
_VARIABLES = ":root {" + "".join(
    f"--{nom}: {valeur};" for nom, valeur in COULEURS.items()
) + "}"

# Les règles de style sont dans le fichier style.css, à côté de celui-ci.
_CSS = (Path(__file__).parent / "style.css").read_text(encoding="utf-8")


def _injecter_style():
    """Injecte le style dans la page. À appeler une fois, juste après
    st.set_page_config(), au début de chaque page du site."""
    st.markdown(f"<style>{_POLICES}{_VARIABLES}{_CSS}</style>", unsafe_allow_html=True)


def etiquette(texte):
    """Affiche une petite étiquette en majuscules au-dessus d'un titre
    (par exemple « Hackathon Open Data · 2026 »)."""
    st.markdown(f'<p class="etiquette">{texte}</p>', unsafe_allow_html=True)


def filet():
    """Affiche le court trait épais qui sépare un titre du texte."""
    st.markdown('<div class="filet-epais"></div>', unsafe_allow_html=True)


# Pages du site, dans l'ordre d'affichage : (fichier, texte du lien).
_PAGES = [
    ("Accueil.py", "Accueil"),
    ("pages/1_Carte_des_centres.py", "Carte des centres"),
    ("pages/2_Tableau_de_bord.py", "Tableau de bord"),
    ("pages/9_Sources_et_méthode.py", "Sources et méthode"),
]


def navigation():
    """Menu de navigation en haut de page : un lien par page, sur une même ligne.
    Il reste utilisable même si la barre latérale est fermée."""
    # On n'affiche que les pages dont le fichier existe (le tableau de bord peut être absent).
    pages = [page for page in _PAGES if (Path(__file__).resolve().parents[1] / page[0]).exists()]
    colonnes = st.columns([1, 1.6, 1.6, 1.8, 3.5])[:len(pages)]
    for colonne, (chemin, nom) in zip(colonnes, pages):
        colonne.page_link(chemin, label=nom)
    st.markdown('<div class="filet-nav"></div>', unsafe_allow_html=True)


def appliquer_style():
    """À appeler en haut de chaque page : applique le style du site,
    puis affiche le menu de navigation."""
    _injecter_style()
    navigation()
