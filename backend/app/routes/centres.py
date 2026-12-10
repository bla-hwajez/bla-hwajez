from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.config import LIMITE_MAX, LIMITE_PAR_DEFAUT
from app.schemas import Centre, ReponseProches, TypeCentre
from app.services import centres as svc

router = APIRouter(prefix="/centres", tags=["centres"])


@router.get("/proches", response_model=ReponseProches)
def proches(
    lat: float = Query(..., ge=20, le=36.5, description="Latitude (Maroc : 20 à 36,5)"),
    lon: float = Query(..., ge=-17.5, le=-0.9, description="Longitude (Maroc : -17,5 à -0,9)"),
    type: Optional[TypeCentre] = Query(None, description="coaph, essp ou hopital"),
    limite: int = Query(LIMITE_PAR_DEFAUT, ge=1, le=LIMITE_MAX),
    rayon_km: Optional[float] = Query(None, gt=0),
):
    centres = svc.centres_proches(lat, lon, type, limite, rayon_km)
    return {"position": {"lat": lat, "lon": lon}, "nombre": len(centres), "centres": centres}


@router.get("", response_model=list[Centre])
def lister(type: Optional[TypeCentre] = None, region: Optional[str] = None,
           province: Optional[str] = None):
    return svc.filtrer_centres(type, region, province)


@router.get("/{id_centre}", response_model=Centre)
def detail(id_centre: str):
    centre = svc.centre_par_id(id_centre)
    if centre is None:
        raise HTTPException(404, f"Centre {id_centre} introuvable")
    return centre
