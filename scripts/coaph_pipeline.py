"""
Traitement des centres COAPH : nettoyage, completion, noms francais,
geolocalisation (niveau ville), export CSV + GeoJSON.

Lancer depuis la racine du depot :
    python scripts/coaph_pipeline.py

Entree : raw/coaph_liste_2024-08-19.xlsx
Sorties : processed/coaph_final.csv
          processed/coaph.geojson
"""
import re
import sys
import json
import pandas as pd
from pathlib import Path
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

sys.stdout.reconfigure(encoding="utf-8")

ENTREE = Path("raw/coaph_liste_2024-08-19.xlsx")
SORTIE_CSV = Path("processed/coaph_final.csv")
SORTIE_GEOJSON = Path("processed/coaph.geojson")

# ---------------------------------------------------------------
# 1. LECTURE ET NETTOYAGE
# ---------------------------------------------------------------
df = pd.read_excel(ENTREE, dtype=str)
df = df.rename(columns={
    "الهاتف": "telephone",
    "عنوان المركز": "adresse_ar",
    "الإقليم": "province_ar",
    "الجهة": "region_ar",
})

# Espaces multiples et espaces en debut/fin
for col in ["adresse_ar", "province_ar", "region_ar"]:
    df[col] = df[col].str.replace(r"\s+", " ", regex=True).str.strip()

# Regions : espaces autour du tiret
df["region_ar"] = (
    df["region_ar"]
    .str.replace(r"\s*-\s*", "-", regex=True)
    .str.replace("طنجة تطوان الحسيمة", "طنجة-تطوان-الحسيمة")
)

# Telephone : garder seulement les chiffres
def nettoyer_tel(valeur):
    if pd.isna(valeur):
        return None
    chiffres = re.sub(r"\D", "", valeur)
    return chiffres if chiffres else None

df["telephone"] = df["telephone"].apply(nettoyer_tel)

# Identifiant du centre
df["id_centre"] = [f"COAPH_{i:03d}" for i in range(1, len(df) + 1)]

# ---------------------------------------------------------------
# 2. COMPLETER LES 8 PROVINCES MANQUANTES (deduites de l'adresse)
# ---------------------------------------------------------------
CORRECTIONS_PROVINCE = {
    "COAPH_033": "سطات",       # El Brouj
    "COAPH_034": "سطات",       # Ben Ahmed
    "COAPH_052": "تارودانت",   # Taroudant
    "COAPH_058": "أسا",        # Zag -> province d'Assa-Zag
    "COAPH_061": "السمارة",    # Smara
    "COAPH_065": "العيون",     # Laayoune
    "COAPH_075": "بني ملال",   # Beni Mellal
    "COAPH_078": "خنيفرة",     # Khenifra
}
for id_centre, province in CORRECTIONS_PROVINCE.items():
    df.loc[df["id_centre"] == id_centre, "province_ar"] = province

# Noms de provinces : espaces autour du tiret
df["province_ar"] = df["province_ar"].str.replace(r"\s*-\s*", "-", regex=True)

# ---------------------------------------------------------------
# 3. NOMS FRANCAIS
# ---------------------------------------------------------------
REGIONS_FR = {
    "طنجة-تطوان-الحسيمة": "Tanger-Tétouan-Al Hoceïma",
    "الشرق": "Oriental",
    "فاس-مكناس": "Fès-Meknès",
    "الرباط-سلا-القنيطرة": "Rabat-Salé-Kénitra",
    "بني ملال-خنيفرة": "Béni Mellal-Khénifra",
    "الدار البيضاء-سطات": "Casablanca-Settat",
    "مراكش-اسفي": "Marrakech-Safi",
    "درعة تافيلالت": "Drâa-Tafilalet",
    "سوس-ماسة": "Souss-Massa",
    "كلميم-واد نون": "Guelmim-Oued Noun",
    "العيون-الساقية الحمراء": "Laâyoune-Sakia El Hamra",
    "الداخلة-واد الذهب": "Dakhla-Oued Ed-Dahab",
}

PROVINCES_FR = {
    "تطوان": "Tétouan", "العرائش": "Larache",
    "الصخيرات تمارة": "Skhirat-Témara", "الرباط": "Rabat", "سلا": "Salé",
    "القنيطرة": "Kénitra", "سيدي سليمان": "Sidi Slimane",
    "سيدي قاسم": "Sidi Kacem", "الخميسات": "Khémisset",
    "فاس": "Fès", "بولمان": "Boulemane", "تازة": "Taza",
    "مولاي يعقوب": "Moulay Yacoub", "إفران": "Ifrane",
    "مكناس": "Meknès", "تاونات": "Taounate",
    "وجدة": "Oujda-Angad", "فجيج-بوعرفة": "Figuig", "جرسيف": "Guercif",
    "جرادة": "Jerada", "بركان": "Berkane", "تاوريريت": "Taourirt",
    "الدريوش": "Driouch", "الناظور": "Nador",
    "الرشيدية": "Errachidia", "ورزازات": "Ouarzazate",
    "زاكورة": "Zagora", "تنغير": "Tinghir",
    "الداخلة": "Oued Ed-Dahab", "أوسرد": "Aousserd",
    "الحي الحسني": "Hay Hassani", "سطات": "Settat", "مديونة": "Médiouna",
    "برشيد": "Berrechid", "الفداء-مرس السلطان": "Al Fida-Mers Sultan",
    "عين السبع الحي المحمدي": "Aïn Sebaâ-Hay Mohammadi",
    "سيدي البرنوصي": "Sidi Bernoussi", "المحمدية": "Mohammedia",
    "النواصر": "Nouaceur", "انفا": "Anfa", "بنسليمان": "Benslimane",
    "بنمسيك": "Ben M'Sick", "عين الشق": "Aïn Chock",
    "الجديدة": "El Jadida", "مولاي رشيد": "Moulay Rachid",
    "أكادير": "Agadir-Ida-Outanane", "طاطا": "Tata",
    "اشتوكة ايت باها": "Chtouka-Aït Baha", "تارودانت": "Taroudant",
    "انزكان ايت ملول": "Inezgane-Aït Melloul", "تيزنيت": "Tiznit",
    "سيدي إفني": "Sidi Ifni", "كلميم": "Guelmim", "أسا": "Assa-Zag",
    "طانطان": "Tan-Tan", "السمارة": "Es-Semara", "بوجدور": "Boujdour",
    "طرفاية": "Tarfaya", "العيون": "Laâyoune",
    "مراكش": "Marrakech", "اليوسفية": "Youssoufia", "شيشاوة": "Chichaoua",
    "الرحامنة": "Rehamna", "قلعة السراغنة": "El Kelâa des Sraghna",
    "الصويرة": "Essaouira", "الحوز": "Al Haouz", "آسفي": "Safi",
    "بني ملال": "Béni Mellal", "الفقيه بن صالح": "Fquih Ben Salah",
    "خنيفرة": "Khénifra", "ازيلال": "Azilal", "خريبكة": "Khouribga",
}

df["region_fr"] = df["region_ar"].map(REGIONS_FR)
df["province_fr"] = df["province_ar"].map(PROVINCES_FR)

if df["region_fr"].isna().any() or df["province_fr"].isna().any():
    print("ATTENTION : noms francais manquants :")
    print(df.loc[df["region_fr"].isna() | df["province_fr"].isna(),
                 ["id_centre", "region_ar", "province_ar"]])

# ---------------------------------------------------------------
# 4. GEOLOCALISATION (niveau ville, via OpenStreetMap / Nominatim)
# ---------------------------------------------------------------
# Ville a chercher quand le centre n'est PAS dans le chef-lieu de la province
VILLE_PAR_ID = {
    "COAPH_001": "Martil", "COAPH_003": "Skhirat", "COAPH_011": "Missour",
    "COAPH_018": "Bouarfa", "COAPH_023": "Tafersit",
    "COAPH_028": "Boumalne Dades", "COAPH_030": "Bir Gandouz",
    "COAPH_033": "El Borouj", "COAPH_034": "Ben Ahmed",
    "COAPH_041": "Dar Bouazza", "COAPH_049": "Akka", "COAPH_050": "Biougra",
    "COAPH_051": "Oulad Teima", "COAPH_053": "Ait Melloul",
    "COAPH_058": "Zag", "COAPH_069": "Ben Guerir",
    "COAPH_072": "Tahannaout", "COAPH_074": "Kasba Tadla",
    "COAPH_077": "Mrirt",
}

# Ville a chercher quand le nom de la province n'est pas un nom de ville
VILLE_PAR_PROVINCE = {
    "Agadir-Ida-Outanane": "Agadir", "Oujda-Angad": "Oujda",
    "Figuig": "Bouarfa", "Oued Ed-Dahab": "Dakhla", "Assa-Zag": "Assa",
    "Skhirat-Témara": "Skhirat", "Inezgane-Aït Melloul": "Inezgane",
    "Chtouka-Aït Baha": "Biougra", "Rehamna": "Ben Guerir",
    "Al Haouz": "Tahannaout",
    "Al Fida-Mers Sultan": "Mers Sultan, Casablanca",
    "Aïn Sebaâ-Hay Mohammadi": "Hay Mohammadi, Casablanca",
    "Hay Hassani": "Hay Hassani, Casablanca",
    "Sidi Bernoussi": "Sidi Bernoussi, Casablanca",
    "Anfa": "Anfa, Casablanca",
    "Ben M'Sick": "Ben M'Sick, Casablanca",
    "Aïn Chock": "Aïn Chock, Casablanca",
    "Moulay Rachid": "Moulay Rachid, Casablanca",
}

def ville_pour(ligne):
    if ligne["id_centre"] in VILLE_PAR_ID:
        return VILLE_PAR_ID[ligne["id_centre"]]
    return VILLE_PAR_PROVINCE.get(ligne["province_fr"], ligne["province_fr"])

geolocator = Nominatim(user_agent="bla-hwajez-hackathon (hasnae)", timeout=10)
geocode = RateLimiter(geolocator.geocode, min_delay_seconds=1.2)
deja_cherche = {}

def dans_le_maroc(lat, lon):
    return 20.5 <= lat <= 36.0 and -17.5 <= lon <= -0.9

def chercher(requete):
    if requete in deja_cherche:
        return deja_cherche[requete]
    try:
        lieu = geocode(requete, country_codes="ma")
    except Exception as erreur:
        print("  erreur reseau pour", requete, "->", erreur)
        return None
    resultat = None
    if lieu and dans_le_maroc(lieu.latitude, lieu.longitude):
        resultat = (lieu.latitude, lieu.longitude)
    deja_cherche[requete] = resultat
    return resultat

latitudes, longitudes = [], []
for _, ligne in df.iterrows():
    ville = ville_pour(ligne)
    trouve = chercher(ville + ", Maroc") or chercher(ligne["province_fr"] + ", Maroc")
    if trouve:
        latitudes.append(trouve[0]); longitudes.append(trouve[1])
    else:
        latitudes.append(None); longitudes.append(None)
        print("NON TROUVE :", ligne["id_centre"], ville)

df["Latitude"] = latitudes
df["Longitude"] = longitudes

# Nom affiche par le bot : COAPH + ville du centre (+ quartier si deux centres dans la ville)
QUARTIER_PAR_ID = {
    "COAPH_060": "Hay Al Wahda", "COAPH_061": "Hay Laayadine",
    "COAPH_064": "Hay Al Wifaq", "COAPH_065": "Hay El Marsa",
}
df["ville"] = df.apply(ville_pour, axis=1).str.replace(", Casablanca", "")
df["nom"] = "COAPH " + df["ville"]
quartier = df["id_centre"].map(QUARTIER_PAR_ID)
df.loc[quartier.notna(), "nom"] += " (" + quartier.dropna() + ")"

# ---------------------------------------------------------------
# 5. EXPORT : CSV FINAL + GEOJSON
# ---------------------------------------------------------------
colonnes_finales = [
    "id_centre", "nom", "ville", "region_ar", "region_fr", "province_ar", "province_fr",
    "adresse_ar", "telephone", "Latitude", "Longitude",
]
final = df[colonnes_finales]

SORTIE_CSV.parent.mkdir(parents=True, exist_ok=True)
final.to_csv(SORTIE_CSV, index=False, encoding="utf-8-sig")

features = []
for _, ligne in final.dropna(subset=["Latitude", "Longitude"]).iterrows():
    proprietes = {
        col: (None if pd.isna(ligne[col]) else ligne[col])
        for col in colonnes_finales
        if col not in ("Latitude", "Longitude")
    }
    features.append({
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [float(ligne["Longitude"]), float(ligne["Latitude"])],
        },
        "properties": proprietes,
    })

SORTIE_GEOJSON.write_text(
    json.dumps({"type": "FeatureCollection", "features": features},
               ensure_ascii=False, indent=2),
    encoding="utf-8",
)

# ---------------------------------------------------------------
# 6. CONTROLES
# ---------------------------------------------------------------
print("Lignes :", len(final))
print("Points GeoJSON :", len(features))
manquantes = final.isna().sum()
print("Valeurs manquantes :")
print(manquantes[manquantes > 0] if (manquantes > 0).any() else "aucune")
print("Fichiers crees :", SORTIE_CSV, "et", SORTIE_GEOJSON)