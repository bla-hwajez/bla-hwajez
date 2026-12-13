import pandas as pd
from pathlib import Path

# ==================================================
# 1. Chemins
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED = BASE_DIR / "processed"


# ==================================================
# 2. Chargement des fichiers
# ==================================================

hopitaux = pd.read_csv(PROCESSED / "hopitaux_par_region.csv")

rgph = pd.read_csv(PROCESSED / "rgph_prevalence_region.csv")

effectifs = pd.read_csv(
    PROCESSED / "effectifs_estimes_handicap_region.csv"
)

# Centres COAPH (Hasnae) et ESSP (Ihab)
coaph = pd.read_csv(BASE_DIR.parent / "processed" / "coaph_final.csv")
essp = pd.read_excel(BASE_DIR.parent / "processed" / "essp_geocodes.xlsx")


# ==================================================
# 3. Harmonisation des noms des régions
# ==================================================

correspondances = {
    "Tanger-Tetouan-Al Hoceima": "Tanger-Tétouan-Al Hoceïma",
    "Tanger-Tétouan-Al Hoceima": "Tanger-Tétouan-Al Hoceïma",
    "Laayoune-Sakia El Hamra": "Laâyoune-Sakia El Hamra",
    "Eddakhla-Oued Eddahab": "Dakhla-Oued Ed-Dahab"
}

hopitaux["region"] = hopitaux["region"].replace(correspondances)
rgph["region"] = rgph["region"].replace(correspondances)
effectifs["region"] = effectifs["region"].replace(correspondances)

nb_centres = pd.DataFrame({
    "nombre_coaph": coaph["region_fr"].replace(correspondances).value_counts(),
    "nombre_essp": essp["Région"].replace(correspondances).value_counts(),
})


# ==================================================
# 4. Fusion des données
# ==================================================

# Fusion des hôpitaux et des données RGPH
fusion = pd.merge(
    hopitaux,
    rgph,
    on="region",
    how="outer",
    indicator="fusion_hopitaux_rgph",
    validate="one_to_one"
)

# Ajout des effectifs estimés de PSH
fusion = pd.merge(
    fusion,
    effectifs,
    on="region",
    how="outer",
    indicator="fusion_effectifs",
    validate="one_to_one"
)


# Ajout du nombre de centres COAPH et ESSP
fusion = fusion.merge(nb_centres, left_on="region", right_index=True, how="left")

if fusion[["nombre_coaph", "nombre_essp"]].isnull().any().any():
    raise ValueError("Régions sans centres COAPH ou ESSP : vérifier les noms.")

fusion["psh_par_coaph"] = (
    fusion["effectif_estime_handicap"] / fusion["nombre_coaph"]
).round().astype(int)


# ==================================================
# 5. Vérification des correspondances
# ==================================================

print("\n=== VERIFICATION DE LA FUSION ===")

print("\nFusion hôpitaux / RGPH :")
print(fusion["fusion_hopitaux_rgph"].value_counts())

print("\nFusion avec les effectifs estimés :")
print(fusion["fusion_effectifs"].value_counts())

# Identifier les régions qui ne correspondent pas
problemes = fusion[
    (fusion["fusion_hopitaux_rgph"] != "both")
    | (fusion["fusion_effectifs"] != "both")
]

if not problemes.empty:
    print("\nATTENTION : régions non correspondantes")
    print(problemes[["region", "fusion_hopitaux_rgph", "fusion_effectifs"]])
else:
    print("\nToutes les régions correspondent correctement !")


# ==================================================
# 6. Suppression des colonnes techniques
# ==================================================

fusion.drop(
    columns=["fusion_hopitaux_rgph", "fusion_effectifs"],
    inplace=True
)


# ==================================================
# 7. Tri des régions
# ==================================================

fusion.sort_values(
    "nombre_hopitaux",
    ascending=False,
    inplace=True
)


# ==================================================
# 8. Exportation
# ==================================================

output_file = PROCESSED / "indicateurs_preliminaires_region.csv"

fusion.to_csv(
    output_file,
    index=False,
    encoding="utf-8-sig"
)


# ==================================================
# 9. Affichage des résultats
# ==================================================

print("\n=== TABLEAU FINAL ===")

print(fusion.to_string(index=False))

print("\nNombre de régions :", len(fusion))

print("\nFichier enregistré :", output_file)