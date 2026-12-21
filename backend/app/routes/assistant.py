from typing import Literal, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field, model_validator

from app.config import LIMITE_MAX
from app.schemas import CentreProche, Lieu, TypeCentre
from app.services.assistant import NB_CENTRES
from app.services.conversation import traiter

router = APIRouter(prefix="/assistant", tags=["assistant (WhatsApp)"])

Statut = Literal["centres_trouves", "lieu_inconnu", "lieu_ambigu", "aucun_centre",
                 "droits_demarches", "salutation", "intention_inconnue"]


class MessageEntrant(BaseModel):
    texte: Optional[str] = Field(None, max_length=1000,
                                 description="Message écrit, ou texte du vocal déjà transcrit")
    latitude: Optional[float] = Field(None, ge=20, le=36.5, description="Si l'utilisateur a partagé sa position")
    longitude: Optional[float] = Field(None, ge=-17.5, le=-0.9)
    type_centre: TypeCentre = "coaph"
    limite: int = Field(NB_CENTRES, ge=1, le=LIMITE_MAX)

    @model_validator(mode="after")
    def position_complete(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Donner latitude et longitude ensemble")
        return self

    model_config = {"json_schema_extra": {"examples": [
        {"texte": "ana f azilal"},
        {"latitude": 31.96, "longitude": -6.57},
        {"texte": "fin kayn sbitar f bni mlal", "type_centre": "hopital"},
        {"texte": "kifach ndir l'attestation dyal l'i3aqa"},
    ]}}


class ReponseAssistant(BaseModel):
    statut: Statut
    message: str = Field(description="Texte prêt à envoyer sur WhatsApp, en darija (écriture arabe)")
    intention: Optional[str] = Field(None, description="trouver_centre, droits_demarches, salutation ou autre")
    source_intention: Optional[str] = Field(None, description="gemini ou mots_cles (mode hors ligne)")
    lieu: Optional[Lieu] = None
    candidats: list[Lieu] = []
    centres: list[CentreProche] = []


@router.post("/message", response_model=ReponseAssistant)
def message(m: MessageEntrant):
    """Reçoit un message de l'utilisateur et renvoie la réponse prête à envoyer.

    - `centres_trouves` : les centres les plus proches avec téléphone et lien Maps
    - `lieu_inconnu` : demande la position ou la ville
    - `lieu_ambigu` : demande la province (plusieurs communes ont ce nom)
    - `aucun_centre` : rien trouvé pour ce type de centre
    - `droits_demarches` : réponse du RAG (fiches kb/) sur une démarche ou un droit
    - `salutation`, `intention_inconnue` : accueil, ou demande de préciser

    Ne pas envoyer le numéro de téléphone de l'utilisateur : le backend n'en a pas besoin (loi 09-08).
    """
    return traiter(m.texte, m.latitude, m.longitude, m.type_centre, m.limite)
