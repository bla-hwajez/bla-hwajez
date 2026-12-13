import pandas as pd
from pathlib import Path

# Chemins
BASE_DIR = Path(__file__).resolve().parent.parent

input_file = BASE_DIR / "processed" / "hopitaux_2025_clean.csv"
output_dir = BASE_DIR / "processed"

# Chargement
df = pd.read_csv(input_file)

# 1. Nombre d'hôpitaux par région
par_region = (
    df.groupby("region")
    .size()
    .reset_index(name="nombre_hopitaux")
    .sort_values("nombre_hopitaux", ascending=False)
)

print("\n=== HOPITAUX PAR REGION ===")
print(par_region.to_string(index=False))

# 2. Nombre d'hôpitaux par province
par_province = (
    df.groupby(["region", "province"])
    .size()
    .reset_index(name="nombre_hopitaux")
    .sort_values(["region", "nombre_hopitaux"], ascending=[True, False])
)

print("\n=== HOPITAUX PAR PROVINCE ===")
print(par_province.to_string(index=False))

# 3. Répartition par catégorie et région
par_categorie = pd.crosstab(
    df["region"],
    df["categorie"]
)

print("\n=== REPARTITION PAR CATEGORIE ET REGION ===")
print(par_categorie.to_string())

# Export des résultats
par_region.to_csv(
    output_dir / "hopitaux_par_region.csv",
    index=False,
    encoding="utf-8-sig"
)

par_province.to_csv(
    output_dir / "hopitaux_par_province.csv",
    index=False,
    encoding="utf-8-sig"
)

par_categorie.to_csv(
    output_dir / "hopitaux_par_categorie_region.csv",
    encoding="utf-8-sig"
)

print("\nAnalyses exportées avec succès !")