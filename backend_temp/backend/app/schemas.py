"""Format des réponses. C'est le contrat avec la branche whatsapp et le frontend."""
from typing import Literal, Optional
from pydantic import BaseModel

TypeCentre = Literal["coaph", "essp", "hopital"]


class Centre(BaseModel):
    id: str
    type: TypeCentre
    nom: str
    categorie: str
    region: str
    province: str
    commune: str
    adresse: Optional[str] = None
    telephone: Optional[str] = None
    latitude: float
    longitude: float
    precision_gps: str
    source: str
    lien_maps: str


class CentreProche(Centre):
    distance_km: float


class Lieu(BaseModel):
    nom: str
    niveau: Literal["province", "commune"]
    # Où se trouve le point : commune, ville du même nom que la province, ou centre de la province
    precision: Literal["commune", "ville", "province"] = "commune"
    province: str
    region: str
    latitude: float
    longitude: float


class ReponseProches(BaseModel):
    position: dict
    lieu: Optional[Lieu] = None  # rempli seulement si la recherche s'est faite par nom
    nombre: int
    centres: list[CentreProche]
