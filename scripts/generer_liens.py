"""Génère kb/liens.csv (liens officiels + centres COAPH) à partir de processed/centres.csv.

Usage : python scripts/generer_liens.py [--centres processed/centres.csv] [--sortie kb/liens.csv]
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
COLONNES_CENTRES = {"id", "type", "nom", "region", "province", "commune", "adresse", "telephone", "latitude", "longitude"}


def lignes_coaph(centres):
    nb_par_tel = Counter(c["telephone"] for c in centres if c.get("telephone"))
    lignes = []
    for c in centres:
        tel = (c.get("telephone") or "").strip()
        if not tel:
            remarque = "téléphone absent de la source"
        elif nb_par_tel[tel] > 1:
            remarque = "numéro partagé avec un autre centre"
        else:
            remarque = ""
        lignes.append({
            "id": c["id"],
            "type": "coaph",
            "nom": c["nom"],
            "region": c["region"],
            "province": c["province"],
            "adresse": c["adresse"],
            "telephone": tel,
            "url": "",
            "latitude": c["latitude"],
            "longitude": c["longitude"],
            "fiche": "attestation_handicap.md",
            "source": "data.gov.ma",
            "remarque": remarque,
        })
    return lignes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--centres", default="processed/centres.csv")
    parser.add_argument("--sortie", default="kb/liens.csv")
    args = parser.parse_args()

    chemin = Path(args.centres)
    if not chemin.exists():
        print(f"Fichier introuvable : {chemin}")
        return 1
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        tous = list(csv.DictReader(f))
    manquantes = COLONNES_CENTRES - set(tous[0]) if tous else COLONNES_CENTRES
    if manquantes:
        print(f"Colonnes manquantes dans {chemin} : {sorted(manquantes)}")
        return 1
    centres = [c for c in tous if c["type"] == "coaph"]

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
