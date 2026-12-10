# Backend Bla Hwajez

API FastAPI qui lit `processed/centres.csv` (voir `DONNEES.md` à la racine) et renvoie les centres les plus proches.

## Lancer

Depuis `backend/` :

```
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Documentation interactive : http://localhost:8000/docs

Tests : `pytest`

## Routes (étape 1)

| Route | Rôle |
|---|---|
| `GET /health` | Vérifie que l'API tourne et que le CSV est chargé |
| `GET /centres/proches?lat=&lon=&type=&limite=&rayon_km=` | Centres triés par distance |
| `GET /centres?type=&region=&province=` | Liste filtrée |
| `GET /centres/{id}` | Un centre (ex. `COAPH_004`) |

- `type` : `coaph`, `essp` ou `hopital` (facultatif)
- `limite` : 3 par défaut, 20 au maximum
- `lat`/`lon` hors du Maroc → erreur 422

Exemple : `GET /centres/proches?lat=31.96&lon=-6.57&type=coaph&limite=1`

```json
{
  "position": {"lat": 31.96, "lon": -6.57},
  "nombre": 1,
  "centres": [{
    "id": "COAPH_079", "type": "coaph", "nom": "COAPH Azilal",
    "province": "Azilal", "telephone": "0700099470",
    "lien_maps": "https://www.google.com/maps/search/?api=1&query=31.959295,-6.570991",
    "distance_km": 0.3, "...": "..."
  }]
}
```

## Pour la branche whatsapp

- Appeler `/centres/proches` avec la latitude/longitude reçue dans le message de localisation.
- `telephone` et `adresse` n'existent que pour les COAPH (et le COAPH de Khénifra n'a pas de numéro) : ils valent `null` sinon.
- `distance_km` est à vol d'oiseau.
- `precision_gps` vaut `ville` pour les COAPH : la position est le centre de la ville, pas le bâtiment.

## Structure

```
backend/
  app/
    main.py            # création de l'app, CORS, chargement au démarrage
    config.py          # chemins (CENTRES_CSV modifiable par variable d'environnement)
    schemas.py         # format des réponses (contrat avec whatsapp et frontend)
    routes/centres.py  # routes HTTP
    services/centres.py# chargement du CSV, haversine, filtres
  tests/
```
