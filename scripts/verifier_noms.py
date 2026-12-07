import sys
import pandas as pd
from utils import normalize

fichier, colonne = sys.argv[1], sys.argv[2]
df = pd.read_csv(fichier) if fichier.endswith(".csv") else pd.read_excel(fichier)
ref = set(pd.read_csv("data/ref/provinces.csv")["nom_norm"])
alias = pd.read_csv("data/ref/alias.csv").set_index("alias")["nom_norm"].to_dict()

noms = df[colonne].dropna().apply(normalize).map(lambda n: alias.get(n, n))
inconnus = sorted(set(noms) - ref)
print("Noms non reconnus :", inconnus if inconnus else "aucun, tout est bon")
