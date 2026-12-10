from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import assistant, centres, lieux, tableau
from app.services.centres import get_centres
from app.services.lieux import index_lieux
from app.services.tableau import get_regions


@asynccontextmanager
async def lifespan(app: FastAPI):
    index_lieux()  # charge aussi provinces.csv et alias.csv
    get_regions()  # vérifie que les noms de régions de Roger_Data correspondent à data/ref
    get_centres()  # charge le CSV au démarrage : une erreur de données se voit tout de suite
    yield


app = FastAPI(title="Bla Hwajez API", version="0.4.0", lifespan=lifespan)

# Le frontend tourne sur un autre port pendant le dev
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])

app.include_router(centres.router)
app.include_router(lieux.router)
app.include_router(tableau.router)
app.include_router(assistant.router)


@app.get("/health", tags=["système"])
def health():
    df = get_centres()
    return {"statut": "ok", "centres": int(len(df)),
            "par_type": df["type"].value_counts().to_dict()}
