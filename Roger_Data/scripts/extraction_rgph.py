import os
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

# Données extraites du tableau 7 du rapport HCP - RGPH 2024

data = [
    ["Tanger-Tétouan-Al Hoceima", 4.1, 6.4, 4.9, 4.9, 4.9],
    ["Oriental", 5.6, 6.3, 5.8, 5.9, 5.9],
    ["Fès-Meknès", 5.1, 6.9, 5.8, 5.7, 5.8],
    ["Rabat-Salé-Kénitra", 4.1, 5.1, 4.3, 4.4, 4.4],
    ["Béni Mellal-Khénifra", 4.9, 5.6, 5.3, 5.2, 5.2],
    ["Casablanca-Settat", 3.9, 4.8, 4.0, 4.3, 4.1],
    ["Marrakech-Safi", 4.2, 5.2, 4.8, 4.7, 4.8],
    ["Drâa-Tafilalet", 3.9, 5.3, 4.9, 4.7, 4.8],
    ["Souss-Massa", 3.7, 5.7, 4.5, 4.5, 4.5],
    ["Guelmim-Oued Noun", 3.9, 6.3, 4.7, 4.5, 4.6],
    ["Laâyoune-Sakia El Hamra", 3.0, 2.9, 2.9, 3.1, 3.0],
    ["Dakhla-Oued Ed-Dahab", 2.4, 1.2, 1.9, 2.7, 2.2]
]

columns = [
    "region",
    "prevalence_urbain",
    "prevalence_rural",
    "prevalence_masculin",
    "prevalence_feminin",
    "prevalence_totale"
]

df = pd.DataFrame(data, columns=columns)

# Ajouter les informations de source
df["annee"] = 2024
df["source"] = "HCP - RGPH 2024 - Tableau 7"

# Créer le dossier de destination
output_dir = BASE_DIR / "processed"
os.makedirs(output_dir, exist_ok=True)

# Exporter en CSV
output_path = os.path.join(output_dir, "rgph_prevalence_region.csv")

df.to_csv(output_path, index=False, encoding="utf-8-sig")

print("Extraction terminée !")
print("Nombre de régions :", len(df))
print("\nAperçu :")
print(df.to_string(index=False))

print("\nFichier enregistré :", os.path.abspath(output_path))