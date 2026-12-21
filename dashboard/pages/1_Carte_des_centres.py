import streamlit as st
from streamlit.components.v1 import html as html_streamlit

from components.blocs import chapeau, pied_de_page
from components.cartes import TYPES, construire_carte_centres
from components.donnees import charger_centres, format_nombre
from components.style import appliquer_style, etiquette, filet

@st.cache_data(show_spinner="Préparation de la carte…", max_entries=30)
def carte_en_cache(types, region, province, _affiches):
    """Construit la carte une seule fois par combinaison de filtres (types, région, province).
    Le paramètre _affiches (avec _) n'entre pas dans la clé de mémoire."""
    return construire_carte_centres(_affiches).get_root().render()


st.set_page_config(page_title="Carte des centres · Bla Hwajez", layout="wide")
appliquer_style()

try:
    centres = charger_centres()
except FileNotFoundError as erreur:
    st.error(f"Fichier de données introuvable : {erreur.filename}.")
    st.stop()

etiquette("Offre de services")
st.title("Carte des centres")
filet()
chapeau(
    "COAPH, établissements de soins de santé primaires et hôpitaux. Cliquez sur "
    "un point pour voir le nom du centre, sa localisation et, pour les COAPH, "
    "l’adresse et le téléphone."
)

# Filtres : types de centres, région, province (la liste des provinces dépend de la région).
TOUTES_REGIONS = "Toutes les régions"
TOUTES_PROVINCES = "Toutes les provinces"
col_type, col_region, col_province = st.columns(3, gap="large")
with col_type:
    types = st.multiselect("Types de centres", options=list(TYPES),
                           default=list(TYPES), format_func=lambda t: TYPES[t][0])
with col_region:
    region = st.selectbox("Région", [TOUTES_REGIONS] + sorted(centres["region"].dropna().unique()))
with col_province:
    base = centres if region == TOUTES_REGIONS else centres[centres["region"] == region]
    province = st.selectbox("Province", [TOUTES_PROVINCES] + sorted(base["province"].dropna().unique()))

# Application des filtres : on garde les centres qui ont des coordonnées.
affiches = centres[centres["type"].isin(types)].dropna(subset=["latitude", "longitude"])
if region != TOUTES_REGIONS:
    affiches = affiches[affiches["region"] == region]
if province != TOUTES_PROVINCES:
    affiches = affiches[affiches["province"] == province]

if affiches.empty:
    st.write("Aucun centre ne correspond à ces filtres.")
else:
    # Légende : une pastille de couleur et le nombre de centres affichés par type.
    comptes = affiches["type"].value_counts()
    legende = "".join(
        f'<span class="legende-item"><span class="pastille" style="background:{TYPES[t][1]}"></span>'
        f"{TYPES[t][0]} : {format_nombre(comptes.get(t, 0))}</span>"
        for t in TYPES if t in types
    )
    st.markdown(f'<p class="legende-carte">{legende}</p>', unsafe_allow_html=True)

    # returned_objects=[] : la carte ne relance pas la page à chaque déplacement.
    html_streamlit(carte_en_cache(tuple(types), region, province, affiches), height=620)

st.markdown(
    '<p class="pied">Position des points : les COAPH sont placés au niveau de la ville, '
    "les établissements de soins de santé primaires et les hôpitaux au niveau de la commune "
    "(8 établissements introuvables sont placés au centre de leur province).</p>",
    unsafe_allow_html=True,
)
pied_de_page()
