import os
import sys
import tempfile
import traceback

from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from app.services.assistant import repondre

# Importation du module de compréhension vocale
PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "../../../../")
)

TRANSCRIPTION_PATH = os.path.join(PROJECT_ROOT, "transcription_temp")
sys.path.insert(0, TRANSCRIPTION_PATH)

from comprehension_vocal import comprendre_vocal

router = APIRouter(prefix="/assistant", tags=["assistant (WhatsApp)"])


@router.post("/voice")
async def recevoir_vocal(
    audio: UploadFile = File(...),
    type_centre: str = Form("coaph"),
):
    extension = os.path.splitext(audio.filename or "")[1].lower()

    formats_acceptes = [".mp4", ".ogg", ".wav", ".mp3", ".m4a", ".opus",".webm"]

    if extension not in formats_acceptes:
        raise HTTPException(400, "Format audio non supporté")

    fichier_temp = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=extension, delete=False
        ) as temp:
            contenu = await audio.read()

            if len(contenu) > 15 * 1024 * 1024:
                raise HTTPException(413, "Fichier audio trop volumineux")

            temp.write(contenu)
            fichier_temp = temp.name

        # 1. Compréhension vocale : Whisper + Gemini
        resultat = comprendre_vocal(fichier_temp)

        print("\n===== DEBUG VOCAL =====")
        print("RESULTAT GEMINI :", resultat)
        print("=======================\n")

        texte = resultat.get("corrige") or resultat.get("brut")
        intention = resultat.get("intention")

        if not texte:
            raise HTTPException(422, "Transcription vide")

        # 2. Routage selon l'intention détectée
        if intention == "trouver_centre":

            type_detecte = resultat.get("type_centre") or type_centre

            reponse = repondre(
                texte=texte,
                latitude=None,
                longitude=None,
                type_centre=type_detecte,
            )

        elif intention == "droits_demarches":

            reponse = {
                "statut": "intention_non_prise_en_charge",
                "message": (
                    "سمح لينا، المعلومات المتعلقة بالوثائق والإجراءات "
                    "مازال ما متوفراش عندنا. غادي نخدمو على توفيرها قريبا."
                ),
            }

        else:

            reponse = {
                "statut": "intention_inconnue",
                "message": (
                    "سمح لينا، ما فهمناش الطلب ديالك مزيان. "
                    "عاود وضح لينا شنو محتاج."
                ),
            }

        # 3. Réponse complète
        return {
            "transcription": texte,
            "intention": intention,
            "commune": resultat.get("commune"),
            "province": resultat.get("province"),
            "question": resultat.get("question"),
            **reponse,
        }

    except HTTPException:
        raise

    except Exception as erreur:
      traceback.print_exc()
      raise HTTPException(
        status_code=500,
        detail=f"Erreur traitement vocal : {str(erreur)}"
      )

    finally:
        if fichier_temp and os.path.exists(fichier_temp):
            os.remove(fichier_temp)