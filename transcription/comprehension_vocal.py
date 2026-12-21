"""Compréhension d'un vocal en darija : transcription, correction, intention.

Utilisation :
    from comprehension_vocal import comprendre_vocal
    resultat = comprendre_vocal("vocal.ogg")

Test en ligne de commande :
    python comprehension_vocal.py vocal.ogg

Nécessite la variable d'environnement GEMINI_API_KEY.
"""
import json
import sys
import time

import os

from google import genai
from google.genai import errors

MODELE = os.environ.get("INTENTION_MODELE", "gemini-3.5-flash-lite")
_client = None


def client():
    """Client Gemini créé au premier appel (lit GEMINI_API_KEY) : importer ce module ne demande pas de clé."""
    global _client
    if _client is None:
        _client = genai.Client()
    return _client

PROMPT_CORRECTION = """Tu reçois la transcription automatique d'un vocal en darija marocaine.
Elle contient des fautes : mots coupés, lettres en trop, lettres confondues
(ex : ب/و, خ/غ, ل/ن), et surtout des noms de lieux marocains mal écrits :
villes, provinces, communes et villages.

Corrige le texte en darija, en lettres arabes, sans changer le sens et sans rien inventer.

Pour les noms de lieux :
- Corrige seulement l'orthographe du lieu que la personne a dit, puis écris-le
  en lettres latines dans le texte (ex : « دمنا ت » → Demnate).
- Ne remplace JAMAIS un lieu par un autre lieu différent, même proche ou plus connu.
- Si la province est dite, cherche une commune de cette province qui ressemble au mot.
- Si tu ne reconnais pas le lieu, recopie-le tel qu'il est transcrit.

Réponds uniquement avec le texte corrigé, sans explication.

Transcription : """

PROMPT_INTENTION = """Tu analyses le message d'un utilisateur marocain (darija) qui
s'adresse à un assistant pour les personnes en situation de handicap.
Détermine ce qu'il veut. Réponds uniquement en JSON :
{
 "intention": "trouver_centre" | "droits_demarches" | "salutation" | "autre",
 "commune": la commune, ville ou village mentionné, en lettres latines, ou null,
 "province": la province ou préfecture si elle est dite ou évidente, ou null,
 "type_centre": "coaph" | "essp" | "hopital" | null,
 "question": la demande résumée en une phrase en français,
 "theme": le sujet de la demande en 2 à 4 mots en français (ex : "attestation de handicap", "transport adapté"),
 "blocage": "refus" | "papier_manquant" | "attente" | "distance" | "autre" | null,
 "enfant": true | false
}
Règles :
- Ex : « ana f Demnate » → commune "Demnate", province "Azilal".
- Vérifie que la commune appartient bien à la province. Sinon, mets commune à null.
- Ne remplace jamais le lieu dit par un autre lieu.
- S'il demande comment faire une démarche, c'est droits_demarches même s'il cite une ville.
- type_centre : "hopital" s'il dit sbitar/hôpital, "coaph" s'il parle de handicap
  ou d'orientation, sinon null.
- theme : le sujet, même si ce n'est pas un service connu.
- blocage : seulement si la personne dit avoir eu un problème (refus, papier manquant,
  attente sans réponse, centre trop loin), sinon null.
- enfant : true si la demande concerne un enfant, sinon false.
- N'invente rien : si une info n'est pas dans le message ou pas sûre, mets null.

Message : """


def appeler_gemini(prompt: str, config: dict, essais: int = 3) -> str:
    """Appelle Gemini et réessaie si le service est surchargé."""
    for i in range(essais):
        try:
            reponse = client().models.generate_content(
                model=MODELE, contents=prompt, config=config)
            return reponse.text
        except errors.ServerError:
            if i == essais - 1:
                raise
            time.sleep(2 * (i + 1))  # attend 2 s, puis 4 s


def corriger(texte: str) -> str:
    """Corrige la transcription brute, surtout les noms de lieux."""
    return appeler_gemini(PROMPT_CORRECTION + texte, {"temperature": 0}).strip()


def extraire_intention(texte: str) -> dict:
    """Dit ce que veut l'utilisateur : intention, lieu, type de centre, question, thème, blocage."""
    config = {"response_mime_type": "application/json", "temperature": 0}
    return json.loads(appeler_gemini(PROMPT_INTENTION + texte, config))


def comprendre_vocal(chemin_audio: str) -> dict:
    """Vocal → texte brut → texte corrigé → intention.

    Renvoie un dict avec : brut, corrige, intention, commune, province,
    type_centre, question, theme, blocage, enfant.
    """
    from transcription import transcrire  # Whisper + torch : chargés seulement pour un vocal

    brut = transcrire(chemin_audio)
    corrige = corriger(brut)
    return {"brut": brut, "corrige": corrige, **extraire_intention(corrige)}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Utilisation : python comprehension_vocal.py chemin_du_vocal.ogg")
        sys.exit(1)

    debut = time.time()
    for cle, valeur in comprendre_vocal(sys.argv[1]).items():
        print(f"{cle:12}: {valeur}")
    print(f"({time.time() - debut:.1f} s)")
