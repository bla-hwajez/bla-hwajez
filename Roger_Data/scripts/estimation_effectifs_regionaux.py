import pandas as pd
from pathlib import Path

# ==================================================
# 1. Définition des chemins
# ==================================================

BASE_DIR = Path(__file__).resolve().parents[1]

FICHIER_POPULATION = BASE_DIR / "raw" / "population_rgph_2024.xlsx"
FICHIER_SORTIE = BASE_DIR / "processed" / "effectifs_estimes_handicap_region.csv"


# ==================================================
# 2. Prévalence du handicap par région (RGPH 2024)
# ==================================================

prevalences = {
    "Tanger-Tétouan-Al Hoceima": 4.9,
    "Oriental": 5.9,
    "Fès-Meknès": 5.8,
    "Rabat-Salé-Kénitra": 4.4,
    "Béni Mellal-Khénifra": 5.2,
    "Casablanca-Settat": 4.1,
    "Marrakech-Safi": 4.8,
    "Drâa-Tafilalet": 4.8,
    "Souss-Massa": 4.5,
    "Guelmim-Oued Noun": 4.6,
    "Laâyoune-Sakia El Hamra": 3.0,
    "Dakhla-Oued Ed-Dahab": 2.2
}


# ==================================================
# 3. Lecture du fichier Excel
# ==================================================

df = pd.read_excel(FICHIER_POPULATION, header=5)

# Sélection des colonnes utiles
# Colonne 0 : Collectivités territoriales
# Colonne 3 : Population

df = df.iloc[:, [0, 3]].copy()
df.columns = ["territoire", "population"]

# Nettoyage des noms
df["territoire"] = df["territoire"].astype(str).str.strip()


# ==================================================
# 4. Extraction des 12 régions
# ==================================================

# Identifier les lignes correspondant aux régions
regions = df[
    df["territoire"].str.match(
        r"^Région de [^(]+$",
        na=False
    )
].copy()

# Les 12 premières lignes correspondent au tableau
# de population totale (avant les tableaux urbain et rural)
regions = regions.head(12).copy()

# Vérifier le nombre de régions
if len(regions) != 12:
    raise ValueError(
        f"12 régions attendues, {len(regions)} trouvées."
    )

# Nettoyer les noms des régions
regions["region"] = regions["territoire"].str.replace(
    "Région de ",
    "",
    regex=False
)

# Corriger le nom de la région de l'Oriental
regions["region"] = regions["region"].replace({
    "l'Oriental": "Oriental"
})


# ==================================================
# 5. Conversion des populations en valeurs numériques
# ==================================================

regions["population"] = pd.to_numeric(
    regions["population"],
    errors="coerce"
)


# ==================================================
# 6. Association des prévalences
# ==================================================

regions["prevalence_handicap_pct"] = regions["region"].map(
    prevalences
)

# Vérification des données manquantes
if regions.isnull().any().any():
    print("\nDonnées manquantes détectées :")
    print(regions[regions.isnull().any(axis=1)])

    raise ValueError(
        "Certaines populations ou prévalences sont manquantes."
    )


# ==================================================
# 7. Estimation des effectifs de personnes handicapées
# ==================================================

regions["effectif_estime_handicap"] = (
    regions["population"]
    * regions["prevalence_handicap_pct"]
    / 100
).round().astype(int)


# ==================================================
# 8. Préparation du résultat final
# ==================================================

resultat = regions[
    [
        "region",
        "population",
        "prevalence_handicap_pct",
        "effectif_estime_handicap"
    ]
].copy()


# ==================================================
# 9. Exportation du fichier CSV
# ==================================================

resultat.to_csv(
    FICHIER_SORTIE,
    index=False,
    encoding="utf-8-sig"
)


# ==================================================
# 10. Affichage des résultats
# ==================================================

print("\n==============================================")
print(" ESTIMATION DES EFFECTIFS DE PSH PAR REGION")
print("==============================================\n")

print(resultat.to_string(index=False))

print("\nNombre de régions traitées :", len(resultat))

print("\nFichier créé avec succès :")
print(FICHIER_SORTIE)