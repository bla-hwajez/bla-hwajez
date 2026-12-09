"""Génère kb/liens.csv (liens officiels + centres COAPH) à partir de processed/coaph_final.csv.

Usage : python scripts/generer_liens.py [--coaph processed/coaph_final.csv] [--sortie kb/liens.csv]
"""
import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

LIENS_OFFICIELS = [
    ("LIEN_KHADAMATY", "Khadamaty : demande d'attestation de handicap",
     "https://khadamaty.social.gov.ma", "attestation_handicap.md", "site officiel"),
    ("LIEN_KHADAMATY_GUIDE", "Khadamaty : guide de l'utilisateur",
     "https://khadamaty.social.gov.ma/user_guide_ar.pdf", "attestation_handicap.md", "site officiel"),
    ("LIEN_IDMAJ", "IDMAJ : carte de réduction train (ONCF -50 %)",
     "https://idmaj.social.gov.ma", "carte_reduction_train.md", "site officiel"),
    ("LIEN_RNP", "Registre national de la population (RNP)",
     "https://www.rnp.ma", "asd_rsu.md", "presse"),
    ("LIEN_RSU", "Registre social unifié (RSU)",
     "https://www.rsu.ma", "asd_rsu.md", "presse"),
    ("LIEN_ASD", "Aide sociale directe",
     "https://www.asd.ma", "asd_rsu.md", "presse"),
    ("LIEN_MINISTERE", "Ministère de la Solidarité, de l'Insertion sociale et de la Famille",
     "https://social.gov.ma", "fonds_appui.md", "site officiel"),
]

COLONNES = ["id", "type", "nom", "region", "province", "adresse", "telephone",
            "url", "latitude", "longitude", "fiche", "source", "remarque"]
COLONNES_COAPH = {"region_fr", "province_fr", "adresse_ar", "telephone", "Latitude", "Longitude"}


def lignes_coaph(centres):
    nb_par_tel = Counter(c["telephone"] for c in centres if c.get("telephone"))
    lignes = []
    for i, c in enumerate(centres, start=1):
        tel = (c.get("telephone") or "").strip()
        if not tel:
            remarque = "téléphone absent de la source"
        elif nb_par_tel[tel] > 1:
            remarque = "numéro partagé avec un autre centre"
        else:
            remarque = ""
        lignes.append({
            # même numérotation que coaph_pipeline.py tant que id_centre n'existe pas
            "id": c.get("id_centre") or f"COAPH_{i:03d}",
            "type": "coaph",
            "nom": c.get("nom") or f"COAPH {c['province_fr'].strip()}",
            "region": c["region_fr"],
            "province": c["province_fr"],
            "adresse": c["adresse_ar"],
            "telephone": tel,
            "url": "",
            "latitude": c["Latitude"],
            "longitude": c["Longitude"],
            "fiche": "attestation_handicap.md",
            "source": "data.gov.ma",
            "remarque": remarque,
        })
    return lignes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--coaph", default="processed/coaph_final.csv")
    parser.add_argument("--sortie", default="kb/liens.csv")
    args = parser.parse_args()

    chemin = Path(args.coaph)
    if not chemin.exists():
        print(f"Fichier introuvable : {chemin}")
        return 1
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        centres = list(csv.DictReader(f))
    manquantes = COLONNES_COAPH - set(centres[0]) if centres else COLONNES_COAPH
    if manquantes:
        print(f"Colonnes manquantes dans {chemin} : {sorted(manquantes)}")
        return 1

    lignes = [
        {"id": id_, "type": "lien_officiel", "nom": nom, "region": "", "province": "",
         "adresse": "", "telephone": "", "url": url, "latitude": "", "longitude": "",
         "fiche": fiche, "source": source, "remarque": ""}
        for id_, nom, url, fiche, source in LIENS_OFFICIELS
    ] + lignes_coaph(centres)

    sortie = Path(args.sortie)
    sortie.parent.mkdir(parents=True, exist_ok=True)
    with open(sortie, "w", encoding="utf-8-sig", newline="") as f:
        ecrivain = csv.DictWriter(f, fieldnames=COLONNES)
        ecrivain.writeheader()
        ecrivain.writerows(lignes)

    print(f"{sortie} : {len(LIENS_OFFICIELS)} liens officiels, {len(centres)} centres COAPH")
    return 0


if __name__ == "__main__":
    sys.exit(main())
