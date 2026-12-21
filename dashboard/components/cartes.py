"""Construction des cartes (Folium) du site."""
import json
from html import escape

import folium
import pandas as pd
from folium.plugins import FastMarkerCluster, MarkerCluster

from components.donnees import RACINE
from components.style import COULEURS

# Pour chaque type de centre : libellé affiché, couleur du point, rayon du point.
TYPES = {
    "coaph": ("COAPH", COULEURS["terracotta"], 8),
    "essp": ("Santé primaire (ESSP)", COULEURS["sarcelle"], 5),
    "hopital": ("Hôpitaux", COULEURS["encre"], 7),
}

# Style des cercles de regroupement (injecté dans la carte).
_STYLE_GRAPPES = """
<style>
.grappe div { width: 100%; height: 100%; border-radius: 50%; border: 3px solid #F3EDE2;
  box-sizing: border-box; display: flex; align-items: center; justify-content: center; }
.grappe span { color: #F3EDE2; font: 700 14px 'Segoe UI', Arial, sans-serif; }
</style>
"""


def _js_grappe(couleur):
    """Code JavaScript qui dessine un cercle de regroupement de la couleur donnée,
    avec le nombre de centres regroupés écrit au milieu."""
    return (
        "function(cluster) {"
        "var n = cluster.getChildCount();"
        f"return L.divIcon({{html: '<div style=\"background:{couleur}\"><span>' + n + '</span></div>',"
        " className: 'grappe', iconSize: L.point(40, 40)});"
        "}"
    )


def _popup(ligne):
    """Texte de la fenêtre qui s'ouvre au clic sur un centre : nom, type, lieu,
    et pour les COAPH l'adresse et le téléphone (s'ils existent)."""
    lignes = [f"<b>{escape(str(ligne['nom']))}</b>", f"<i>{TYPES[ligne['type']][0]}</i>"]
    lieu = ", ".join(escape(str(ligne[c])) for c in ("commune", "province", "region") if pd.notna(ligne[c]))
    if lieu:
        lignes.append(lieu)
    if pd.notna(ligne["adresse"]):
        lignes.append(escape(str(ligne["adresse"])))
    if pd.notna(ligne["telephone"]):
        lignes.append("Tél. " + escape(str(ligne["telephone"])))
    return "<br>".join(lignes)


def _grappe_rapide(carte, sous_ensemble, libelle, couleur, rayon):
    """Ajoute un grand nombre de points en mode rapide : les données partent en un seul bloc
    et c'est le navigateur qui dessine les points (nom au survol, fenêtre au clic)."""
    donnees = [
        [float(l["latitude"]), float(l["longitude"]), escape(str(l["nom"])), _popup(l)]
        for l in sous_ensemble.to_dict("records")
    ]
    rappel = (
        "function (row) {"
        f"var m = L.circleMarker(new L.LatLng(row[0], row[1]), {{radius: {rayon}, "
        f"color: '{COULEURS['sable']}', weight: 1.5, fillColor: '{couleur}', fillOpacity: 0.95}});"
        "m.bindTooltip(row[2]); m.bindPopup(row[3], {maxWidth: 300}); return m; }"
    )
    FastMarkerCluster(
        donnees, callback=rappel, name=libelle,
        icon_create_function=_js_grappe(couleur),
        options={"showCoverageOnHover": False, "maxClusterRadius": 45},
    ).add_to(carte)


def construire_carte_centres(centres):
    """Construit la carte des centres reçus (un tableau pandas filtré).
    - fond clair Esri et contours des 12 régions ;
    - ESSP (très nombreux) en mode rapide ; COAPH et hôpitaux avec regroupement classique ;
    - la carte se cadre automatiquement sur les centres affichés."""
    carte = folium.Map(location=[31.8, -6.5], zoom_start=6, tiles=None,
                       prefer_canvas=True, control_scale=True)
    carte.get_root().header.add_child(folium.Element(_STYLE_GRAPPES))
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attr="Fond de carte : Esri, HERE, Garmin, © contributeurs OpenStreetMap",
        name="Fond clair", max_zoom=16,
    ).add_to(carte)

    chemin = RACINE / "data" / "ref" / "regions.geojson"
    if chemin.exists():
        contours = json.loads(chemin.read_text(encoding="utf-8"))
        folium.GeoJson(
            contours, name="Régions",
            style_function=lambda _: {"color": COULEURS["encre_douce"], "weight": 1.4,
                                      "fill": False, "opacity": 0.9},
        ).add_to(carte)

    # L'ordre compte : le dernier groupe est dessiné au-dessus (COAPH en dernier).
    for type_centre in ("essp", "hopital", "coaph"):
        sous_ensemble = centres[centres["type"] == type_centre]
        if sous_ensemble.empty:
            continue
        libelle, couleur, rayon = TYPES[type_centre]
        if type_centre == "essp":
            _grappe_rapide(carte, sous_ensemble, libelle, couleur, rayon)
            continue
        groupe = MarkerCluster(
            name=libelle, icon_create_function=_js_grappe(couleur),
            options={"showCoverageOnHover": False, "maxClusterRadius": 45},
        ).add_to(carte)
        for ligne in sous_ensemble.to_dict("records"):
            folium.CircleMarker(
                location=[ligne["latitude"], ligne["longitude"]], radius=rayon,
                color=COULEURS["sable"], weight=1.5, fill=True,
                fill_color=couleur, fill_opacity=0.95,
                tooltip=escape(str(ligne["nom"])),
                popup=folium.Popup(_popup(ligne), max_width=300),
            ).add_to(groupe)

    if not centres.empty:
        carte.fit_bounds(
            [[centres["latitude"].min(), centres["longitude"].min()],
             [centres["latitude"].max(), centres["longitude"].max()]],
            padding=(30, 30), max_zoom=10,
        )
    return carte


def construire_carte_priorite(priorite):
    """Carte des 12 régions colorées selon leur score de priorité.
    Reçoit le tableau de Roger ; renvoie (carte, bornes) où 'bornes' sert à écrire la légende.
    - on découpe l'écart entre le score le plus bas et le plus haut en 5 classes égales ;
    - chaque classe reçoit une couleur de la rampe (clair = moins prioritaire, foncé = plus) ;
    - au survol d'une région : son nom, son rang et son score."""
    import numpy as np
    from components.style import RAMPE_PRIORITE

    lignes = priorite.set_index("region")
    n_classes = len(RAMPE_PRIORITE)
    bornes = np.linspace(lignes["score_priorite"].min(), lignes["score_priorite"].max(), n_classes + 1)

    def classe(score):
        """Numéro de la classe (0 à 4) dans laquelle tombe un score."""
        return min(int(np.searchsorted(bornes, score, side="right")) - 1, n_classes - 1)

    # On lit le dessin des régions et on y ajoute, pour chaque région, ses valeurs.
    contours = json.loads((RACINE / "data" / "ref" / "regions.geojson").read_text(encoding="utf-8"))
    for region in contours["features"]:
        ligne = lignes.loc[region["properties"]["nom"]]
        region["properties"]["couleur"] = RAMPE_PRIORITE[classe(ligne["score_priorite"])]
        region["properties"]["rang"] = f"{int(ligne['rang_priorite'])} sur {len(lignes)}"
        region["properties"]["score"] = f"{ligne['score_priorite']:.1f}".replace(".", ",") + " / 100"

    carte = folium.Map(location=[29.5, -8.5], zoom_start=5, tiles=None,
                       control_scale=True, zoom_control=True)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attr="Fond de carte : Esri, HERE, Garmin, © contributeurs OpenStreetMap",
        name="Fond clair", max_zoom=16,
    ).add_to(carte)

    couche = folium.GeoJson(
        contours,
        style_function=lambda f: {
            "fillColor": f["properties"]["couleur"], "fillOpacity": 0.92,
            "color": COULEURS["encre"], "weight": 1.2,
        },
        highlight_function=lambda f: {"weight": 3, "color": COULEURS["encre"]},
        tooltip=folium.GeoJsonTooltip(
            fields=["nom", "rang", "score"],
            aliases=["Région", "Rang de priorité", "Score"],
            sticky=True,
        ),
    ).add_to(carte)
    carte.fit_bounds(couche.get_bounds(), padding=(20, 20))
    return carte, bornes
