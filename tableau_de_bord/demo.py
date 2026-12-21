"""Données de démonstration pour le tableau de bord, marquées source = demo.

Les provinces, les effectifs de personnes en situation de handicap (HCP) et les distances aux
centres sont réels. Les proportions ci-dessous sont des hypothèses, à corriger avec ce qu'on
entend en entretien. Elles suivent quatre idées :
- on pose plus de questions au bot quand le COAPH est loin ;
- les blocages dépendent de la démarche (papier manquant pour l'attestation, refus pour l'aide sociale...) ;
- loin des villes, on envoie plus de vocaux et on manque plutôt de transport et de soins ;
- l'usage du bot augmente de semaine en semaine.

    python tableau_de_bord/demo.py            # ajoute les lignes
    python tableau_de_bord/demo.py --vider    # supprime les lignes demo, puis les ajoute
"""
import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "rag"))

import journal
from journal import distance_km
from recherche import BASE, chercher

NOMBRE = 1500
SEMAINES = 10
DISTANCE_DEMANDE = 40  # à 40 km du COAPH, une province pose deux fois plus de questions
LOIN_KM = 25

INTENTIONS = {"trouver_centre": 45, "droits_demarches": 40, "autre": 10, "salutation": 5}
TYPES_CENTRE = {"coaph": 50, "essp": 30, "hopital": 20}
FICHES = {"attestation_handicap": 30, "carte_reduction_train": 14, "carte_psh": 14, "asd_rsu": 16,
          "fonds_appui": 16, "avantages": 7, "loi_cadre_97_13": 3}

# (part des demandes avec un blocage, causes)
BLOCAGES = {
    "attestation_handicap": (0.30, {"papier_manquant": 50, "attente": 35, "refus": 15}),
    "carte_reduction_train": (0.18, {"papier_manquant": 60, "attente": 25, "refus": 15}),
    "carte_psh": (0.22, {"attente": 60, "papier_manquant": 25, "refus": 15}),
    "asd_rsu": (0.26, {"refus": 55, "attente": 30, "papier_manquant": 15}),
    "fonds_appui": (0.28, {"attente": 55, "refus": 25, "papier_manquant": 20}),
    "avantages": (0.06, {"refus": 50, "attente": 50}),
    "loi_cadre_97_13": (0.05, {"refus": 100}),
}
ENFANT = {"attestation_handicap": 0.40, "carte_reduction_train": 0.25, "carte_psh": 0.30, "asd_rsu": 0.45,
          "fonds_appui": 0.35, "avantages": 0.20, "loi_cadre_97_13": 0.15,
          "coaph": 0.40, "essp": 0.30, "hopital": 0.20, "autre": 0.25}
HORS_SUJET_VILLE = {"emploi dans le privé": 35, "logement adapté": 25, "transport adapté": 15,
                    "aide à domicile": 15, "aide pour les médicaments": 10}
HORS_SUJET_LOIN = {"transport adapté": 40, "aide pour les médicaments": 25, "aide à domicile": 20,
                   "emploi dans le privé": 10, "logement adapté": 5}
THEMES = {"attestation_handicap": "attestation de handicap", "carte_reduction_train": "réduction train",
          "carte_psh": "carte handicap", "avantages": "droits en général", "asd_rsu": "aide sociale directe",
          "fonds_appui": "appareillage", "loi_cadre_97_13": "droits et recours"}

rng = random.Random(2026)


def tirer(poids: dict) -> str:
    return rng.choices(list(poids), weights=list(poids.values()))[0]


def charger():
    with open(BASE / "data" / "ref" / "provinces.csv", encoding="utf-8-sig") as f:
        provinces = list(csv.DictReader(f))
    with open(BASE / "processed" / "centres.csv", encoding="utf-8-sig") as f:
        centres = list(csv.DictReader(f))
    with open(BASE / "rag" / "questions_test.csv", encoding="utf-8") as f:
        questions = {}
        for q in csv.DictReader(f):
            questions.setdefault(q["fiche_attendue"], []).append(q["question"])
    return provinces, centres, questions


def plus_proche(lat: float, lon: float, centres: list, type_centre: str) -> dict:
    c = min((c for c in centres if c["type"] == type_centre),
            key=lambda c: distance_km(lat, lon, float(c["latitude"]), float(c["longitude"])))
    return {"type": type_centre, "province": c["province"],
            "distance_km": round(distance_km(lat, lon, float(c["latitude"]), float(c["longitude"])), 1)}


def poids_provinces(provinces: list, acces: dict) -> dict:
    """Effectif HCP de la région partagé entre ses provinces, plus de poids quand le COAPH est loin."""
    effectifs = {r: e for r, (e, _) in journal.effectifs_regions().items()}
    par_region = {}
    for p in provinces:
        par_region[p["region"]] = par_region.get(p["region"], 0) + 1
    return {p["nom"]: effectifs.get(p["region"], 0) / par_region[p["region"]]
            * (1 + acces[p["nom"]] / DISTANCE_DEMANDE) for p in provinces}


def position(province: dict, centres: list) -> tuple:
    """Un habitant de la province : près d'un de ses centres de santé, sinon au centre de la province."""
    essp = [c for c in centres if c["type"] == "essp" and c["province"] == province["nom"]]
    if essp:
        c = rng.choice(essp)
        return float(c["latitude"]), float(c["longitude"])
    return float(province["lat"]), float(province["lon"])


def generer(nombre: int = NOMBRE) -> list:
    provinces, centres, questions = charger()
    acces = {p["province"]: p["distance_coaph_km"] for p in journal.offre_provinces()}
    poids = poids_provinces(provinces, acces)
    par_nom = {p["nom"]: p for p in provinces}
    aujourd_hui = date.today()
    lignes = []
    for _ in range(nombre):
        province = par_nom[tirer(poids)]
        loin = acces[province["nom"]] > LOIN_KM
        lat, lon = position(province, centres)
        intention = tirer(INTENTIONS)
        resultat = {"intention": intention, "enfant": False, "blocage": None}
        reponse, droits, texte = {"lieu": {"province": province["nom"]}}, None, None

        if intention == "trouver_centre":
            centre = plus_proche(lat, lon, centres, tirer(TYPES_CENTRE))
            reponse.update(statut="centres_trouves", centres=[centre])
            resultat.update(theme="recherche de centre", enfant=rng.random() < ENFANT[centre["type"]])
            if rng.random() < min(0.45, centre["distance_km"] / 120):
                resultat["blocage"] = "distance"
        elif intention == "droits_demarches":
            fiche = tirer(FICHES)
            texte = rng.choice(questions[fiche])
            droits = {"fiches": chercher(texte) or [fiche], "secours": False}
            reponse["statut"] = "droits_demarches"
            part, causes = BLOCAGES[fiche]
            resultat.update(theme=THEMES[fiche], enfant=rng.random() < ENFANT[fiche],
                            blocage=tirer(causes) if rng.random() < part else None)
        elif intention == "autre":
            reponse["statut"] = "intention_inconnue"
            resultat.update(theme=tirer(HORS_SUJET_LOIN if loin else HORS_SUJET_VILLE),
                            enfant=rng.random() < ENFANT["autre"])
        else:
            reponse["statut"] = "salutation"

        canal = "vocal" if rng.random() < (0.55 if loin else 0.35) else "texte"
        ligne = journal.ligne(canal, resultat, reponse, texte, droits, source="demo")
        jours = int(rng.triangular(0, 7 * SEMAINES, 0))
        ligne["date"] = (aujourd_hui - timedelta(days=jours)).isoformat()
        lignes.append(ligne)
    return lignes


if __name__ == "__main__":
    if "--vider" in sys.argv:
        with journal.connecter() as db:
            db.execute("DELETE FROM demandes WHERE source = 'demo'")
    lignes = generer()
    journal.enregistrer(lignes)
    print(f"{len(lignes)} lignes de démonstration ajoutées dans {journal.FICHIER.name}")
