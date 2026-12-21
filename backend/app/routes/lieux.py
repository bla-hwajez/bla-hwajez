from fastapi import APIRouter, Query

from app.services.lieux import chercher_lieu

router = APIRouter(prefix="/lieux", tags=["lieux"])


@router.get("/chercher")
def chercher(q: str = Query(..., min_length=1, max_length=200,
                            description="Texte libre : « Azilal », « ana f bni mlal », « Tiznit »")):
    """Trouve une province ou une commune dans le texte et renvoie sa position.

    - `trouve: true` → `lieu` contient nom, niveau (province/commune), province, région, latitude, longitude
    - `trouve: false` avec `candidats` → plusieurs communes portent ce nom : demander la province
    - `trouve: false` sans candidats → lieu inconnu : demander la localisation WhatsApp
    """
    return chercher_lieu(q)
