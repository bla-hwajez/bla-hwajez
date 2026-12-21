from typing import Literal, Optional

from fastapi import APIRouter, HTTPException

from app.schemas import TypeCentre
from app.services import tableau as svc

router = APIRouter(prefix="/tableau-de-bord", tags=["tableau de bord"])


@router.get("/national")
def national():
    """Chiffres clés du Maroc (HCP), nombre de centres, méthode du score et sources."""
    return svc.resume_national()


@router.get("/regions")
def regions():
    """Les 12 régions triées par rang de priorité, avec tous les indicateurs."""
    return svc.get_regions()


@router.get("/regions/{iso}")
def region(iso: str):
    """Une région par son code ISO (ex. MA-05 pour Béni Mellal-Khénifra)."""
    r = svc.region_par_iso(iso)
    if r is None:
        raise HTTPException(404, f"Région {iso} introuvable")
    return r


@router.get("/carte/regions")
def carte_regions():
    """GeoJSON des 12 régions, indicateurs dans properties : prêt pour Leaflet (choroplèthe)."""
    return svc.carte_regions()


@router.get("/carte/centres")
def carte_centres(type: Optional[TypeCentre] = None, region: Optional[str] = None):
    """GeoJSON des centres (points), filtrable par type et par région."""
    return svc.carte_centres(type, region)


@router.get("/demandes")
def demandes(source: Literal["tout", "reel", "demo"] = "tout"):
    """Ce que demandent les utilisateurs du bot (journal anonyme, nombres < 5 masqués, loi 09-08).

    `source=demo` : seulement les données de démonstration (python tableau_de_bord/demo.py).
    """
    return svc.demandes(source)
