"""Test du RAG sur les questions de rag/questions_test.csv.

    python rag/tester.py            # vérifie seulement la recherche (sans Gemini)
    python rag/tester.py --gemini   # génère aussi les réponses dans rag/resultats_test.md
Pour tester un seul modèle : définir RAG_MODELE (ex. gemini-3.5-flash) avant de lancer.
"""
import csv
import sys
import time
from pathlib import Path

from recherche import chercher

DOSSIER = Path(__file__).resolve().parent

with open(DOSSIER / "questions_test.csv", encoding="utf-8") as f:
    questions = list(csv.DictReader(f))

erreurs = 0
for q in questions:
    fiches = chercher(q["question"])
    if fiches[0] != q["fiche_attendue"]:
        erreurs += 1
        print(f"Erreur : {q['question']}\n  trouvé {fiches}, attendu {q['fiche_attendue']}")
print(f"Recherche : {len(questions) - erreurs}/{len(questions)} bonnes fiches")

if "--gemini" in sys.argv:
    from reponse import repondre_droits

    sortie = DOSSIER / "resultats_test.md"
    lignes = ["# Réponses du RAG\n"]
    for i, q in enumerate(questions, 1):
        r = repondre_droits(q["question"])
        lignes += [f"## {i}. {q['question']}", f"Fiches : {', '.join(r['fiches'])} | modèle : {r.get('modele', 'secours')}",
                   "", r["message"], ""]
        sortie.write_text("\n".join(lignes), encoding="utf-8")  # écrit au fur et à mesure
        print(f"{i}/{len(questions)}")
        time.sleep(9)  # 15 requêtes par minute au maximum en gratuit
    print("Réponses écrites dans rag/resultats_test.md")
