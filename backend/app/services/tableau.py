"""Données du tableau de bord : indicateurs par région et fonds de carte.

Lit les fichiers de Roger_Data/processed/ et data/ref/ sans les modifier.
"""
import copy
import json
from functools import lru_cache
from typing import Optional

import pandas as pd

from app.config import (CENTRES_GEOJSON, HCP_NATIONAL, INDICATEURS_CSV, PRIORITE_CSV,
                        REGIONS_CSV, REGIONS_GEOJSON)
from app.services.centres import get_centres

METHODE_SCORE = {
    "formule": "0,625 × score_ratio_psh_coaph + 0,375 × score_part_rurale",
    "score_ratio_psh_coaph": "personnes en situation de handicap par COAPH, ramené entre 0 et 100",
    "score_part_rurale": "prévalence du handicap en milieu rural, ramenée entre 0 et 100",
    "niveaux": {"Priorité élevée": "score ≥ 66", "Priorité moyenne": "33 ≤ score < 66",
                "Priorité faible": "score < 33"},
    "attention": "Indicateur exploratoire : les scores sont relatifs aux 12 régions, pas des valeurs absolues.",
    "script": "Roger_Data/scripts/calcul_nouveau_score.py",
}

SOURCES = [
    "HCP, RGPH 2024 : population et prévalence du handicap par région (Tableau 7)",
    "data.gov.ma : liste des COAPH (2024), établissements de soins de santé primaire, hôpitaux (2025)",
    "OpenStreetMap (ODbL) : limites des régions",
]


@lru_cache(maxsize=1)
def get_regions() -> list[dict]:
    prio = pd.read_csv(PRIORITE_CSV, encoding="utf-8-sig")
    ind = pd.read_csv(INDICATEURS_CSV, encoding="utf-8-sig")
    ref = pd.read_csv(REGIONS_CSV, encoding="utf-8-sig")

    inconnues = (set(prio["region"]) | set(ind["region"])) - set(ref["nom"])
    if inconnues:
        raise ValueError(f"Régions absentes de data/ref/regions.csv : {sorted(inconnues)}")

    prev = ind[["region", "prevalence_urbain", "prevalence_rural", "prevalence_masculin",
                "prevalence_feminin", "annee", "source"]]
    df = (prio.merge(prev, on="region", how="left")
              .merge(ref[["nom", "iso", "lat", "lon"]], left_on="region", right_on="nom", how="left")
              .drop(columns="nom")
              .sort_values("rang_priorite"))

    # Recompte des centres depuis processed/centres.csv : la carte et le tableau restent cohérents
    comptes = get_centres().groupby(["region", "type"]).size().unstack(fill_value=0)
    df["nombre_coaph"] = df["region"].map(comptes["coaph"]).fillna(0).astype(int)
    df["nombre_essp"] = df["region"].map(comptes["essp"]).fillna(0).astype(int)
    df["nombre_hopitaux"] = df["region"].map(comptes["hopital"]).fillna(0).astype(int)
    df["psh_par_essp"] = (df["effectif_estime_handicap"] / df["nombre_essp"]).round().astype(int)

    for col in ("score_ratio_psh_coaph", "score_part_rurale"):
        df[col] = df[col].round(2)

    df = df.rename(columns={"lat": "latitude", "lon": "longitude",
                            "source": "source_prevalence", "annee": "annee_prevalence"})
    return df.astype(object).where(df.notna(), None).to_dict(orient="records")


def region_par_iso(iso: str) -> Optional[dict]:
    iso = iso.upper()
    return next((r for r in get_regions() if r["iso"] == iso), None)


def resume_national() -> dict:
    regions = get_regions()
    centres = get_centres()["type"].value_counts().to_dict()
    return {
        "hcp": HCP_NATIONAL,
        "centres": {"coaph": centres.get("coaph", 0), "essp": centres.get("essp", 0),
                    "hopital": centres.get("hopital", 0)},
        "effectif_estime_total": int(sum(r["effectif_estime_handicap"] for r in regions)),
        "remarque_effectif": "La somme régionale (population × prévalence) dépasse d'environ 1 % "
                             "le total HCP : utiliser le total HCP pour le chiffre national.",
        "regions_par_niveau": pd.Series([r["niveau_priorite"] for r in regions]).value_counts().to_dict(),
        "methode_score": METHODE_SCORE,
        "sources": SOURCES,
    }


@lru_cache(maxsize=1)
def _regions_geojson_brut() -> dict:
    with open(REGIONS_GEOJSON, encoding="utf-8-sig") as f:
        return json.load(f)


def carte_regions() -> dict:
    """regions.geojson avec les indicateurs ajoutés dans properties (pour une carte choroplèthe)."""
    geo = copy.deepcopy(_regions_geojson_brut())
    par_nom = {r["region"]: r for r in get_regions()}
    for feat in geo["features"]:
        ind = par_nom.get(feat["properties"]["nom"])
        if ind:
            feat["properties"].update({k: v for k, v in ind.items() if k != "region"})
    return geo


@lru_cache(maxsize=1)
def _centres_geojson_brut() -> dict:
    with open(CENTRES_GEOJSON, encoding="utf-8-sig") as f:
        return json.load(f)


def carte_centres(type_centre: Optional[str] = None, region: Optional[str] = None) -> dict:
    geo = _centres_geojson_brut()
    feats = geo["features"]
    if type_centre:
        feats = [f for f in feats if f["properties"]["type"] == type_centre]
    if region:
        feats = [f for f in feats if f["properties"]["region"] == region]
    return {"type": "FeatureCollection", "features": feats}


def demandes(source: str = "tout") -> dict:
    """Indicateurs du journal anonyme des demandes (tableau_de_bord/journal.py)."""
    import journal  # tableau_de_bord/ est ajouté au chemin d'import par app.config

    return journal.indicateurs(source)
