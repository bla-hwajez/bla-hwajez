"""Blocs de contenu réutilisables : introduction, grand chiffre, pied de page."""
import streamlit as st


def chapeau(texte):
    """Affiche le paragraphe d'introduction d'une page, en gros caractères."""
    st.markdown(f'<p class="chapeau">{texte}</p>', unsafe_allow_html=True)


def chiffre(valeur, legende, source="", unite=""):
    """Affiche un grand chiffre, sa légende et la source de la donnée.
    L'unité (facultative) s'affiche en petit à côté du chiffre.
    Exemple : chiffre("1,73", "de personnes concernées", "HCP, 2024", unite="million")."""
    unite_html = f'<span class="chiffre-unite">{unite}</span>' if unite else ""
    st.markdown(
        '<div class="chiffre">'
        f'<span class="chiffre-valeur">{valeur}{unite_html}</span>'
        f'<p class="chiffre-legende">{legende}</p>'
        f'<p class="chiffre-source">{source}</p>'
        "</div>",
        unsafe_allow_html=True,
    )


def pied_de_page():
    """Affiche en bas de page les sources, les licences et le contexte du projet."""
    st.markdown("---")
    st.markdown(
        '<p class="pied">Données : data.gov.ma et OpenStreetMap (licence ODbL), '
        "HCP (RGPH 2024). Fonds de carte : Esri, HERE, Garmin, © contributeurs OpenStreetMap. "
        "Projet réalisé pour le Hackathon Open Data, 3e édition, ENSIAS, Rabat.</p>",
        unsafe_allow_html=True,
    )


_MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
         "août", "septembre", "octobre", "novembre", "décembre"]


def date_fr(valeur):
    """Écrit une date ISO en français : '2024-08-12' devient '12 août 2024',
    '2026-03' devient 'mars 2026'. Une valeur vide devient un tiret."""
    if not isinstance(valeur, str) or not valeur:
        return "—"
    parties = valeur.split("-")
    if len(parties) == 1:
        return valeur
    mois = _MOIS[int(parties[1]) - 1]
    if len(parties) == 3:
        return f"{int(parties[2])} {mois} {parties[0]}"
    return f"{mois} {parties[0]}"


def tableau_sources(sources):
    """Construit un vrai tableau HTML (lisible par un lecteur d'écran) :
    source (avec lien), organisme, date de mise à jour, date de consultation, licence."""
    from html import escape

    lignes = ""
    for _, s in sources.iterrows():
        nom = escape(str(s["source"]))
        if isinstance(s["lien"], str) and s["lien"]:
            nom = f'<a href="{escape(s["lien"])}">{nom}</a>'
        lignes += (
            f"<tr><td>{nom}</td><td>{escape(str(s['organisme']))}</td>"
            f"<td>{date_fr(s['date_maj_source'])}</td><td>{date_fr(s['date_consultation'])}</td>"
            f"<td>{escape(str(s['licence']))}</td></tr>"
        )
    entetes = "".join(
        f'<th scope="col">{t}</th>'
        for t in ("Source", "Organisme", "Mise à jour de la source", "Consultée le", "Licence")
    )
    return (f'<div class="tableau-sources"><table><thead><tr>{entetes}</tr></thead>'
            f"<tbody>{lignes}</tbody></table></div>")
