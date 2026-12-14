"""Compr├⌐hension d'un vocal en darija : transcription, correction, intention.

Utilisation :
    from comprehension_vocal import comprendre_vocal
    resultat = comprendre_vocal("vocal.ogg")

Test en ligne de commande :
    python comprehension_vocal.py vocal.ogg

N├⌐cessite la variable d'environnement GEMINI_API_KEY.
"""
import json
import sys
import time

from google import genai
from google.genai import errors

from transcription import transcrire

client = genai.Client()  # lit GEMINI_API_KEY
MODELE = "gemini-3.5-flash-lite"

PROMPT_CORRECTION = """Tu re├ºois la transcription automatique d'un vocal en darija marocaine.
Elle contient des fautes : mots coup├⌐s, lettres en trop, lettres confondues
(ex : ╪¿/┘ê, ╪«/╪║, ┘ä/┘å), et surtout des noms de lieux marocains mal ├⌐crits :
villes, provinces, communes et villages.

Corrige le texte en darija, en lettres arabes, sans changer le sens et sans rien inventer.

Pour les noms de lieux :
- Corrige seulement l'orthographe du lieu que la personne a dit, puis ├⌐cris-le
  en lettres latines dans le texte (ex : ┬½ ╪»┘à┘å╪º ╪¬ ┬╗ ΓåÆ Demnate).
- Ne remplace JAMAIS un lieu par un autre lieu diff├⌐rent, m├¬me proche ou plus connu.
- Si la province est dite, cherche une commune de cette province qui ressemble au mot.
- Si tu ne reconnais pas le lieu, recopie-le tel qu'il est transcrit.

R├⌐ponds uniquement avec le texte corrig├⌐, sans explication.

Transcription : """

PROMPT_INTENTION = """Tu analyses le message d'un utilisateur marocain (darija) qui
s'adresse ├á un assistant pour les personnes en situation de handicap.
D├⌐termine ce qu'il veut. R├⌐ponds uniquement en JSON :
{
 "intention": "trouver_centre" | "droits_demarches" | "salutation" | "autre",
 "commune": la commune, ville ou village mentionn├⌐, en lettres latines, ou null,
 "province": la province ou pr├⌐fecture si elle est dite ou ├⌐vidente, ou null,
 "type_centre": "coaph" | "essp" | "hopital" | null,
 "question": la demande r├⌐sum├⌐e en une phrase en fran├ºais
}
R├¿gles :
- Ex : ┬½ ana f Demnate ┬╗ ΓåÆ commune "Demnate", province "Azilal".
- V├⌐rifie que la commune appartient bien ├á la province. Sinon, mets commune ├á null.
- Ne remplace jamais le lieu dit par un autre lieu.
- S'il demande comment faire une d├⌐marche, c'est droits_demarches m├¬me s'il cite une ville.
- type_centre : "hopital" s'il dit sbitar/h├┤pital, "coaph" s'il parle de handicap
  ou d'orientation, sinon null.
- N'invente rien : si une info n'est pas dans le message ou pas s├╗re, mets null.

Message : """


def appeler_gemini(prompt: str, config: dict, essais: int = 3) -> str:
    """Appelle Gemini et r├⌐essaie si le service est surcharg├⌐."""
    for i in range(essais):
        try:
            reponse = client.models.generate_content(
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
    """Dit ce que veut l'utilisateur : intention, lieu, type de centre, question."""
    config = {"response_mime_type": "application/json", "temperature": 0}
    return json.loads(appeler_gemini(PROMPT_INTENTION + texte, config))


def comprendre_vocal(chemin_audio: str) -> dict:
    """Vocal ΓåÆ texte brut ΓåÆ texte corrig├⌐ ΓåÆ intention.

    Renvoie un dict avec : brut, corrige, intention, commune, province,
    type_centre, question.
    """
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
