from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import centres
from app.services.centres import get_centres


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_centres()  # charge le CSV au démarrage : une erreur de données se voit tout de suite
    yield


app = FastAPI(title="Bla Hwajez API", version="0.1.0", lifespan=lifespan)

# Le frontend tourne sur un autre port pendant le dev
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET"], allow_headers=["*"])

app.include_router(centres.router)


@app.get("/health", tags=["système"])
def health():
    df = get_centres()
    return {"statut": "ok", "centres": int(len(df)),
            "par_type": df["type"].value_counts().to_dict()}
