import streamlit as st

from components.blocs import chapeau, pied_de_page, tableau_sources
from components.donnees import charger_centres, charger_sources, format_nombre
from components.style import appliquer_style, etiquette, filet

st.set_page_config(page_title="Sources et méthode · Bla Hwajez", layout="wide")
appliquer_style()

try:
    centres = charger_centres()
except FileNotFoundError as erreur:
    st.error(f"Fichier de données introuvable : {erreur.filename}.")
    st.stop()

etiquette("Transparence")
st.title("Sources et méthode")
filet()
chapeau(
    "D’où viennent les données, sous quelle licence elles sont publiées, "
    "comment les points de la carte sont placés et ce qu’il faut garder en tête "
    "avant de s’en servir pour décider."
)

# Les nombres sont calculés à partir du fichier : ils restent justes si les données changent.
par_type = centres["type"].value_counts()

st.header("Les données")
st.markdown(
    f"""
**Centres de services** : {format_nombre(len(centres))} centres au total.

- **COAPH** ({format_nombre(par_type.get('coaph', 0))}) : centres d’orientation et d’accompagnement
  des personnes en situation de handicap.
- **Établissements de soins de santé primaires** ({format_nombre(par_type.get('essp', 0))}).
- **Hôpitaux** ({format_nombre(par_type.get('hopital', 0))}).

**Découpage administratif** : 12 régions et 75 provinces et préfectures, issues d’OpenStreetMap.
Les préfectures de Casablanca sont regroupées sous Casablanca.

**Population** : Haut-Commissariat au Plan (HCP), recensement général de la population
et de l’habitat (RGPH 2024). Le HCP dénombre 1 734 766 personnes en situation de handicap.
"""
)

st.header("Sources détaillées")
st.markdown("Chaque jeu de données avec son organisme, la date de sa dernière mise à jour et la date de consultation par l’équipe.")
try:
    st.markdown(tableau_sources(charger_sources()), unsafe_allow_html=True)
except FileNotFoundError:
    st.write("Le fichier sources.csv est introuvable.")

st.header("Calcul du score de priorité")
st.markdown(
    "Le score va de 0 à 100 pour chacune des 12 régions. Il combine deux composantes, chacune "
    "ramenée à une échelle de 0 à 100 (méthode min-max : la région la plus basse reçoit 0, la plus haute 100) :\n\n"
    "- **62,5 %** : ratio de couverture, c’est-à-dire le nombre estimé de personnes en situation de handicap pour un COAPH ;\n"
    "- **37,5 %** : prévalence du handicap en milieu rural.\n\n"
    "La pondération initiale prévue était de 50 %, 30 % et 20 % (ratio, part rurale, part des 60 ans et plus). "
    "Faute de données régionales, le critère des 60 ans et plus a été omis et les deux autres poids ont été "
    "recalculés dans la même proportion.\n\n"
    "Niveaux de priorité : élevée à partir de 66, moyenne à partir de 33, faible en dessous.\n\n"
    "L’effectif estimé de chaque région est sa population légale (HCP, 2024) multipliée par son taux de "
    "prévalence (HCP, tableau 7). Le total, 1 753 665, dépasse de 1,1 % les 1 734 766 officiels.\n\n"
    "Une version précédente du score (effectif, prévalence, déficit hospitalier) est conservée à part, "
    "à titre d’historique."
)

st.header("Licences")
st.markdown(
    """
- **data.gov.ma** et **OpenStreetMap** : licence ODbL. Toute réutilisation doit citer
  « © contributeurs OpenStreetMap ».
- **HCP** : les chiffres doivent être cités avec leur source.
- **Fond de carte** : Esri, HERE, Garmin, © contributeurs OpenStreetMap.
"""
)

st.header("Placement des points sur la carte")
st.markdown(
    """
- Les **COAPH** sont placés au niveau de la **ville** : deux COAPH d’une même ville peuvent
  se superposer.
- Les **établissements de soins de santé primaires** et les **hôpitaux** sont placés au niveau
  de la **commune**.
- **8 établissements** introuvables sont placés au centre de leur province.

La position d’un point indique donc un secteur, pas une adresse précise.
"""
)

st.header("Limites à connaître")
st.markdown(
    """
- Les **effectifs de personnes en situation de handicap par région** sont des **estimations**,
  pas des dénombrements : leur somme dépasse de 1,1 % le total du HCP (1 734 766).
- Le **score de priorité** du tableau de bord est un outil d’aide à la réflexion. Il compare
  les régions entre elles ; il ne remplace pas une étude de terrain.
- Le ratio de couverture dépend du nombre de COAPH recensés dans chaque région : avec très peu de centres, il devient très élevé.
- Un centre présent sur la carte n’est pas forcément accessible à tous : horaires, distance,
  transport et accessibilité des locaux ne sont pas mesurés.
- La source rattache le COAPH de Martil à Tétouan, alors que Martil se trouve dans la
  préfecture de M’diq-Fnideq. Nous conservons le rattachement de la source.
- Les données ouvertes évoluent : un centre ouvert ou fermé récemment peut être absent
  ou encore présent.
"""
)

st.header("Accessibilité du site")
st.markdown(
    """
Le texte est en grande taille, avec un fort contraste entre le texte et le fond. La police
**Atkinson Hyperlegible**, conçue pour les personnes malvoyantes, distingue bien les
caractères proches ; ses zéros barrés sont voulus. Les éléments interactifs affichent un
contour net au passage du clavier.
"""
)

pied_de_page()
