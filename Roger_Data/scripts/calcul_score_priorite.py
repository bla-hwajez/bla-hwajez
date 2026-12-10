import pandas as pd
from pathlib import Path

# ==================================================
# 1. Chemins
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED = BASE_DIR / "processed"

FICHIER_ENTREE = PROCESSED / "indicateurs_preliminaires_region.csv"
FICHIER_SORTIE = PROCESSED / "priorite_territoriale_region.csv"


# ==================================================
# 2. Chargement des données
# ==================================================

df = pd.read_csv(FICHIER_ENTREE)

# Vérifier les colonnes nécessaires
colonnes_requises = [
    "region",
    "nombre_hopitaux",
    "population",
    "prevalence_handicap_pct",
    "effectif_estime_handicap"
]

for colonne in colonnes_requises:
    if colonne not in df.columns:
        raise ValueError(f"Colonne manquante : {colonne}")

if df[colonnes_requises].isnull().any().any():
    raise ValueError("Certaines données sont manquantes.")

if len(df) != 12:
    raise ValueError(f"12 régions attendues, {len(df)} trouvées.")


# ==================================================
# 3. Calcul de la densité hospitalière
# ==================================================

df["densite_hospitaliere_100k"] = (
    df["nombre_hopitaux"] / df["population"]
) * 100000


# ==================================================
# 4. Normalisation Min-Max
# ==================================================

def normaliser(serie):
    minimum = serie.min()
    maximum = serie.max()

    if maximum == minimum:
        return pd.Series(0, index=serie.index)

    return ((serie - minimum) / (maximum - minimum)) * 100


# Charge estimée du handicap
df["score_charge"] = normaliser(
    df["effectif_estime_handicap"]
)

# Prévalence du handicap
df["score_prevalence"] = normaliser(
    df["prevalence_handicap_pct"]
)

# Déficit de disponibilité hospitalière
df["score_deficit_hospitalier"] = 100 - normaliser(
    df["densite_hospitaliere_100k"]
)


# ==================================================
# 5. Calcul du score de priorité
# ==================================================

df["score_priorite"] = (
    0.40 * df["score_charge"]
    + 0.30 * df["score_prevalence"]
    + 0.30 * df["score_deficit_hospitalier"]
).round(2)


# ==================================================
# 6. Classification des régions
# ==================================================

def classifier(score):

    if score >= 66:
        return "Priorité élevée"

    elif score >= 33:
        return "Priorité moyenne"

    else:
        return "Priorité faible"


df["niveau_priorite"] = df["score_priorite"].apply(classifier)


# ==================================================
# 7. Classement des régions
# ==================================================

df.sort_values(
    "score_priorite",
    ascending=False,
    inplace=True
)

df.insert(
    0,
    "rang_priorite",
    range(1, len(df) + 1)
)


# ==================================================
# 8. Sélection des colonnes finales
# ==================================================

resultat = df[
    [
        "rang_priorite",
        "region",
        "nombre_hopitaux",
        "nombre_coaph",
        "nombre_essp",
        "population",
        "effectif_estime_handicap",
        "psh_par_coaph",
        "prevalence_handicap_pct",
        "densite_hospitaliere_100k",
        "score_charge",
        "score_prevalence",
        "score_deficit_hospitalier",
        "score_priorite",
        "niveau_priorite"
    ]
].copy()


# ==================================================
# 9. Exportation
# ==================================================

resultat.to_csv(
    FICHIER_SORTIE,
    index=False,
    encoding="utf-8-sig"
)


# ==================================================
# 10. Affichage
# ==================================================

print("\n==========================================")
print(" CLASSEMENT DES PRIORITES TERRITORIALES")
print("==========================================\n")

print(
    resultat[
        [
            "rang_priorite",
            "region",
            "score_priorite",
            "niveau_priorite"
        ]
    ].to_string(index=False)
)

print("\n=== REPARTITION DES NIVEAUX DE PRIORITE ===")

print(resultat["niveau_priorite"].value_counts())

print("\nNombre de régions traitées :", len(resultat))

print("\nFichier créé :", FICHIER_SORTIE)