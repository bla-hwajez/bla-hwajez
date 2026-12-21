"""Chemins et réglages du backend. Tout est relatif à la racine du dépôt."""
import os
from pathlib import Path

# backend/app/config.py -> racine du dépôt = 2 niveaux au-dessus de backend/
RACINE = Path(__file__).resolve().parents[2]


def _charger_env(fichier: Path) -> None:
    """Lit le fichier .env à la racine (GEMINI_API_KEY=...) sans écraser les variables déjà définies."""
    if not fichier.exists():
        return
    for ligne in fichier.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if ligne and not ligne.startswith("#") and "=" in ligne:
            cle, valeur = ligne.split("=", 1)
            os.environ.setdefault(cle.strip(), valeur.strip().strip('"').strip("'"))


_charger_env(RACINE / ".env")

CENTRES_CSV = Path(os.getenv("CENTRES_CSV", RACINE / "processed" / "centres.csv"))
PROVINCES_CSV = RACINE / "data" / "ref" / "provinces.csv"
ALIAS_CSV = RACINE / "data" / "ref" / "alias.csv"
REGIONS_CSV = RACINE / "data" / "ref" / "regions.csv"
REGIONS_GEOJSON = RACINE / "data" / "ref" / "regions.geojson"
CENTRES_GEOJSON = RACINE / "processed" / "centres.geojson"
PRIORITE_CSV = RACINE / "Roger_Data" / "processed" / "priorite_territoriale_region.csv"
INDICATEURS_CSV = RACINE / "Roger_Data" / "processed" / "indicateurs_preliminaires_region.csv"

# Chiffres nationaux HCP (voir processed/chiffres_pitch.md)
HCP_NATIONAL = {
    "effectif_psh": 1734766,
    "prevalence_pct": 4.8,
    "prevalence_urbain_pct": 4.2,
    "prevalence_rural_pct": 5.6,
    "source": "HCP, Les personnes en situation de handicap au Maroc : analyse issue du RGPH 2024 "
              "(mars 2026), Tableau 6 p. 14 et Tableau 7 p. 16",
    "lien": "https://www.hcp.ma/file/247343",
}

TYPES_CENTRES = ("coaph", "essp", "hopital")
LIMITE_PAR_DEFAUT = 3
LIMITE_MAX = 20

# Modules qui vivent à la racine du dépôt (RAG, compréhension vocale, journal du tableau de bord)
import sys  # noqa: E402

for _dossier in ("rag", "transcription", "tableau_de_bord"):
    _chemin = str(RACINE / _dossier)
    if _chemin not in sys.path:
        sys.path.insert(0, _chemin)

SIMULATEUR_HTML = RACINE / "whatsapp_simulator.html"
TABLEAU_HTML = RACINE / "tableau_de_bord" / "index.html"


def gemini_disponible() -> bool:
    """Vrai si une clé Gemini est configurée. Sans clé, le bot marche en mode hors ligne."""
    return bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
