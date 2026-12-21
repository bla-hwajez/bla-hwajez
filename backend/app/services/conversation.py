"""Le cœur du bot : un message (texte, position ou vocal transcrit) -> la réponse à envoyer.

Utilisé par POST /assistant/message et POST /assistant/voice, pour que l'écrit et le vocal
suivent exactement le même chemin.
"""
from typing import Optional

from app.services import messages
from app.services.assistant import NB_CENTRES, repondre, texte_de_recherche
from app.services.droits import enregistrer, repondre_droits_demarches
from app.services.intention import analyser


def traiter(texte: Optional[str], latitude: Optional[float] = None, longitude: Optional[float] = None,
            type_centre: str = "coaph", limite: int = NB_CENTRES, canal: str = "texte",
            resultat: Optional[dict] = None) -> dict:
    """Renvoie la réponse (statut, message, lieu, candidats, centres, intention).

    `resultat` : intention déjà calculée (le vocal l'obtient avec la transcription).
    """
    if resultat is None:
        resultat = analyser(texte) if texte else {}
    intention = resultat.get("intention")
    droits = None

    if not texte and latitude is not None:
        # L'utilisateur a seulement partagé sa position
        intention = "trouver_centre"
        reponse = repondre(None, latitude, longitude, type_centre, limite)
    elif not texte:
        reponse = {"statut": "lieu_inconnu", "message": messages.lieu_inconnu()}
    elif intention == "trouver_centre":
        recherche = texte_de_recherche(resultat.get("commune"), resultat.get("province"), texte)
        reponse = repondre(recherche, latitude, longitude, resultat.get("type_centre") or type_centre, limite)
        if reponse["statut"] == "lieu_inconnu" and recherche != texte:
            # Gemini a mal lu le lieu : on retente avec le message d'origine
            reponse = repondre(texte, latitude, longitude, resultat.get("type_centre") or type_centre, limite)
    elif intention == "droits_demarches":
        reponse, droits = repondre_droits_demarches(texte, resultat.get("question"), latitude, longitude)
    elif intention == "salutation":
        reponse = {"statut": "salutation", "message": messages.salutation()}
    else:
        reponse = {"statut": "intention_inconnue", "message": messages.intention_inconnue()}

    reponse = {"lieu": None, "candidats": [], "centres": [], **reponse, "intention": intention,
               "source_intention": resultat.get("source_intention")}
    if texte or latitude is not None:
        enregistrer(canal if texte else "position", resultat, reponse, texte, droits)
    return reponse
