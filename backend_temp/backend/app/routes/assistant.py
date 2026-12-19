from typing import Literal, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field, model_validator

from app.config import LIMITE_MAX
from app.schemas import CentreProche, Lieu, TypeCentre
from app.services.assistant import NB_CENTRES, repondre
from app.services.droits import enregistrer, repondre_droits_demarches

from comprehension_vocal import extraire_intention

router = APIRouter(prefix="/assistant", tags=["assistant (WhatsApp)"])


class MessageEntrant(BaseModel):
    texte: Optional[str] = Field(None, max_length=1000)
    latitude: Optional[float] = Field(None, ge=20, le=36.5)
    longitude: Optional[float] = Field(None, ge=-17.5, le=-0.9)
    type_centre: TypeCentre = "coaph"
    limite: int = Field(NB_CENTRES, ge=1, le=LIMITE_MAX)

    @model_validator(mode="after")
    def position_complete(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Donner latitude et longitude ensemble")
        return self


class ReponseAssistant(BaseModel):
    statut: str
    message: str
    lieu: Optional[Lieu] = None
    candidats: list[Lieu] = []
    centres: list[CentreProche] = []


@router.post("/message", response_model=ReponseAssistant)
def message(m: MessageEntrant):
    resultat = extraire_intention(m.texte) if m.texte else {}
    droits = None

    if resultat.get("intention") == "droits_demarches":
        reponse, droits = repondre_droits_demarches(m.texte, resultat.get("question"))
    else:
        reponse = repondre_message(m, resultat)

    if m.texte or m.latitude is not None:
        enregistrer("texte" if m.texte else "position", resultat, reponse, m.texte, droits)
    return reponse


def repondre_message(m: MessageEntrant, resultat: dict):

    # Cas 1 : l'utilisateur partage uniquement sa position
    if not m.texte and m.latitude is not None:
        return repondre(
            None, m.latitude, m.longitude,
            m.type_centre, m.limite
        )

    # Cas 2 : analyser l'intention du message écrit
    if m.texte:
        intention = resultat.get("intention")

        if intention == "trouver_centre":
            type_detecte = resultat.get("type_centre") or m.type_centre

            return repondre(
                m.texte,
                m.latitude,
                m.longitude,
                type_detecte,
                m.limite
            )

        if intention == "salutation":
            return {
                "statut": "salutation",
                "message": "مرحبا بيك! 😊 كيفاش نقدر نعاونك؟"
            }

        return {
            "statut": "intention_inconnue",
            "message": "سمح ليا، ما فهمتش الطلب ديالك مزيان. نقدر نعاونك تلقى مركز قريب منك. شنو نوع المركز اللي كتقلب عليه؟"
        }

    return {
        "statut": "intention_inconnue",
        "message": "عافاك كتب ليا شنو كتقلب عليه أو شارك الموقع ديالك."
    }