import pandas as pd
from pathlib import Path

base = Path("Roger_Data/processed")

source = base / "indicateurs_preliminaires_region.csv"
destination = base / "priorite_territoriale_region.csv"
ancienne_version = base / "priorite_territoriale_region_v1_exploratoire.csv"

df = pd.read_csv(source)

# Vérifier les données nécessaires
colonnes = [
    "region",
    "nombre_coaph",
    "effectif_estime_handicap",
    "psh_par_coaph",
    "prevalence_rural"
]

manquantes = [c for c in colonnes if c not in df.columns]
if manquantes:
    raise ValueError(f"Colonnes manquantes : {manquantes}")

# Éviter les divisions impossibles
df["psh_par_coaph"] = pd.to_numeric(df["psh_par_coaph"], errors="coerce")
df["prevalence_rural"] = pd.to_numeric(df["prevalence_rural"], errors="coerce")

if df["psh_par_coaph"].isna().any() or df["prevalence_rural"].isna().any():
    raise ValueError("Certaines régions ont des indicateurs manquants.")

# Normalisation Min-Max sur 100
def normaliser(colonne):
    minimum = colonne.min()
    maximum = colonne.max()
    if maximum == minimum:
        return pd.Series(0.0, index=colonne.index)
    return (colonne - minimum) / (maximum - minimum) * 100

df["score_ratio_psh_coaph"] = normaliser(df["psh_par_coaph"])
df["score_part_rurale"] = normaliser(df["prevalence_rural"])

# Score final : poids renormalisés
df["score_priorite"] = (
    0.625 * df["score_ratio_psh_coaph"]
    + 0.375 * df["score_part_rurale"]
).round(2)

# Classement décroissant
df = df.sort_values("score_priorite", ascending=False).reset_index(drop=True)
df.insert(0, "rang_priorite", range(1, len(df) + 1))

# Catégories de priorité
def niveau(score):
    if score >= 66:
        return "Priorité élevée"
    elif score >= 33:
        return "Priorité moyenne"
    return "Priorité faible"

df["niveau_priorite"] = df["score_priorite"].apply(niveau)

# Colonnes finales
resultat = df[[
    "rang_priorite",
    "region",
    "score_priorite",
    "niveau_priorite",
    "nombre_coaph",
    "effectif_estime_handicap",
    "psh_par_coaph",
    "prevalence_rural",
    "score_ratio_psh_coaph",
    "score_part_rurale"
]].copy()

resultat = resultat.rename(columns={
    "prevalence_rural": "prevalence_rurale_pct"
})

# Sauvegarder l'ancien score avant remplacement
if destination.exists() and not ancienne_version.exists():
    ancienne_version.write_bytes(destination.read_bytes())

resultat.to_csv(destination, index=False, encoding="utf-8-sig")

print("\nNOUVEAU CLASSEMENT TERRITORIAL")
print(resultat.to_string(index=False))
print(f"\nFichier créé : {destination}")
print(f"Ancienne version exploratoire conservée : {ancienne_version}")
