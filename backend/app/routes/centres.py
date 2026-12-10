from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from app.config import LIMITE_MAX, LIMITE_PAR_DEFAUT
from app.schemas import Centre, ReponseProches, TypeCentre
from app.services import centres as svc
from app.services.lieux import chercher_lieu

router = APIRouter(prefix="/centres", tags=["centres"])


@router.get("/proches", response_model=ReponseProches)
def proches(
    lat: Optional[float] = Query(None, ge=20, le=36.5, description="Latitude (Maroc : 20 à 36,5)"),
    lon: Optional[float] = Query(None, ge=-17.5, le=-0.9, description="Longitude (Maroc : -17,5 à -0,9)"),
    lieu: Optional[str] = Query(None, max_length=200,
                                description="À la place de lat/lon : texte libre (« Azilal », « ana f bni mlal »)"),
    type: Optional[TypeCentre] = Query(None, description="coaph, essp ou hopital"),
    limite: int = Query(LIMITE_PAR_DEFAUT, ge=1, le=LIMITE_MAX),
    rayon_km: Optional[float] = Query(None, gt=0),
):
    """Centres triés par distance, à partir d'une position GPS **ou** d'un nom de lieu."""
    lieu_trouve = None
    if lat is not None and lon is not None:
        pass
    elif lieu:
        r = chercher_lieu(lieu)
        if not r["trouve"]:
            detail = {"message": "Lieu introuvable ou ambigu", "requete": r["requete"],
                      "candidats": r["candidats"]}
            raise HTTPException(404, detail)
        lieu_trouve = r["lieu"]
        lat, lon = lieu_trouve["latitude"], lieu_trouve["longitude"]
    else:
        raise HTTPException(422, "Donner lat et lon, ou lieu")
    centres = svc.centres_proches(lat, lon, type, limite, rayon_km)
    return {"position": {"lat": lat, "lon": lon}, "lieu": lieu_trouve,
            "nombre": len(centres), "centres": centres}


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
