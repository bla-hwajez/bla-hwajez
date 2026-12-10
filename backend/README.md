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

## Routes

| Route | Rôle |
|---|---|
| `GET /health` | Vérifie que l'API tourne et que le CSV est chargé |
| `GET /centres/proches?lat=&lon=&type=&limite=&rayon_km=` | Centres triés par distance depuis une position GPS |
| `GET /centres/proches?lieu=&type=&limite=` | Pareil, depuis un nom de lieu (« ana f azilal ») |
| `GET /lieux/chercher?q=` | Trouve la province ou la commune dans un texte |
| `GET /tableau-de-bord/national` | Chiffres HCP, nombre de centres, méthode du score, sources |
| `GET /tableau-de-bord/regions` | Les 12 régions triées par priorité, tous les indicateurs |
| `GET /tableau-de-bord/regions/{iso}` | Une région (ex. `MA-05`) |
| `GET /tableau-de-bord/carte/regions` | GeoJSON des régions avec les indicateurs (carte choroplèthe) |
| `GET /tableau-de-bord/carte/centres?type=&region=` | GeoJSON des centres (points) |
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

## Recherche par nom de lieu

`/lieux/chercher` et `/centres/proches?lieu=` reconnaissent :
- les 75 provinces et préfectures de `data/ref/provinces.csv`, avec les variantes de `alias.csv` ;
- quelques écritures darija (`casa`, `bni mlal`, `rbat`, `tanja`, `mrakch`...), dans `ALIAS_DARIJA` de `app/services/lieux.py` ;
- les 1 534 communes de `centres.csv` (position = moyenne de leurs centres) ;
- un nom dans une phrase (« ana f azilal », « je suis à Tiznit ») et les petites fautes (« Azilale », « Ouarzazat »).

Réponse de `/lieux/chercher` :
- `trouve: true` : `lieu` contient `nom`, `niveau` (province ou commune), `province`, `region`, `latitude`, `longitude` ;
- `trouve: false` avec des `candidats` : plusieurs communes ont ce nom, il faut demander la province ;
- `trouve: false` sans candidats : lieu inconnu, il faut demander la localisation WhatsApp.

`/centres/proches?lieu=` renvoie 404 si le lieu est introuvable ou ambigu. Si `lat`/`lon` et `lieu` sont donnés tous les deux, le GPS est utilisé.

Les noms écrits en arabe ne sont pas encore reconnus.

## Pour la branche frontend

- Carte : `/tableau-de-bord/carte/regions` donne les 12 régions avec `score_priorite`, `niveau_priorite`,
  prévalences, nombre de centres... dans `properties`. Avec Leaflet : `L.geoJSON(data, {style: f => ...})`.
- Points : `/tableau-de-bord/carte/centres?type=coaph` (80 points). Sans filtre : 3 512 points, prévoir un regroupement (markercluster).
- Classement et graphiques : `/tableau-de-bord/regions`.
- Encadré « chiffres clés » et mentions des sources : `/tableau-de-bord/national`.
- Le nombre de centres par région est recompté depuis `processed/centres.csv`, donc la carte et le tableau donnent les mêmes chiffres.
- Le score de priorité est exploratoire et relatif aux 12 régions : la méthode est dans `/tableau-de-bord/national` (`methode_score`), à afficher.

## Pour la branche whatsapp

- Si l'utilisateur écrit sa ville au lieu d'envoyer sa position : `/centres/proches?lieu=<son message>&type=coaph`.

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
    routes/centres.py  # routes des centres
    routes/lieux.py    # route de recherche de lieu
    services/centres.py# chargement du CSV, haversine, filtres
    services/lieux.py  # reconnaissance des provinces et communes dans un texte
    routes/tableau.py  # routes du tableau de bord
    services/tableau.py# lecture de Roger_Data/processed et data/ref, GeoJSON enrichi
  tests/
```
