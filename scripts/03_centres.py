"""Regroupe les COAPH, les ESSP et les hôpitaux dans processed/centres.csv et centres.geojson.

Lancer depuis la racine du dépôt, après coaph_pipeline.py, geocode_essp.py et clean_hopitaux.py.
"""
import json
from pathlib import Path

import pandas as pd

from utils import normalize

BASE = Path(__file__).resolve().parent.parent
REF = BASE / "data" / "ref"
PROCESSED = BASE / "processed"

COLONNES = ["id", "type", "nom", "categorie", "region", "province", "commune",
            "adresse", "telephone", "latitude", "longitude", "precision_gps", "source"]

provinces = pd.read_csv(REF / "provinces.csv").set_index("nom_norm")
alias = pd.read_csv(REF / "alias.csv")
alias = dict(zip(alias["alias"].map(normalize), alias["nom_norm"]))


def province(nom):
    cle = alias.get(normalize(nom), normalize(nom))
    if cle not in provinces.index:
        raise ValueError(f"Province inconnue : {nom!r}, ajouter une ligne dans data/ref/alias.csv")
    return provinces.loc[cle]


coaph = pd.read_csv(PROCESSED / "coaph_final.csv", dtype={"telephone": str})
essp = pd.read_excel(PROCESSED / "essp_geocodes.xlsx")
hopitaux = pd.read_csv(BASE / "Roger_Data" / "processed" / "hopitaux_2025_clean.csv")

lignes = []
for c in coaph.itertuples(index=False):
    p = province(c.province_fr)
    lignes.append([c.id_centre, "coaph", c.nom, "COAPH", p["region"], p["nom"], c.ville, c.adresse_ar,
                   c.telephone if pd.notna(c.telephone) else "", c.Latitude, c.Longitude, "ville",
                   "data.gov.ma : liste des COAPH (2024)"])

for i, e in enumerate(essp.itertuples(index=False), start=1):
    p = province(e[1])
    lignes.append([f"ESSP_{i:04d}", "essp", e[3], e[4], p["region"], p["nom"], str(e[2]).strip(), "", "",
                   e.Latitude, e.Longitude, e.Precision, "data.gov.ma : ESSP 2025"])

for i, h in enumerate(hopitaux.itertuples(index=False), start=1):
    p = province(h.province)
    commune = h.commune.replace("(Mun.)", "").replace("(Arrond.)", "").strip()
    lignes.append([f"HOP_{i:03d}", "hopital", h.etablissement, h.categorie, p["region"], p["nom"], commune, "", "",
                   h.latitude, h.longitude, "commune", "data.gov.ma : hôpitaux 2025"])

centres = pd.DataFrame(lignes, columns=COLONNES)
centres.to_csv(PROCESSED / "centres.csv", index=False, encoding="utf-8-sig")

features = [{
    "type": "Feature",
    "geometry": {"type": "Point", "coordinates": [round(float(c["longitude"]), 6), round(float(c["latitude"]), 6)]},
    "properties": {k: v for k, v in c.items() if k not in ("latitude", "longitude")},
} for c in centres.fillna("").to_dict("records")]
(PROCESSED / "centres.geojson").write_text(
    json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False), encoding="utf-8")

print("processed/centres.csv :", centres["type"].value_counts().to_dict())
print("précision GPS :", centres["precision_gps"].value_counts().to_dict())
