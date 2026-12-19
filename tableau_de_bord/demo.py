"""Données de démonstration pour le tableau de bord, marquées source = demo.

Les régions sont tirées selon le nombre de personnes en situation de handicap (HCP),
les distances sont les vraies distances au centre le plus proche, et les questions de
droits viennent des questions de test du RAG. Les proportions ci-dessous sont des
hypothèses, à remplacer par ce qu'on observe en entretien.

    python tableau_de_bord/demo.py            # ajoute 800 lignes
    python tableau_de_bord/demo.py --vider    # supprime les lignes demo, puis en ajoute 800
"""
import csv
import math
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "rag"))

import journal
from recherche import BASE, chercher

NOMBRE = 800
SEMAINES = 8
INTENTIONS = {"trouver_centre": 45, "droits_demarches": 40, "autre": 10, "salutation": 5}
TYPES_CENTRE = {"coaph": 50, "essp": 30, "hopital": 20}
CANAUX = {"texte": 55, "vocal": 45}
PART_ENFANT = 0.3
PART_BLOCAGE = 0.12
BLOCAGES = {"attente": 40, "papier_manquant": 25, "refus": 20, "distance": 15}
PART_SECOURS = 0.03
HORS_SUJET = {"transport adapté": 30, "aide à domicile": 20, "emploi dans le privé": 20,
              "logement adapté": 15, "aide pour les médicaments": 15}
THEMES = {"attestation_handicap": "attestation de handicap", "carte_reduction_train": "réduction train",
          "carte_psh": "carte handicap", "avantages": "droits en général", "asd_rsu": "aide sociale directe",
          "fonds_appui": "appareillage", "loi_cadre_97_13": "droits et recours"}

rng = random.Random(2026)


def tirer(poids: dict) -> str:
    return rng.choices(list(poids), weights=list(poids.values()))[0]


def distance_km(lat1, lon1, lat2, lon2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def charger():
    with open(BASE / "data" / "ref" / "provinces.csv", encoding="utf-8-sig") as f:
        provinces = list(csv.DictReader(f))
    with open(BASE / "processed" / "centres.csv", encoding="utf-8-sig") as f:
        centres = list(csv.DictReader(f))
    with open(BASE / "rag" / "questions_test.csv", encoding="utf-8") as f:
        questions = [q["question"] for q in csv.DictReader(f)]
    return provinces, centres, questions


def plus_proche(province: dict, centres: list, type_centre: str) -> dict:
    lat, lon = float(province["lat"]), float(province["lon"])
    c = min((c for c in centres if c["type"] == type_centre),
            key=lambda c: distance_km(lat, lon, float(c["latitude"]), float(c["longitude"])))
    return {"type": type_centre, "province": c["province"],
            "distance_km": round(distance_km(lat, lon, float(c["latitude"]), float(c["longitude"])), 1)}


def generer(nombre: int = NOMBRE) -> list:
    provinces, centres, questions = charger()
    poids_regions = {r: e for r, (e, _) in journal.effectifs_regions().items()}
    aujourd_hui = date.today()
    lignes = []
    for _ in range(nombre):
        region = tirer(poids_regions)
        province = rng.choice([p for p in provinces if p["region"] == region])
        intention = tirer(INTENTIONS)
        resultat = {"intention": intention, "enfant": rng.random() < PART_ENFANT,
                    "blocage": tirer(BLOCAGES) if rng.random() < PART_BLOCAGE else None}
        reponse, droits, texte = {"lieu": {"province": province["nom"]}}, None, None

        if intention == "trouver_centre":
            centre = plus_proche(province, centres, tirer(TYPES_CENTRE))
            reponse.update(statut="centres_trouves", centres=[centre])
            resultat["theme"] = "recherche de centre"
        elif intention == "droits_demarches":
            texte = rng.choice(questions)
            droits = {"fiches": chercher(texte), "secours": rng.random() < PART_SECOURS}
            reponse["statut"] = "droits_demarches"
            resultat["theme"] = THEMES[droits["fiches"][0]]
        elif intention == "autre":
            reponse["statut"] = "intention_inconnue"
            resultat["theme"] = tirer(HORS_SUJET)
        else:
            reponse["statut"] = "salutation"
            resultat.update(enfant=False, blocage=None)

        ligne = journal.ligne(tirer(CANAUX), resultat, reponse, texte, droits, source="demo")
        ligne["date"] = (aujourd_hui - timedelta(days=rng.randrange(7 * SEMAINES))).isoformat()
        lignes.append(ligne)
    return lignes


if __name__ == "__main__":
    if "--vider" in sys.argv:
        with journal.connecter() as db:
            db.execute("DELETE FROM demandes WHERE source = 'demo'")
    journal.enregistrer(generer())
    print(f"{NOMBRE} lignes de démonstration ajoutées dans {journal.FICHIER.name}")
