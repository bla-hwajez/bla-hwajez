"""Contrôle des fiches kb/fiches/*.md : en-tête complet, date de vérification, liens.

Usage : python scripts/verifier_kb.py [--jours 90] [--sans-liens]
"""
import argparse
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime
from pathlib import Path

DOSSIER_FICHES = Path("kb/fiches")
CHAMPS_OBLIGATOIRES = ["id", "titre", "derniere_verification", "sources"]
MOTIF_LIEN = re.compile(r"https?://[^\s)>\]\"',]+")


def lire_entete(texte):
    if not texte.startswith("---"):
        return None
    fin = texte.find("\n---", 3)
    if fin == -1:
        return None
    entete, cle = {}, None
    for ligne in texte[3:fin].splitlines():
        if not ligne.strip():
            continue
        if ligne.startswith("  - ") and cle:
            entete.setdefault(cle, []).append(ligne[4:].strip())
        elif ":" in ligne and not ligne.startswith(" "):
            cle, valeur = ligne.split(":", 1)
            cle = cle.strip()
            entete[cle] = valeur.strip() or []
    return entete


def lien_repond(url, delai=10):
    url = urllib.parse.quote(url, safe=":/?&=%#+-._~")  # liens avec des caractères arabes
    requete = urllib.request.Request(url, headers={"User-Agent": "bla-hwajez"})
    try:
        with urllib.request.urlopen(requete, timeout=delai) as reponse:
            return reponse.status < 400, reponse.status
    except urllib.error.HTTPError as erreur:
        return False, erreur.code
    except Exception as erreur:
        return False, type(erreur).__name__


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jours", type=int, default=90)
    parser.add_argument("--sans-liens", action="store_true")
    args = parser.parse_args()

    fiches = sorted(DOSSIER_FICHES.glob("*.md"))
    if not fiches:
        print(f"Aucune fiche dans {DOSSIER_FICHES}/")
        return 1

    problemes, liens = [], {}
    for fiche in fiches:
        texte = fiche.read_text(encoding="utf-8")
        entete = lire_entete(texte)
        if entete is None:
            problemes.append(f"{fiche.name} : en-tête manquant")
            continue
        for champ in CHAMPS_OBLIGATOIRES:
            if not entete.get(champ):
                problemes.append(f"{fiche.name} : champ {champ} manquant")
        valeur = entete.get("derniere_verification")
        if isinstance(valeur, str) and valeur:
            try:
                age = (date.today() - datetime.strptime(valeur, "%Y-%m-%d").date()).days
                if age > args.jours:
                    problemes.append(f"{fiche.name} : à relire (vérifiée il y a {age} jours)")
            except ValueError:
                problemes.append(f"{fiche.name} : date invalide ({valeur})")
        for url in MOTIF_LIEN.findall(texte):
            liens.setdefault(url.rstrip(".;:"), set()).add(fiche.name)

    print(f"{len(fiches)} fiches lues")
    if not args.sans_liens:
        print(f"Test de {len(liens)} liens")
        for url, fichiers in sorted(liens.items()):
            ok, detail = lien_repond(url)
            if not ok:
                problemes.append(f"lien en erreur ({detail}) : {url} ({', '.join(sorted(fichiers))})")

    if problemes:
        print(f"{len(problemes)} problème(s) :")
        for probleme in problemes:
            print(" -", probleme)
        return 1
    print("Aucun problème")
    return 0


if __name__ == "__main__":
    sys.exit(main())
