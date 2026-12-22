import os
import urllib.request

import streamlit as st
from streamlit.components.v1 import html as html_streamlit

from components.blocs import chapeau, pied_de_page
from components.style import appliquer_style, etiquette, filet

# Adresse du bot (il sert le tableau de bord). On peut la changer avec la variable BLA_HWAJEZ_BOT.
URL_BOT = os.environ.get("BLA_HWAJEZ_BOT", "http://127.0.0.1:8000")

CADRE = """
<style>html, body { margin: 0; background: transparent; }</style>
<iframe id="d" src="__URL__/tableau?integre=1" title="Tableau de bord des besoins" scrolling="no"
        style="width:100%; height:3000px; border:0; display:block"></iframe>
<script>
// Le tableau envoie sa hauteur : on agrandit le cadre pour éviter une seconde barre de défilement.
window.addEventListener("message", function (e) {
  var cadre = document.getElementById("d");
  if (!e.data || !e.data.hauteurTableau || e.source !== cadre.contentWindow) return;
  var h = e.data.hauteurTableau;
  cadre.style.height = h + "px";
  try {
    // On agrandit aussi les boîtes de Streamlit autour du cadre, sinon le pied de page passe par-dessus.
    var f = window.frameElement; f.style.height = h + "px"; f.setAttribute("height", h);
    var n = f.parentElement, k = 0;
    while (n && k < 2) { n.style.height = h + "px"; n.style.minHeight = h + "px"; n = n.parentElement; k++; }
  } catch (err) {}
});
</script>
"""


def bot_disponible():
    """Vrai si le bot répond. Sans lui, le tableau n'a pas de données à afficher."""
    try:
        with urllib.request.urlopen(URL_BOT + "/health", timeout=1.5) as reponse:
            return reponse.status == 200
    except Exception:
        return False


st.set_page_config(page_title="Tableau de bord · Bla Hwajez", layout="wide")
appliquer_style()

etiquette("Aide à la décision")
st.title("Tableau de bord")
filet()
chapeau(
    "Où l'offre de services est-elle en retard par rapport aux besoins ? Ce tableau croise "
    "les données officielles (HCP, liste des COAPH) avec les demandes reçues par le bot. "
    "Les nombres inférieurs à 5 sont masqués, et les demandes de démonstration sont signalées."
)

if not bot_disponible():
    st.warning(
        "Le bot n'est pas lancé : le tableau de bord lit ses données dans le bot. "
        "Lancez-le dans un second terminal avec la commande ci-dessous, puis rechargez cette page."
    )
    st.code(
        "cd ~/Documents/bla-hwajez-equipe && source .venv/bin/activate && bash run.sh",
        language="bash",
    )
    pied_de_page()
    st.stop()

html_streamlit(CADRE.replace("__URL__", URL_BOT), height=3000, scrolling=False)
pied_de_page()
