"""Logique de la route POST /assistant/message.

Le backend ne garde rien en mémoire entre deux messages (pas de numéro, pas d'historique) :
chaque appel est indépendant. C'est plus simple et ça respecte la loi 09-08.
"""
from typing import Optional

from app.services import messages
from app.services.centres import centres_proches
from app.services.lieux import chercher_lieu

NB_CENTRES = 2


def texte_de_recherche(commune: Optional[str], province: Optional[str], repli: Optional[str]) -> Optional[str]:
    """Texte à donner à la recherche de lieu.

    Gemini renvoie la commune et la province en lettres latines (« El Attaouia », « El Kelâat Es-Sraghna »).
    On les utilise de préférence au message brut, écrit en arabe, que la recherche ne reconnaît pas.
    Si Gemini n'a trouvé aucun lieu, on garde le message d'origine.
    """
    lieu = " ".join(x.strip() for x in (commune, province) if x and x.strip())
    return lieu or repli


def _chercher_centres(lat: float, lon: float, type_centre: str, limite: int) -> list[dict]:
    """« sbitar » : l'hôpital le plus proche + les centres de santé (ESSP) les plus proches.

    Les ESSP sont 18 fois plus nombreux que les hôpitaux : sans cette règle, ils prendraient
    toute la liste. Les deux listes sont mélangées puis triées par distance.
    """
    if type_centre == "hopital":
        hop = centres_proches(lat, lon, "hopital", 1)
        essp = centres_proches(lat, lon, "essp", max(limite - len(hop), 0))
        return sorted(hop + essp, key=lambda c: c["distance_km"])
    return centres_proches(lat, lon, type_centre, limite)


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

    centres = _chercher_centres(lat, lon, type_centre, limite)
    if not centres:
        return {"statut": "aucun_centre", "message": messages.aucun_centre(type_centre),
                "lieu": lieu, "candidats": [], "centres": []}
    return {"statut": "centres_trouves",
            "message": messages.centres_trouves(centres, type_centre, lieu),
            "lieu": lieu, "candidats": [], "centres": centres}
