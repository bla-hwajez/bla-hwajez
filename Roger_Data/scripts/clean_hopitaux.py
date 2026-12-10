import pandas as pd
import unicodedata
from pathlib import Path

# Chemins des fichiers
BASE_DIR = Path(__file__).resolve().parent.parent

input_file = BASE_DIR / "raw" / "liste-des-hopitaux-2025.xlsx"
output_file = BASE_DIR / "processed" / "hopitaux_2025_clean.csv"

# Chargement
df = pd.read_excel(input_file)

print("Nombre de lignes initial :", len(df))

# Uniformisation des noms des colonnes
df.columns = [
    "region",
    "province",
    "commune",
    "etablissement",
    "categorie"
]

# Nettoyage des espaces et caractères invisibles
for column in df.columns:
    df[column] = (
        df[column]
        .astype("string")
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
    )

# Suppression des lignes entièrement dupliquées
df = df.drop_duplicates()

# Suppression des doublons sur les champs descriptifs
df = df.drop_duplicates(
    subset=["region", "province", "commune", "etablissement"],
    keep="first"
)

# Position GPS : celle de la commune dans le fichier ESSP (même ministère, mêmes noms)
def cle(province, commune):
    texte = f"{province}|{commune}".replace("(Mun.)", "").replace("(Arrond.)", "")
    texte = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return " ".join(texte.lower().split())

essp = pd.read_excel(BASE_DIR.parent / "processed" / "essp_geocodes.xlsx")
essp["cle"] = [cle(p, c) for p, c in zip(essp["Province/Délégation"], essp["Commune"])]
positions = essp.drop_duplicates("cle").set_index("cle")[["Latitude", "Longitude"]]

df["cle"] = [cle(p, c) for p, c in zip(df["province"], df["commune"])]
df = df.join(positions, on="cle").drop(columns="cle")
df = df.rename(columns={"Latitude": "latitude", "Longitude": "longitude"})
print("Hôpitaux sans position :", df["latitude"].isna().sum())

# Export CSV
output_file.parent.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output_file,
    index=False,
    encoding="utf-8-sig"
)

print("\nNettoyage terminé !")
print("Nombre de lignes finales :", len(df))
print("Fichier enregistré :", output_file)
print("\nAperçu :")
print(df.head(10).to_string(index=False))