import streamlit as st

from components.blocs import chapeau, chiffre, pied_de_page
from components.donnees import charger_centres, charger_priorite, format_nombre
from components.style import appliquer_style, etiquette, filet

# Réglages de la page (toujours en premier), puis application du style.
st.set_page_config(page_title="Bla Hwajez · L’accès aux droits, sans barrières", layout="wide")
appliquer_style()

# Lecture des données. Si un fichier manque (par exemple si la branche main n'a
# pas été récupérée), on affiche un message clair au lieu d'une erreur technique.
try:
    centres = charger_centres()
    priorite = charger_priorite()
except FileNotFoundError as erreur:
    st.error(f"Fichier de données introuvable : {erreur.filename}. "
             "Récupérez la dernière version de la branche main (git merge origin/main).")
    st.stop()

# Chiffres calculés à partir des fichiers.
nb_centres = len(centres)                       # nombre total de centres
par_type = centres["type"].value_counts()       # centres comptés par type
nb_coaph = par_type.get("coaph", 0)
nb_essp = par_type.get("essp", 0)
nb_hopitaux = par_type.get("hopital", 0)
nb_regions = len(priorite)                      # une ligne par région

# 1. En-tête : étiquette, titre, trait, introduction.
etiquette("Hackathon Open Data · Rabat · 2026")
st.title("L’accès aux droits, sans barrières.")
filet()
chapeau(
    "Bla Hwajez aide les personnes en situation de handicap au Maroc à connaître "
    "leurs droits et à trouver le centre le plus proche, par un simple message "
    "vocal en darija sur WhatsApp. Une carte et un tableau de bord montrent aux "
    "décideurs où l’offre de services manque."
)

# 2. Le constat : trois grands chiffres côte à côte.
st.header("Le constat")
col1, col2, col3 = st.columns(3, gap="large")
with col1:
    chiffre("1,73", "de personnes en situation de handicap au Maroc.",
            "Source : HCP, RGPH 2024", unite="million")
with col2:
    chiffre(format_nombre(nb_centres),
            f"centres répertoriés : {format_nombre(nb_coaph)} COAPH, "
            f"{format_nombre(nb_essp)} établissements de soins de santé primaires "
            f"et {format_nombre(nb_hopitaux)} hôpitaux.",
            "Sources : data.gov.ma (COAPH 2024, santé 2025)")
with col3:
    chiffre(format_nombre(nb_regions), "régions comparées selon un score de priorité.",
            "Calcul de l’équipe à partir des données HCP et data.gov.ma")

# 3. Les deux outils, en deux colonnes.
st.header("Deux outils complémentaires")
gauche, droite = st.columns(2, gap="large")
with gauche:
    st.subheader("L’assistant WhatsApp, pour les citoyens et leurs aidants")
    st.markdown(
        "Un message vocal en darija, quelques questions simples, puis :\n"
        "- les droits et avantages possibles ;\n"
        "- les documents à préparer ;\n"
        "- le lien officiel (IDMAJ, Khadamaty) ;\n"
        "- le centre le plus proche, avec son téléphone.\n\n"
        "Aucune application à installer."
    )
with droite:
    st.subheader("La carte et le tableau de bord, pour les décideurs")
    st.markdown(
        "Ils croisent le nombre de personnes concernées et l’offre de services "
        "dans chaque région, pour repérer les territoires où l’écart est le plus grand :\n"
        "- carte des centres (COAPH, santé primaire, hôpitaux) ;\n"
        "- score de priorité par région ;\n"
        "- sources et limites affichées."
    )

# 4. Fiabilité de l'information.
st.header("Une information fiable")
st.markdown(
    "L’assistant ne répond qu’à partir d’une base de connaissances validée, cite "
    "toujours la source officielle et ne donne jamais d’avis médical : en cas de "
    "doute, il oriente vers un professionnel ou un COAPH."
)
st.markdown(
    "Le tableau de bord montre des écarts entre besoin et offre. Ce n’est pas un "
    "jugement sur la gestion d’un territoire : chaque chiffre indique sa source et sa date."
)

# 5. Pied de page.
pied_de_page()
