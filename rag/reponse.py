"""Réponse aux questions sur les droits et les démarches, à partir des fiches kb/darija
(contenu de kb/fiches en darija) et des consignes de kb/fiches.

Utilisation :
    from reponse import repondre_droits
    resultat = repondre_droits("بغيت ندير البطاقة ديال التران لولدي")
    print(resultat["message"])

Le backend peut donner le COAPH le plus proche (dict avec nom, telephone, adresse, lien_maps) :
    repondre_droits(texte, question=intention["question"], coaph=centre)

Test en ligne de commande :
    python rag/reponse.py "kifach ndir l'attestation l weldi"

Nécessite la variable d'environnement GEMINI_API_KEY.
"""
import csv
import os
import re
import sys
import time

from google import genai
from google.genai import errors

from recherche import ARABE, BASE, FICHES, chercher, normaliser

# flash-lite : gratuit, 15 requêtes par minute. Avec la version payante :
# RAG_MODELE=gemini-3.5-flash,gemini-3.5-flash-lite
MODELES = os.environ.get("RAG_MODELE", "gemini-3.5-flash-lite").split(",")
LIMITE_WHATSAPP = 1600

_client = None


def client():
    """Client Gemini créé au premier appel (lit GEMINI_API_KEY)."""
    global _client
    if _client is None:
        _client = genai.Client()
    return _client

PROMPT = """Tu es Bla Hwajez, un assistant WhatsApp qui aide les personnes en situation de
handicap au Maroc et leurs familles.

Réponds au message ci-dessous en utilisant UNIQUEMENT les fiches données. Les fiches sont déjà
en darija : choisis ce qui répond à la question et reprends leurs mots et leurs phrases tels quels.
Ne traduis pas et ne remplace pas leurs mots par d'autres. Les consignes sont en français :
suis-les, mais ne traduis jamais leurs mots (« code » se dit رمز التحقق, comme dans la fiche).

Règles :
- Écris UNIQUEMENT en darija marocaine avec des lettres arabes. Les lettres latines seulement pour
  les noms écrits ainsi dans les fiches (IDMAJ, Khadamaty, COAPH, AMO, CNIE...), les villes et les liens.
  COAPH s'écrit toujours COAPH.
- N'ajoute rien qui n'est pas dans les fiches : ni ministère, ni montant, ni document, ni appareil.
  Si la réponse n'y est pas, dis-le et conseille d'appeler ou de passer au COAPH.
- Ne dis jamais « عندك الحق » ou « غادي تاخد » : dis ce qu'on peut demander et à quelles
  conditions (« تقدر تطلب… إلى كنتي… »). C'est l'administration qui décide.
- Dis « شخص في وضعية إعاقة », jamais « معاق ». Ton chaleureux, pas de « علاش ».
- Ne répète pas le message de la personne. Ne suppose rien sur elle : ne parle d'un enfant
  que si elle en parle.
- Réponds seulement à ce qui est demandé : ne recopie pas les autres parties de la fiche
  (par exemple, pas de partie sur l'école si la question parle d'un appareil).
- Respecte les consignes données avec chaque fiche.
- Si la personne parle d'un enfant ou donne un âge, adapte la réponse.
- Pour une démarche : les étapes numérotées et la liste des documents.
- Donne le lien officiel utile, tel qu'il est écrit.
- {coaph}
- Au plus 900 caractères. Pas de titres, pas de tableau, pas d'astérisques (*).
  Va à la ligne entre les parties, jamais au milieu d'une phrase.
- Ne te présente pas. Tu n'es pas le ministère : ne dis jamais « موقعنا », « عندنا » ou « notre site ».
- Termine par une courte question pour savoir si la personne a besoin d'autre chose.

Liens officiels :
{liens}

Fiches :
{fiches}

Message de la personne : {message}
{question}"""

DEMANDE_VILLE = "عافاك صيفط لينا الموقع ديالك فواتساب ولا سمية المدينة ديالك باش نعطيوك أقرب مركز COAPH."

SANS_COAPH = ("Si une fiche demande de donner le COAPH le plus proche, recopie exactement cette phrase, "
              f"sans changer un mot : « {DEMANDE_VILLE} »")


def charger_darija() -> dict:
    return {f.stem: f.read_text(encoding="utf-8") for f in sorted((BASE / "kb" / "darija").glob("*.md"))}


DARIJA = charger_darija()


def texte_fiche(fiche: str) -> str:
    """Texte en darija de la fiche + ses consignes (partie « Ce que le bot doit dire ou éviter »)."""
    if fiche not in DARIJA:
        return FICHES[fiche]
    consignes = FICHES[fiche].split("## Ce que le bot doit dire ou éviter")[-1].strip()
    return f"{DARIJA[fiche].strip()}\n\nConsignes :\n{consignes}"


def liens_officiels(fiches: list) -> list:
    with open(BASE / "kb" / "liens.csv", encoding="utf-8-sig") as f:
        return [(l["nom"], l["url"]) for l in csv.DictReader(f)
                if l["type"] == "lien_officiel" and l["fiche"].removesuffix(".md") in fiches]


MESSAGE_SECOURS = ("سمح ليا، الخدمة عامرة دابا. عاود صيفط السؤال ديالك من بعد شوية.\n\n"
                   "فهاد الوقت، تقدر تشوف المواقع الرسمية:\n{liens}\n\n"
                   "ولا تقدر تمشي ولا تعيط لأقرب مركز COAPH.")


def appeler_modele(modele: str, prompt: str, dernier: bool) -> str:
    for i in range(2):
        try:
            reponse = client().models.generate_content(
                model=modele, contents=prompt, config={"temperature": 0})
            return reponse.text.strip()
        except errors.ServerError:
            # 503 : modèle surchargé, on réessaie une fois
            if i == 1:
                raise
            time.sleep(5)
        except errors.ClientError as erreur:
            # 429 : limite gratuite par minute. La limite est par modèle :
            # on passe au modèle suivant, ou on attend la minute suivante s'il n'y en a plus.
            if erreur.code != 429 or not dernier or i == 1:
                raise
            time.sleep(40)


def appeler_gemini(prompt: str) -> tuple:
    """Essaie les modèles de MODELES dans l'ordre. Renvoie (texte, modèle)."""
    for n, modele in enumerate(MODELES, 1):
        try:
            return appeler_modele(modele, prompt, dernier=n == len(MODELES)), modele
        except errors.APIError as erreur:
            derniere = erreur
    raise derniere


SIGLES = {"idmaj", "khadamaty", "coaph", "amo", "tadamon", "chamil", "rsu", "rnp", "cnie", "asd",
          "oncf", "cnss", "cnops", "ramed", "idcs", "whatsapp", "agr", "anapec", "hcp"}


def charger_lieux() -> set:
    """Noms de lieux du Maroc (provinces, communes) : ils peuvent rester en lettres latines."""
    lieux = set()
    for fichier, colonnes in [("data/ref/provinces.csv", ["nom"]), ("processed/centres.csv", ["commune", "province"])]:
        chemin = BASE / fichier
        if chemin.exists():
            with open(chemin, encoding="utf-8-sig") as f:
                for ligne in csv.DictReader(f):
                    for c in colonnes:
                        lieux.update(normaliser(ligne[c]).split())
    return lieux


LIEUX = charger_lieux()


def separer(message: str) -> str:
    """Ajoute un espace entre une lettre arabe et une lettre latine collées."""
    message = re.sub(r"([ء-يٱ-ۓ])([A-Za-zÀ-ÿ])", r"\1 \2", message)
    return re.sub(r"([A-Za-zÀ-ÿ])([ء-يٱ-ۓ])", r"\1 \2", message)


def assez_arabe(message: str) -> bool:
    """Vrai si la réponse est en lettres arabes ; en lettres latines, seulement les sigles et les lieux."""
    texte = separer(re.sub(r"(https?://|www\.)\S+", "", message))
    if re.search(r"[^\W\d_؀-ۿA-Za-zÀ-ÿ]", texte):
        return False  # lettres d'un autre alphabet
    for mot in re.findall(r"[^\W\d_]+", texte):
        if ARABE.search(mot):
            continue
        if normaliser(mot) not in SIGLES | LIEUX:
            return False  # mot français ou mot coupé
    return True


def probleme(message: str) -> str:
    """Ce qui ne va pas dans la réponse, pour la faire réécrire une fois."""
    if not assez_arabe(message):
        return "contenait du français, de la darija en lettres latines ou des mots mélangés."
    if len(message) > 1400:
        return "était trop longue : garde l'essentiel, 900 caractères au plus."
    return ""


def couper(message: str) -> str:
    """Sécurité : WhatsApp (Twilio) coupe au-delà de 1 600 caractères."""
    while len(message) > LIMITE_WHATSAPP and "\n" in message:
        message = message.rsplit("\n", 1)[0]
    return message[:LIMITE_WHATSAPP]


def gemini_configure() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))


def extrait_fiche(fiche: str, maximum: int = 800) -> str:
    """Début de la fiche en darija, coupé entre deux parties (mode hors ligne, sans Gemini)."""
    texte = DARIJA.get(fiche, "").strip()
    morceaux, total = [], 0  # (ligne, est_un_titre)
    for ligne in texte.splitlines():
        ligne = ligne.strip()
        if not ligne:
            continue
        titre = ligne.startswith("#")
        ligne = ligne.lstrip("#").strip() if titre else ligne
        if total + len(ligne) > maximum and morceaux:
            break
        morceaux.append((ligne, titre))
        total += len(ligne) + 1
    while len(morceaux) > 1 and morceaux[-1][1]:  # pas de titre sans contenu à la fin
        morceaux.pop()
    return "\n".join(l for l, _ in morceaux)


def reponse_hors_ligne(fiches: list, liens: list, coaph: dict = None) -> str:
    """Réponse sans Gemini : on recopie la fiche en darija la plus pertinente, telle quelle."""
    parties = [extrait_fiche(fiches[0])]
    if liens:
        parties.append("\n".join(url for _, url in liens[:2]))
    if coaph:
        centre = f"أقرب مركز ليك: {coaph['nom']}"
        if coaph.get("telephone"):
            centre += f"، التيليفون: {coaph['telephone']}"
        if coaph.get("lien_maps"):
            centre += f"\n{coaph['lien_maps']}"
        parties.append(centre)
    else:
        parties.append(DEMANDE_VILLE)
    parties.append("واش محتاج شي حاجة أخرى؟")
    return couper("\n\n".join(p for p in parties if p))


def repondre_droits(message: str, question: str = None, coaph: dict = None) -> dict:
    """Renvoie le message à envoyer, les fiches utilisées et les liens proposés."""
    fiches = chercher(f"{message} {question or ''}")
    liens = liens_officiels(fiches)

    if not gemini_configure():
        return {"message": reponse_hors_ligne(fiches, liens, coaph), "fiches": fiches,
                "liens": [u for _, u in liens], "modele": "hors_ligne"}

    if coaph:
        centre = f"أقرب مركز ليك: {coaph['nom']}"
        if coaph.get("telephone"):
            centre += f"، التيليفون: {coaph['telephone']}"
        if coaph.get("adresse"):
            centre += f"، العنوان: {coaph['adresse']}"
        if coaph.get("lien_maps"):
            centre += f"\n{coaph['lien_maps']}"
        consigne_coaph = ("Si une fiche demande de donner le COAPH le plus proche, recopie exactement "
                          f"ces lignes : « {centre} »")
    else:
        consigne_coaph = SANS_COAPH

    prompt = PROMPT.format(
        coaph=consigne_coaph,
        liens="\n".join(f"- {nom} : {url}" for nom, url in liens) or "- aucun",
        fiches="\n\n".join(texte_fiche(f) for f in fiches),
        message=message,
        question=f"(Résumé de la demande : {question})" if question else "",
    )
    try:
        message_bot, modele = appeler_gemini(prompt)
    except Exception as erreur:  # quota, clé invalide, réseau : on répond quand même avec la fiche
        print(f"Gemini indisponible, réponse tirée de la fiche : {erreur}", file=sys.stderr)
        return {"message": reponse_hors_ligne(fiches, liens, coaph), "fiches": fiches,
                "liens": [u for _, u in liens], "secours": True, "modele": "hors_ligne"}
    defaut = probleme(message_bot)
    if defaut:
        message_bot, modele = appeler_gemini(f"{prompt}\nTa réponse précédente {defaut} Réécris-la.")
    message_bot = separer(message_bot.replace("*", "")).replace("موقعنا", "الموقع الرسمي")
    return {"message": couper(message_bot), "fiches": fiches, "liens": [u for _, u in liens], "modele": modele}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print('Utilisation : python rag/reponse.py "votre question"')
        sys.exit(1)

    debut = time.time()
    resultat = repondre_droits(sys.argv[1])
    print(resultat["message"])
    print(f"\nfiches : {resultat['fiches']}  ({time.time() - debut:.1f} s)")
