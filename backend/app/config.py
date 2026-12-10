"""Chemins et réglages du backend. Tout est relatif à la racine du dépôt."""
import os
from pathlib import Path

# backend/app/config.py -> racine du dépôt = 2 niveaux au-dessus de backend/
RACINE = Path(__file__).resolve().parents[2]

CENTRES_CSV = Path(os.getenv("CENTRES_CSV", RACINE / "processed" / "centres.csv"))
PROVINCES_CSV = RACINE / "data" / "ref" / "provinces.csv"
ALIAS_CSV = RACINE / "data" / "ref" / "alias.csv"

TYPES_CENTRES = ("coaph", "essp", "hopital")
LIMITE_PAR_DEFAUT = 3
LIMITE_MAX = 20
