"""Réponses du RAG aux questions de droits et de démarches, et journal du tableau de bord."""
import sys
from typing import Optional

import app.config  # noqa: F401  (ajoute rag/ et tableau_de_bord/ au chemin d'import)
import journal
from reponse import repondre_droits

from app.services.centres import centres_proches
from app.services.lieux import chercher_lieu


def repondre_droits_demarches(texte: str, question: str = None, latitude: Optional[float] = None,
                              longitude: Optional[float] = None) -> tuple:
    """Réponse du RAG, avec le COAPH le plus proche si un lieu est cité ou la position partagée.

    Renvoie (réponse, détail du RAG).
    """
    lieu = chercher_lieu(texte)["lieu"]
    if latitude is not None and longitude is not None:
        lat, lon = latitude, longitude
    elif lieu:
        lat, lon = lieu["latitude"], lieu["longitude"]
    else:
        lat = lon = None
    proches = centres_proches(lat, lon, "coaph", 1) if lat is not None else []
    droits = repondre_droits(texte, question=question, coaph=proches[0] if proches else None)
    return {"statut": "droits_demarches", "message": droits["message"], "lieu": lieu}, droits


def enregistrer(canal: str, resultat: dict, reponse: dict, texte: str = None, droits: dict = None):
    """Une ligne anonyme dans le journal. Une erreur ici ne doit pas bloquer la réponse."""
    try:
        journal.enregistrer(journal.ligne(canal, resultat, reponse, texte, droits))
    except Exception as erreur:
        print(f"Journal non enregistré : {erreur}", file=sys.stderr)
