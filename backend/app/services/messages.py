"""Textes envoyés à l'utilisateur, en darija (écriture arabe).

Tous les textes sont ici : pour corriger une phrase, il suffit de modifier ce fichier.
Les noms de lieux et de centres restent en lettres latines, comme dans les données.
"""

NOMS_TYPES = {
    "coaph": "مراكز التوجيه ومساعدة الأشخاص في وضعية إعاقة (COAPH)",
    "essp": "المراكز الصحية",
    "hopital": "السبيطارات والمراكز الصحية",
}

LIMITE_WHATSAPP = 1600  # Twilio coupe au-delà de 1 600 caractères


def _km(d: float) -> str:
    return f"{d:.1f}".replace(".", ",") + " كلم"


def _bloc_centre(i: int, c: dict, avec_distance: bool = True) -> str:
    lieu = f"📍 {c['commune']} ({c['province']})"
    if avec_distance:
        lieu += f" — {_km(c['distance_km'])}"
    lignes = [f"{i}. *{c['nom']}*", lieu]
    if c.get("adresse"):
        lignes.append(f"🏠 {c['adresse']}")
    if c.get("telephone"):
        lignes.append(f"📞 {c['telephone']}")
    elif c["type"] == "coaph":
        lignes.append("📞 النمرة ماكايناش عندنا")
    lignes.append(f"🗺️ {c['lien_maps']}")
    return "\n".join(lignes)


def centres_trouves(centres: list[dict], type_centre: str, lieu: dict | None) -> str:
    entete = f"هادو أقرب {NOMS_TYPES[type_centre]} ليك 👇"
    if lieu:
        entete = f"على حساب {lieu['nom']}، " + entete
    # Distance affichée seulement si le point de départ est assez précis
    avec_distance = not lieu or lieu.get("precision") != "province"
    blocs = [_bloc_centre(i, c, avec_distance) for i, c in enumerate(centres, 1)]
    pied = []
    if any(c["precision_gps"] != "commune" for c in centres):
        pied.append("ℹ️ البلاصة على الخريطة تقريبية (وسط المدينة). عيّط قبل ما تمشي.")
    if lieu:
        pied.append("📍 باش نلقى ليك أقرب مركز بالضبط، صيفط ليا الموقع ديالك.")
    message = "\n\n".join([entete, *blocs, *pied])
    # Sécurité : si c'est trop long pour WhatsApp, on enlève des centres
    while len(message) > LIMITE_WHATSAPP and len(blocs) > 1:
        blocs.pop()
        message = "\n\n".join([entete, *blocs, *pied])
    return message


def aucun_centre(type_centre: str) -> str:
    return f"ما لقيت حتى شي واحد من {NOMS_TYPES[type_centre]} قريب ليك. جرّب نوع آخر ديال المراكز."


def lieu_inconnu() -> str:
    return ("باش نعاونك نلقى أقرب مركز، قول ليا فين ساكن 🙏\n\n"
            "📍 صيفط ليا الموقع ديالك: كليكي على 📎 من بعد «الموقع»\n"
            "✍️ ولا كتب سميت الجماعة (ولا المدينة) و سميت الإقليم\n"
            "مثلا: Demnate Azilal")


def lieu_ambigu(candidats: list[dict]) -> str:
    lignes = [f"{i}. {c['nom']} (إقليم {c['province']})" for i, c in enumerate(candidats, 1)]
    return ("كاينين بزاف ديال البلايص بهاد السمية. فاش من إقليم؟\n\n"
            + "\n".join(lignes)
            + "\n\n✍️ كتب ليا سميت الإقليم.")


def salutation() -> str:
    return ("مرحبا بيك! 😊 أنا Bla Hwajez، كنعاونك تلقى أقرب مركز COAPH، مستوصف ولا سبيطار، "
            "وكنجاوبك على الوراق والحقوق ديال الأشخاص في وضعية إعاقة.\n\n"
            "✍️ كتب ليا فين ساكن (مثلا: ana f Azilal) ولا سولني على شي حاجة "
            "(مثلا: كيفاش ندير شهادة الإعاقة؟)\n"
            "📍 ولا صيفط ليا الموقع ديالك.")


def intention_inconnue() -> str:
    return ("سمح ليا، ما فهمتش الطلب ديالك مزيان. 🙏\n\n"
            "نقدر نعاونك تلقى مركز قريب منك (COAPH، مستوصف، سبيطار) "
            "ولا نجاوبك على شي سؤال على الوراق والحقوق.\n"
            "شنو اللي محتاج؟")


def vocal_indisponible() -> str:
    return ("سمح ليا، الرسائل الصوتية ما خدامينش دابا. ✍️ عافاك كتب ليا الطلب ديالك "
            "ولا صيفط ليا الموقع ديالك 📍")
