import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse

from app.config import SIMULATEUR_HTML, TABLEAU_HTML, gemini_disponible
from app.routes import assistant, centres, lieux, tableau, voice
from app.routes.voice import diagnostic_vocal
from app.services.centres import get_centres
from app.services.lieux import index_lieux
from app.services.tableau import get_regions


@asynccontextmanager
async def lifespan(app: FastAPI):
    index_lieux()  # charge aussi provinces.csv et alias.csv
    get_regions()  # vérifie que les noms de régions de Roger_Data correspondent à data/ref
    get_centres()  # charge le CSV au démarrage : une erreur de données se voit tout de suite
    if gemini_disponible():
        print("Bla Hwajez prêt avec Gemini. Simulateur : http://127.0.0.1:8000/")
    else:
        print("\n" + "!" * 70 +
              "\n  ATTENTION : GEMINI_API_KEY manquante.\n"
              "  Copie .env.example en .env et mets ta clé (https://aistudio.google.com/apikey).\n"
              "  En attendant, le bot tourne en mode secours (mots-clés + fiches recopiées).\n"
              + "!" * 70 + "\n", flush=True)
    raison = diagnostic_vocal()
    if raison:
        print(f"Vocaux : DÉSACTIVÉS ({raison})\n"
              f"  Pour les activer : \"{sys.executable}\" -m pip install -r requirements-vocal.txt", flush=True)
    else:
        print("Vocaux : activés (le modèle Whisper se télécharge au premier vocal, ~1,5 Go)", flush=True)
    print("Simulateur : http://127.0.0.1:8000/   Tableau de bord : http://127.0.0.1:8000/tableau")
    yield


app = FastAPI(title="Bla Hwajez API", version="1.0.0", lifespan=lifespan)

# Le simulateur peut aussi être ouvert depuis un autre port (python -m http.server)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])

app.include_router(centres.router)
app.include_router(lieux.router)
app.include_router(tableau.router)
app.include_router(assistant.router)
app.include_router(voice.router)


@app.get("/", include_in_schema=False)
def simulateur():
    """Le simulateur WhatsApp, servi par le backend : une seule commande pour tout lancer."""
    return FileResponse(SIMULATEUR_HTML, media_type="text/html")


@app.get("/whatsapp_simulator.html", include_in_schema=False)
def simulateur_ancien_lien():
    return RedirectResponse("/")


@app.get("/tableau", include_in_schema=False)
def page_tableau():
    """Page du tableau de bord : priorité des régions et demandes reçues par le bot."""
    return FileResponse(TABLEAU_HTML, media_type="text/html")


@app.get("/health", tags=["système"])
def health():
    df = get_centres()
    return {"statut": "ok", "centres": int(len(df)),
            "par_type": df["type"].value_counts().to_dict(),
            "gemini": gemini_disponible()}
