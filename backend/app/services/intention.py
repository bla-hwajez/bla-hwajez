"""Ce que veut l'utilisateur : trouver un centre, une question de droits, une salutation...

Avec une clé Gemini (GEMINI_API_KEY), on utilise transcription/comprehension_vocal.py.
Sans clé, ou si Gemini ne répond pas, une détection par mots-clés prend le relais :
le bot reste utilisable hors ligne pour la démo.
"""
import re
import sys

from app.config import gemini_disponible
from app.services.lieux import chercher_lieu, normaliser

# Mots qui veulent dire « je cherche un endroit » (darija latine, arabe, français)
MOTS_CENTRE = {
    "fin", "fein", "fine", "win", "qrib", "9rib", "proche", "pres", "adresse", "localisation",
    "centre", "centres", "markaz", "merkez", "coaph", "essp", "sbitar", "sbitar", "spitar", "hopital",
    "hospital", "clinique", "mostawsaf", "mustawsaf", "dispensaire",
    "فين", "فاين", "قريب", "مركز", "المركز", "سبيطار", "صبيطار", "السبيطار", "مستشفى", "مستوصف", "المستوصف",
}
MOTS_HOPITAL = {"sbitar", "spitar", "hopital", "hospital", "سبيطار", "صبيطار", "السبيطار", "مستشفى", "urgence",
                "urgences", "ورجانس"}
MOTS_ESSP = {"mostawsaf", "mustawsaf", "dispensaire", "essp", "مستوصف", "المستوصف"}
MOTS_COAPH = {"coaph", "handicap", "i3a9a", "i3aqa", "اعاقه", "الاعاقه", "توجيه"}
# Mots d'une question sur une démarche ou un droit
MOTS_QUESTION = {
    "kifach", "kifash", "chno", "chnou", "chnu", "ach", "wach", "comment", "quoi", "droit", "droits",
    "demarche", "papiers", "dossier", "n9der", "nqder", "ndir", "nakhod", "aide", "da3m", "d3m",
    "كيفاش", "شنو", "اش", "واش", "نقدر", "ندير", "ناخد", "الوراق", "وراق", "دعم", "الحق", "حقوق",
}
SALUTATIONS = {
    "salam", "slm", "slt", "salut", "bonjour", "bonsoir", "hello", "hi", "hey", "ahlan", "marhba", "labas",
    "السلام", "سلام", "مرحبا", "اهلا", "لاباس", "صباح", "مساء",
}


def _mots(texte: str) -> list[str]:
    """Mots du texte, latins sans accents, arabes sans hamza ni ta marbouta."""
    mots = []
    for mot in re.split(r"[\s'’.,;:!?()«»\"/؟،-]+", (texte or "").lower()):
        if not mot:
            continue
        if re.search(r"[؀-ۿ]", mot):
            mot = re.sub("[أإآ]", "ا", mot).replace("ة", "ه").replace("ى", "ي")
        else:
            mot = normaliser(mot)
        mots.append(mot)
    return mots


def _type_centre(mots: set) -> str | None:
    if mots & MOTS_HOPITAL:
        return "hopital"
    if mots & MOTS_ESSP:
        return "essp"
    if mots & MOTS_COAPH:
        return "coaph"
    return None


def intention_locale(texte: str) -> dict:
    """Détection par mots-clés, sans Gemini. Même format que comprehension_vocal.extraire_intention."""
    from recherche import scores  # rag/recherche.py : mots-clés des fiches de droits

    mots = set(_mots(texte))
    lieu = chercher_lieu(texte or "")
    a_un_lieu = lieu["trouve"] or bool(lieu["candidats"])
    fiches = scores(texte or "")
    cherche_centre = bool(mots & MOTS_CENTRE)
    question = bool(mots & MOTS_QUESTION)

    if cherche_centre and not (fiches and question and not a_un_lieu):
        intention = "trouver_centre"
    elif fiches or question:
        intention = "droits_demarches"
    elif a_un_lieu:
        intention = "trouver_centre"
    elif mots & SALUTATIONS:
        intention = "salutation"
    else:
        intention = "autre"

    return {"intention": intention, "commune": None, "province": None,
            "type_centre": _type_centre(mots), "question": None, "theme": None,
            "blocage": None, "enfant": None, "source_intention": "mots_cles"}


def analyser(texte: str) -> dict:
    """Intention du message. Gemini si possible, sinon mots-clés."""
    if not texte:
        return {}
    if gemini_disponible():
        try:
            from comprehension_vocal import extraire_intention
            resultat = extraire_intention(texte)
            if isinstance(resultat, dict) and resultat.get("intention"):
                resultat["source_intention"] = "gemini"
                return resultat
        except Exception as erreur:  # quota, réseau, JSON invalide... on ne bloque pas l'utilisateur
            print(f"Gemini indisponible pour l'intention, mots-clés à la place : {erreur}", file=sys.stderr)
    return intention_locale(texte)
