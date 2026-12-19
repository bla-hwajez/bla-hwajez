"""Test d'un vocal de bout en bout : transcription, intention, puis réponse du RAG.

    python rag/vocal.py mon_vocal.wav
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "transcription"))

from comprehension_vocal import comprendre_vocal
from reponse import repondre_droits

if len(sys.argv) != 2:
    print("Utilisation : python rag/vocal.py mon_vocal.wav")
    sys.exit(1)

debut = time.time()
vocal = comprendre_vocal(sys.argv[1])
print(f"Transcription : {vocal['brut']}")
print(f"Corrigé       : {vocal['corrige']}")
print(f"Intention     : {vocal['intention']}  ({vocal['question']})\n")

if vocal["intention"] == "droits_demarches":
    resultat = repondre_droits(vocal["corrige"], question=vocal["question"])
    print(resultat["message"])
    print(f"\nfiches : {resultat['fiches']}")
else:
    print("Ce n'est pas une question de droits : c'est le backend qui répond (recherche de centre, salutation).")
print(f"({time.time() - debut:.1f} s)")
