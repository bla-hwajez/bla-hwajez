from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent

# Chargement des données
file_path = BASE_DIR / "raw" / "liste-des-hopitaux-2025.xlsx"

df = pd.read_excel(file_path)

# Informations générales
print("DIMENSIONS :", df.shape)

print("\nCOLONNES :")
print(df.columns.tolist())

print("\nINFORMATIONS :")
print(df.info())

print("\nVALEURS MANQUANTES :")
print(df.isnull().sum())

print("\nDOUBLONS :", df.duplicated().sum())

print("\nREPARTITION PAR REGION :")
print(df["Région"].value_counts())

print("\nREPARTITION PAR CATEGORIE :")
print(df["Catégorie"].value_counts())