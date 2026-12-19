"""Réponses du RAG aux questions de droits et de démarches, et journal du tableau de bord."""
import os
import sys

# rag/ et tableau_de_bord/ sont à la racine du dépôt
RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../"))
sys.path.insert(0, os.path.join(RACINE, "rag"))
sys.path.insert(0, os.path.join(RACINE, "tableau_de_bord"))

import journal
from reponse import repondre_droits

from app.services.centres import centres_proches
from app.services.lieux import chercher_lieu


def repondre_droits_demarches(texte: str, question: str = None) -> tuple:
    """Réponse du RAG, avec le COAPH le plus proche si un lieu est cité. Renvoie (réponse, détail du RAG)."""
    lieu = chercher_lieu(texte)["lieu"]
    proches = centres_proches(lieu["latitude"], lieu["longitude"], "coaph", 1) if lieu else []
    droits = repondre_droits(texte, question=question, coaph=proches[0] if proches else None)
    return {"statut": "droits_demarches", "message": droits["message"], "lieu": lieu}, droits


def enregistrer(canal: str, resultat: dict, reponse: dict, texte: str = None, droits: dict = None):
    """Une ligne anonyme dans le journal. Une erreur ici ne doit pas bloquer la réponse."""
    try:
        journal.enregistrer(journal.ligne(canal, resultat, reponse, texte, droits))
    except Exception as erreur:
        print(f"Journal non enregistré : {erreur}", file=sys.stderr)
