"""POST /assistant/voice : vocal WhatsApp -> transcription (Whisper darija) -> même chemin que l'écrit."""
import os
import sys
import tempfile
import traceback

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import gemini_disponible
from app.services import messages
from app.services.conversation import traiter
from app.services.intention import analyser

router = APIRouter(prefix="/assistant", tags=["assistant (WhatsApp)"])

FORMATS = {".mp4", ".ogg", ".wav", ".mp3", ".m4a", ".opus", ".webm", ".aac"}
TAILLE_MAX = 15 * 1024 * 1024


def diagnostic_vocal() -> str | None:
    """None si les vocaux peuvent marcher, sinon la vraie raison (paquet manquant, DLL de torch...)."""
    for paquet in ("librosa", "torch", "transformers", "imageio_ffmpeg"):
        try:
            __import__(paquet)
        except Exception as erreur:  # pas seulement ImportError : torch sous Windows lève OSError (DLL)
            return f"{paquet} : {type(erreur).__name__}: {erreur}"
    return None


def vocal_installe() -> bool:
    """Vrai si les paquets de requirements-vocal.txt s'importent. Sinon la raison est écrite dans la console."""
    raison = diagnostic_vocal()
    if raison:
        print(f"Vocaux désactivés -> {raison}\n"
              f"  Python utilisé : {sys.executable}\n"
              f"  Corriger : \"{sys.executable}\" -m pip install -r requirements-vocal.txt", file=sys.stderr)
    return raison is None


def comprendre(chemin: str) -> dict:
    """Vocal -> {brut, corrige, intention...}. Corrige le texte avec Gemini seulement s'il y a une clé."""
    from transcription import transcrire

    brut = transcrire(chemin)
    corrige = brut
    if gemini_disponible():
        try:
            from comprehension_vocal import corriger
            corrige = corriger(brut) or brut
        except Exception as erreur:
            print(f"Correction Gemini impossible, texte brut gardé : {erreur}", file=sys.stderr)
    return {"brut": brut, "corrige": corrige, **analyser(corrige)}


@router.get("/voice/statut")
def statut_vocal():
    """Dit si les vocaux sont activés sur ce serveur (le simulateur s'en sert)."""
    raison = diagnostic_vocal()
    return {"vocal": raison is None, "raison": raison, "python": sys.executable,
            "gemini": gemini_disponible()}


@router.post("/voice")
async def recevoir_vocal(audio: UploadFile = File(...), type_centre: str = Form("coaph")):
    extension = os.path.splitext(audio.filename or "")[1].lower()
    if extension not in FORMATS:
        raise HTTPException(400, "Format audio non supporté")
    if type_centre not in ("coaph", "essp", "hopital"):
        type_centre = "coaph"
    if not vocal_installe():
        raise HTTPException(503, messages.vocal_indisponible())

    contenu = await audio.read()
    if len(contenu) > TAILLE_MAX:
        raise HTTPException(413, "Fichier audio trop volumineux")

    fichier_temp = None
    try:
        with tempfile.NamedTemporaryFile(suffix=extension, delete=False) as temp:
            temp.write(contenu)
            fichier_temp = temp.name

        resultat = comprendre(fichier_temp)
        texte = resultat.get("corrige") or resultat.get("brut")
        if not texte:
            raise HTTPException(422, "Transcription vide")

        reponse = traiter(texte, type_centre=type_centre, canal="vocal", resultat=resultat)
        return {"transcription": texte, "commune": resultat.get("commune"),
                "province": resultat.get("province"), "question": resultat.get("question"), **reponse}
    except HTTPException:
        raise
    except Exception as erreur:
        traceback.print_exc()
        raise HTTPException(500, f"Erreur traitement vocal : {erreur}")
    finally:
        if fichier_temp and os.path.exists(fichier_temp):
            os.remove(fichier_temp)
