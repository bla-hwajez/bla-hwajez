import pandas as pd
from pathlib import Path

# Chemin du projet
BASE_DIR = Path(__file__).resolve().parent.parent

# Effectifs extraits du tableau 6 du rapport HCP
data = [
    ["2024", "Total", 1734766],
    ["2024", "Urbain", 973535],
    ["2024", "Rural", 761230],
    ["2024", "Masculin", 859718],
    ["2024", "Feminin", 875048]
]

df = pd.DataFrame(
    data,
    columns=["annee", "indicateur", "effectif"]
)

df["source"] = "HCP - RGPH 2024 - Tableau 6"

# Export
output_file = BASE_DIR / "processed" / "rgph_effectifs_nationaux.csv"

df.to_csv(
    output_file,
    index=False,
    encoding="utf-8-sig"
)

print("Extraction terminée !")
print(df.to_string(index=False))
print("\nFichier enregistré :", output_file)