import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# ==================================================
# 1. Chemins
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED = BASE_DIR / "processed"
VISUALISATIONS = BASE_DIR / "visualisations"

VISUALISATIONS.mkdir(exist_ok=True)

FICHIER = PROCESSED / "priorite_territoriale_region.csv"

df = pd.read_csv(FICHIER)

# ==================================================
# 2. Préparation des données
# ==================================================

df = df.sort_values("score_priorite", ascending=True)

# ==================================================
# 3. Graphique 1 : Score de priorité territoriale
# ==================================================

plt.figure(figsize=(12, 8))

plt.barh(
    df["region"],
    df["score_priorite"]
)

plt.axvline(66, linestyle="--", label="Seuil priorité élevée")
plt.axvline(33, linestyle="--", label="Seuil priorité moyenne")

plt.xlabel("Score de priorité / 100")
plt.ylabel("Régions")
plt.title("Classement des régions selon leur priorité territoriale")

plt.xlim(0, 100)
plt.legend()
plt.tight_layout()

plt.savefig(
    VISUALISATIONS / "classement_priorites.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()


# ==================================================
# 4. Graphique 2 : Effectifs estimés de PSH
# ==================================================

plt.figure(figsize=(12, 8))

plt.barh(
    df["region"],
    df["effectif_estime_handicap"]
)

plt.xlabel("Effectifs estimés de PSH")
plt.ylabel("Régions")
plt.title("Répartition estimée des personnes en situation de handicap")

plt.tight_layout()

plt.savefig(
    VISUALISATIONS / "effectifs_estimes_psh.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()


# ==================================================
# 5. Confirmation
# ==================================================

print("\n=== VISUALISATIONS GENEREES ===")

print(VISUALISATIONS / "classement_priorites.png")
print(VISUALISATIONS / "effectifs_estimes_psh.png")

print("\nDeux graphiques ont été générés avec succès.")