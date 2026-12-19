"""Recherche des fiches utiles pour une question (darija ou français).

Utilisation :
    from recherche import chercher
    chercher("بغيت ندير البطاقة ديال التران لولدي")   # ['carte_reduction_train', 'attestation_handicap']

Test en ligne de commande :
    python rag/recherche.py "kifach ndir l'attestation"
"""
import csv
import re
import sys
from pathlib import Path

from unidecode import unidecode

BASE = Path(__file__).resolve().parent.parent
DOSSIER_FICHES = BASE / "kb" / "fiches"
MOTS_CLES = Path(__file__).resolve().parent / "mots_cles.csv"

FICHE_PAR_DEFAUT = "avantages"  # porte d'entrée quand rien ne correspond

# Fiche à donner en plus : la démarche demande d'abord l'attestation
FICHES_LIEES = {
    "carte_reduction_train": "attestation_handicap",
    "carte_psh": "attestation_handicap",
}

ARABE = re.compile(r"[؀-ۿ]")
HARAKAT = re.compile(r"[ً-ْـ]")


def normaliser(texte: str) -> str:
    """Minuscules, sans accents ni ponctuation ; arabe sans voyelles, ا/ه/ي unifiés."""
    mots = []
    for mot in re.split(r"[\s'’.,;:!?()«»\"/-]+", texte.lower()):
        if not mot:
            continue
        if ARABE.search(mot):
            mot = HARAKAT.sub("", mot)
            mot = re.sub("[أإآ]", "ا", mot).replace("ة", "ه").replace("ى", "ي")
        else:
            mot = unidecode(mot)
        mots.append(mot)
    return " ".join(mots)


def charger_fiches() -> dict:
    return {f.stem: f.read_text(encoding="utf-8") for f in sorted(DOSSIER_FICHES.glob("*.md"))}


def charger_mots_cles() -> list:
    with open(MOTS_CLES, encoding="utf-8") as f:
        return [(l["fiche"], normaliser(l["mot"]).split(), int(l["poids"])) for l in csv.DictReader(f)]


FICHES = charger_fiches()
MOTS = charger_mots_cles()


def correspond(mot_texte: str, mot_cle: str) -> bool:
    if mot_texte == mot_cle:
        return True
    if len(mot_cle) < 4:
        return False
    if ARABE.search(mot_cle):
        return mot_cle in mot_texte      # التران, للتران, بالتران...
    return mot_texte.startswith(mot_cle)  # attestation, attestations


def contient(mots_texte: list, mots_cle: list) -> bool:
    n = len(mots_cle)
    for i in range(len(mots_texte) - n + 1):
        if all(correspond(mots_texte[i + j], mots_cle[j]) for j in range(n)):
            return True
    return False


def scores(question: str) -> dict:
    mots_texte = normaliser(question).split()
    total = {}
    for fiche, mots_cle, poids in MOTS:
        if contient(mots_texte, mots_cle):
            total[fiche] = total.get(fiche, 0) + poids
    return total


def chercher(question: str, nombre: int = 2) -> list:
    """Renvoie les identifiants des fiches utiles, la plus pertinente d'abord."""
    total = scores(question)
    if not total:
        return [FICHE_PAR_DEFAUT]
    classement = sorted(total, key=total.get, reverse=True)
    meilleure = classement[0]
    resultat = [meilleure]
    liee = FICHES_LIEES.get(meilleure)
    if liee:
        resultat.append(liee)
    for fiche in classement[1:]:
        # une 2e fiche seulement si elle est presque aussi pertinente
        if fiche not in resultat and total[fiche] >= total[meilleure] / 2:
            resultat.append(fiche)
    return resultat[:nombre]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print('Utilisation : python rag/recherche.py "votre question"')
        sys.exit(1)
    print(scores(sys.argv[1]))
    print(chercher(sys.argv[1]))
