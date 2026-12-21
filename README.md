# Bla Hwajez

Assistant WhatsApp en darija qui aide les personnes en situation de handicap au Maroc :
trouver le COAPH, le centre de santé ou l'hôpital le plus proche, et comprendre les démarches
(attestation de handicap, carte de réduction train, aides...). Écrit, position GPS ou vocal.

## Lancer le bot (5 minutes)

Il faut Python 3.10 ou plus récent.

1. **La clé Gemini.** Crée une clé sur https://aistudio.google.com/apikey, puis :
   ```
   cp .env.example .env          # Windows : copy .env.example .env
   ```
   Ouvre `.env` et colle la clé : `GEMINI_API_KEY=ta_cle`.
2. **Lancer.**
   ```
   ./run.sh                      # Mac / Linux
   .\run.ps1                     # Windows (PowerShell)
   ```
   La première fois, le script crée `.venv/` et installe les dépendances.
3. **Ouvrir.**
   - Simulateur WhatsApp : http://127.0.0.1:8000/
   - Tableau de bord : http://127.0.0.1:8000/tableau
   - Documentation de l'API : http://127.0.0.1:8000/docs

Sans clé, le bot démarre quand même en **mode secours** (un message le signale au démarrage) :
l'intention est devinée par mots-clés et les réponses sur les droits recopient les fiches `kb/darija/`.
Si Gemini échoue en cours de route (quota, réseau), le bot passe aussi en mode secours pour ce message.

### Messages vocaux (facultatif, lourd)

Les vocaux utilisent Whisper adapté à la darija (`amineouaki/whisper-medium-darija-combined`, ~1,5 Go,
téléchargé au premier vocal) et torch :
```
.venv/bin/python -m pip install -r requirements-vocal.txt      # Windows : .\.venv\Scripts\python -m pip install -r requirements-vocal.txt
```
Sans ces paquets, le bot répond au vocal en demandant d'écrire le message.

### Données de démonstration du tableau de bord
```
.venv/bin/python tableau_de_bord/demo.py              # ajoute 800 demandes fictives (source = demo)
```

### Tests
```
cd backend && ../.venv/bin/python -m pytest
```

## Comment ça marche

```
whatsapp_simulator.html ──► POST /assistant/message (texte ou position)
                        └─► POST /assistant/voice   (vocal → transcription/ Whisper)
                                      │
                         backend/app/services/conversation.py
                                      │  intention (Gemini, sinon mots-clés)
          ┌───────────────┬───────────┴───────────┬──────────────────┐
   trouver_centre   droits_demarches          salutation        autre
   lieux + centres   rag/ (fiches kb/)         accueil       demande de préciser
          └───────────────┴──────── journal anonyme ─► tableau_de_bord/ (/tableau)
```

| Dossier | Rôle |
|---|---|
| `backend/` | L'API FastAPI unique (voir `backend/README.md` pour les routes) |
| `rag/` | Réponses sur les droits et démarches à partir de `kb/` |
| `transcription/` | Whisper darija + compréhension (Gemini) |
| `tableau_de_bord/` | Journal anonyme des demandes, page `/tableau` |
| `processed/`, `data/`, `Roger_Data/`, `kb/`, `raw/` | Données (voir `DONNEES.md`) |
| `scripts/` | Préparation des données |

Le backend ne garde ni numéro ni texte des messages (loi 09-08). Le journal ne garde que des catégories.
