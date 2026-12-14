"""Chargement de processed/centres.csv et recherche des centres les plus proches."""
from functools import lru_cache
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from app.config import CENTRES_CSV

RAYON_TERRE_KM = 6371.0
COLONNES = ["id", "type", "nom", "categorie", "region", "province", "commune",
            "adresse", "telephone", "latitude", "longitude", "precision_gps", "source"]


def charger_centres(chemin: Path = CENTRES_CSV) -> pd.DataFrame:
    # dtype str pour garder le 0 des numéros (voir DONNEES.md) ; utf-8-sig car le fichier a un BOM
    df = pd.read_csv(chemin, dtype={"telephone": str}, encoding="utf-8-sig")
    manquantes = set(COLONNES) - set(df.columns)
    if manquantes:
        raise ValueError(f"Colonnes absentes de {chemin.name} : {sorted(manquantes)}")
    df = df[COLONNES].copy()
    for col in ("nom", "commune", "adresse", "telephone"):
        df[col] = df[col].str.strip()
    # NaN -> None pour que le JSON contienne null et pas NaN
    df = df.astype(object).where(df.notna(), None)
    df["latitude"] = df["latitude"].astype(float)
    df["longitude"] = df["longitude"].astype(float)
    df["lien_maps"] = [
        f"https://www.google.com/maps/search/?api=1&query={la},{lo}"
        for la, lo in zip(df["latitude"], df["longitude"])
    ]
    return df.set_index("id", drop=False)


@lru_cache(maxsize=1)
def get_centres() -> pd.DataFrame:
    """Chargé une seule fois au démarrage, puis gardé en mémoire (3 512 lignes)."""
    return charger_centres()


def distances_km(lat: float, lon: float, lats: np.ndarray, lons: np.ndarray) -> np.ndarray:
    """Distance à vol d'oiseau (formule de haversine), vectorisée."""
    lats, lons = np.asarray(lats, dtype=float), np.asarray(lons, dtype=float)
    p1, p2 = np.radians(lat), np.radians(lats)
    dp = p2 - p1
    dl = np.radians(lons - lon)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * RAYON_TERRE_KM * np.arcsin(np.sqrt(a))


def centres_proches(lat: float, lon: float, type_centre: Optional[str] = None,
                    limite: int = 3, rayon_km: Optional[float] = None,
                    df: Optional[pd.DataFrame] = None) -> list[dict]:
    df = get_centres() if df is None else df
    if type_centre:
        df = df[df["type"] == type_centre]
    if df.empty:
        return []
    d = distances_km(lat, lon, df["latitude"].to_numpy(), df["longitude"].to_numpy())
    res = df.assign(distance_km=np.round(d, 1))
    if rayon_km is not None:
        res = res[res["distance_km"] <= rayon_km]
    return res.nsmallest(limite, "distance_km").to_dict(orient="records")


def centre_par_id(id_centre: str) -> Optional[dict]:
    df = get_centres()
    if id_centre not in df.index:
        return None
    return df.loc[id_centre].to_dict()


def filtrer_centres(type_centre=None, region=None, province=None) -> list[dict]:
    df = get_centres()
    if type_centre:
        df = df[df["type"] == type_centre]
    if region:
        df = df[df["region"] == region]
    if province:
        df = df[df["province"] == province]
    return df.to_dict(orient="records")
