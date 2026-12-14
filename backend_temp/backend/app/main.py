from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import assistant, lieux, voice
from app.services.centres import get_centres
from app.services.lieux import index_lieux


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Initialisation des données au démarrage du backend.
    """
    index_lieux()   # Charge les provinces, les alias et les communes
    get_centres()   # Charge les établissements (COAPH, ESSP, hôpitaux)
    yield


# Création de l'application FastAPI
app = FastAPI(
    title="Bla Hwajez WhatsApp API",
    version="1.0.0",
    lifespan=lifespan
)


# Configuration CORS pour autoriser le frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# Enregistrement des routes
app.include_router(assistant.router)
app.include_router(lieux.router)
app.include_router(voice.router)


# Route de vérification de l'état du backend
@app.get("/health", tags=["système"])
def health():
    df = get_centres()

    return {
        "statut": "ok",
        "centres": int(len(df)),
        "par_type": df["type"].value_counts().to_dict()
    }