# Backend Bla Hwajez

API FastAPI qui lit `processed/centres.csv` (voir `DONNEES.md` à la racine) et renvoie les centres les plus proches.

## Lancer

Voir le README à la racine : `./run.sh` (ou `.\run.ps1`) lance tout sur http://127.0.0.1:8000.

Documentation interactive : http://localhost:8000/docs

Tests : `pytest`

## Routes

| Route | Rôle |
|---|---|
| `GET /health` | Vérifie que l'API tourne et que le CSV est chargé |
| `GET /centres/proches?lat=&lon=&type=&limite=&rayon_km=` | Centres triés par distance depuis une position GPS |
| `GET /centres/proches?lieu=&type=&limite=` | Pareil, depuis un nom de lieu (« ana f azilal ») |
| `GET /lieux/chercher?q=` | Trouve la province ou la commune dans un texte |
| `POST /assistant/message` | Reçoit le message WhatsApp, renvoie la réponse prête à envoyer (darija, écriture arabe) |
| `POST /assistant/voice` | Reçoit un vocal (formulaire `audio`), le transcrit et répond comme pour l'écrit |
| `GET /assistant/voice/statut` | Dit si les vocaux et Gemini sont activés |
| `GET /tableau-de-bord/demandes?source=` | Indicateurs du journal anonyme des demandes (`tout`, `reel`, `demo`) |
| `GET /` et `GET /tableau` | Simulateur WhatsApp et page du tableau de bord |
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

Quand le texte contient une commune **et** sa province (« El Attaouia El Kelaâ des Sraghna »), c'est la commune qui est choisie, puisqu'elle est plus précise. La province sert alors à choisir la bonne commune si le nom existe à plusieurs endroits (« ajdir taza »).
Les noms de communes sont ceux de `centres.csv` (ex. `Laattaouia`) : les écritures proches (« El Attaouia ») sont reconnues par correspondance approchée.

Les noms écrits en arabe ne sont pas encore reconnus.

## Pour la branche frontend

- Carte : `/tableau-de-bord/carte/regions` donne les 12 régions avec `score_priorite`, `niveau_priorite`,
  prévalences, nombre de centres... dans `properties`. Avec Leaflet : `L.geoJSON(data, {style: f => ...})`.
- Points : `/tableau-de-bord/carte/centres?type=coaph` (80 points). Sans filtre : 3 512 points, prévoir un regroupement (markercluster).
- Classement et graphiques : `/tableau-de-bord/regions`.
- Encadré « chiffres clés » et mentions des sources : `/tableau-de-bord/national`.
- Le nombre de centres par région est recompté depuis `processed/centres.csv`, donc la carte et le tableau donnent les mêmes chiffres.
- Le score de priorité est exploratoire et relatif aux 12 régions : la méthode est dans `/tableau-de-bord/national` (`methode_score`), à afficher.

## Pour la branche whatsapp : `POST /assistant/message`

Le backend écrit le message final. La branche whatsapp reçoit le message de Twilio/Meta, appelle cette route et renvoie `message` tel quel.

Corps JSON (tout est facultatif) :

```json
{"texte": "ana f azilal"}
{"latitude": 31.96, "longitude": -6.57}
{"texte": "fin kayn sbitar f bni mlal", "type_centre": "hopital", "limite": 2}
```

- `texte` : message écrit, ou texte du vocal après transcription
- `latitude`/`longitude` : si l'utilisateur a partagé sa position (prioritaire sur le texte)
- `type_centre` : `coaph` (par défaut), `essp` ou `hopital`
- `limite` : nombre de centres, 2 par défaut

Réponse :

```json
{
  "statut": "centres_trouves",
  "message": "على حساب Azilal، هادو أقرب مراكز التوجيه ... 👇\n\n1. *COAPH Azilal*\n📍 Azilal (Azilal) — 0,3 كلم\n📞 0700099470\n🗺️ https://...",
  "lieu": {"nom": "Azilal", "niveau": "province", "precision": "ville", "...": "..."},
  "candidats": [],
  "centres": [ ... ]
}
```

| `statut` | Ce que dit `message` |
|---|---|
| `centres_trouves` | Les centres les plus proches avec adresse, téléphone et lien Google Maps |
| `lieu_inconnu` | Demande la position ou le nom de la ville |
| `lieu_ambigu` | Demande la province (ex. « Ajdir » existe à Al Hoceïma et à Taza) |
| `aucun_centre` | Rien trouvé pour ce type de centre |
| `droits_demarches` | Réponse du RAG sur une démarche ou un droit (avec le COAPH le plus proche si un lieu est donné) |
| `salutation` | Message d'accueil |
| `intention_inconnue` | Demande de préciser |

- Ne pas envoyer le numéro de téléphone de l'utilisateur : le backend n'en a pas besoin et ne garde rien entre deux messages (loi 09-08).
- `lieu_inconnu` veut aussi dire « ce message ne parle pas d'un lieu » : c'est là que la branche whatsapp peut l'envoyer au RAG à la place.
- Les phrases sont toutes dans `app/services/messages.py` : pour corriger la darija, il suffit de modifier ce fichier.
- Le message reste sous 1 600 caractères (limite Twilio).
- Quand l'utilisateur écrit un nom de province, la recherche part de la ville du même nom (Azilal → ville d'Azilal). S'il n'y en a pas, elle part du centre de la province et le message n'affiche pas les distances.

Pour un simple appel de données sans texte : `/centres/proches?lat=&lon=` ou `/centres/proches?lieu=<son message>&type=coaph`.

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
    routes/assistant.py   # POST /assistant/message
    services/assistant.py # choix de la réponse selon le statut
    services/messages.py  # toutes les phrases en darija
  tests/
```
