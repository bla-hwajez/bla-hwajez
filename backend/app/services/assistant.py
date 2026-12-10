"""Logique de la route POST /assistant/message.

Le backend ne garde rien en mémoire entre deux messages (pas de numéro, pas d'historique) :
chaque appel est indépendant. C'est plus simple et ça respecte la loi 09-08.
"""
from typing import Optional

from app.services import messages
from app.services.centres import centres_proches
from app.services.lieux import chercher_lieu

NB_CENTRES = 2


def repondre(texte: Optional[str], latitude: Optional[float], longitude: Optional[float],
             type_centre: str = "coaph", limite: int = NB_CENTRES) -> dict:
    lieu = None
    if latitude is not None and longitude is not None:
        lat, lon = latitude, longitude
    else:
        r = chercher_lieu(texte or "")
        if r["candidats"]:
            return {"statut": "lieu_ambigu", "message": messages.lieu_ambigu(r["candidats"]),
                    "lieu": None, "candidats": r["candidats"], "centres": []}
        if not r["trouve"]:
            return {"statut": "lieu_inconnu", "message": messages.lieu_inconnu(),
                    "lieu": None, "candidats": [], "centres": []}
        lieu = r["lieu"]
        lat, lon = lieu["latitude"], lieu["longitude"]

    centres = centres_proches(lat, lon, type_centre, limite)
    if not centres:
        return {"statut": "aucun_centre", "message": messages.aucun_centre(type_centre),
                "lieu": lieu, "candidats": [], "centres": []}
    return {"statut": "centres_trouves",
            "message": messages.centres_trouves(centres, type_centre, lieu),
            "lieu": lieu, "candidats": [], "centres": centres}
